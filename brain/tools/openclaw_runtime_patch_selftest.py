#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import tempfile


TOOLS_DIR = pathlib.Path(__file__).resolve().parent
WORKSPACE_DIR = TOOLS_DIR.parent.parent

PATCH_TOOL = TOOLS_DIR / "manage_openclaw_runtime_patch.ps1"
PATCH_REGISTRY = WORKSPACE_DIR / "brain" / "config" / "openclaw_runtime_patch_registry.json"
BOOTSTRAP_TOOL = TOOLS_DIR / "bootstrap_fastlane_host_from_manifest.ps1"
PATCH_ID = "openclaw_windows_atomic_write_eperm_retry_v1"
AUTH_SCOPE_PATCH_ID = "openclaw_models_auth_login_agent_scope_v1"

UNPATCHED_HELPER = """import path from "node:path";
import fs from "node:fs/promises";
import { randomUUID } from "node:crypto";
//#region src/infra/json-files.ts
async function readJsonFile(filePath) {
\ttry {
\t\tconst raw = await fs.readFile(filePath, "utf8");
\t\treturn JSON.parse(raw);
\t} catch {
\t\treturn null;
\t}
}
async function writeJsonAtomic(filePath, value, options) {
\tawait writeTextAtomic(filePath, JSON.stringify(value, null, 2), {
\t\tmode: options?.mode,
\t\tensureDirMode: options?.ensureDirMode,
\t\tappendTrailingNewline: options?.trailingNewline
\t});
}
async function writeTextAtomic(filePath, content, options) {
\tconst mode = options?.mode ?? 384;
\tconst payload = options?.appendTrailingNewline && !content.endsWith("\\n") ? `${content}\\n` : content;
\tconst mkdirOptions = { recursive: true };
\tif (typeof options?.ensureDirMode === "number") mkdirOptions.mode = options.ensureDirMode;
\tawait fs.mkdir(path.dirname(filePath), mkdirOptions);
\tconst tmp = `${filePath}.${randomUUID()}.tmp`;
\ttry {
\t\tawait fs.writeFile(tmp, payload, {
\t\t\tencoding: "utf8",
\t\t\tmode
\t\t});
\t\ttry {
\t\t\tawait fs.chmod(tmp, mode);
\t\t} catch {}
\t\tawait fs.rename(tmp, filePath);
\t\ttry {
\t\t\tawait fs.chmod(filePath, mode);
\t\t} catch {}
\t} finally {
\t\tawait fs.rm(tmp, { force: true }).catch(() => void 0);
\t}
}
function createAsyncLock() {
\tlet lock = Promise.resolve();
\treturn async function withLock(fn) {
\t\tconst prev = lock;
\t\tlet release;
\t\tlock = new Promise((resolve) => {
\t\t\trelease = resolve;
\t\t});
\t\tawait prev;
\t\ttry {
\t\t\treturn await fn();
\t\t} finally {
\t\t\trelease?.();
\t\t}
\t};
}
//#endregion
export { writeTextAtomic as i, readJsonFile as n, writeJsonAtomic as r, createAsyncLock as t };
"""

UNPATCHED_MODELS_AUTH = """function listProvidersWithTokenMethods(providers) {
\treturn providers.filter((provider) => provider.auth.length > 0);
}
async function resolveModelsAuthContext() {
\tconst config = await loadValidConfigOrThrow();
\tconst defaultAgentId = resolveDefaultAgentId(config);
\tconst agentDir = resolveAgentDir(config, defaultAgentId);
\tconst workspaceDir = resolveAgentWorkspaceDir(config, defaultAgentId) ?? resolveDefaultAgentWorkspaceDir();
\treturn {
\t\tconfig,
\t\tagentDir,
\t\tworkspaceDir,
\t\tproviders: resolvePluginProviders({
\t\t\tconfig,
\t\t\tworkspaceDir,
\t\t\tbundledProviderAllowlistCompat: true,
\t\t\tbundledProviderVitestCompat: true
\t\t})
\t};
}
"""


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def run_powershell(script_path: pathlib.Path, *args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script_path),
            *args,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    text = (proc.stdout or proc.stderr or "").strip()
    parsed = json.loads(text) if text else {}
    return proc.returncode, parsed


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="openclaw-runtime-patch-") as temp_root_raw:
        temp_root = pathlib.Path(temp_root_raw)
        workspace = temp_root / "workspace"
        runtime_root = temp_root / "global-openclaw"
        dist_dir = runtime_root / "dist"
        dist_dir.mkdir(parents=True, exist_ok=True)
        write_json(runtime_root / "package.json", {"name": "openclaw", "version": "2026.3.23-2"})
        (dist_dir / "json-files-2-D1jkJB.js").write_text(UNPATCHED_HELPER, encoding="utf-8")

        code, status = run_powershell(
            PATCH_TOOL,
            "-WorkspaceRoot",
            str(WORKSPACE_DIR),
            "-RegistryPath",
            str(PATCH_REGISTRY),
            "-RuntimeRoot",
            str(runtime_root),
        )
        expect(code == 0, "status check should succeed", failures)
        expect(status.get("state") == "drifted", "fresh unpatched helper should report drifted", failures)
        expect(bool(status.get("needsApply")), "fresh unpatched helper should need apply", failures)
        expect(bool(status.get("canApply")), "fresh unpatched helper should be patchable", failures)

        code, applied = run_powershell(
            PATCH_TOOL,
            "-WorkspaceRoot",
            str(WORKSPACE_DIR),
            "-RegistryPath",
            str(PATCH_REGISTRY),
            "-RuntimeRoot",
            str(runtime_root),
            "-Apply",
        )
        expect(code == 0, "apply should succeed on supported unpatched helper", failures)
        expect(applied.get("state") == "patched", "apply should converge to patched state", failures)
        expect(bool(applied.get("patched")), "apply result should report patched=true", failures)
        expect(bool(applied.get("changed")), "first apply should report changed=true", failures)

        code, second_apply = run_powershell(
            PATCH_TOOL,
            "-WorkspaceRoot",
            str(WORKSPACE_DIR),
            "-RegistryPath",
            str(PATCH_REGISTRY),
            "-RuntimeRoot",
            str(runtime_root),
            "-Apply",
        )
        expect(code == 0, "second apply should be idempotent", failures)
        expect(second_apply.get("state") == "patched", "second apply should keep patched state", failures)
        expect(not bool(second_apply.get("changed")), "second apply should report changed=false", failures)

        write_json(runtime_root / "package.json", {"name": "openclaw", "version": "9999.1.0"})
        code, unknown = run_powershell(
            PATCH_TOOL,
            "-WorkspaceRoot",
            str(WORKSPACE_DIR),
            "-RegistryPath",
            str(PATCH_REGISTRY),
            "-RuntimeRoot",
            str(runtime_root),
        )
        expect(code == 0, "unknown-version status check should still succeed", failures)
        expect(unknown.get("state") == "unknown_version", "unknown version should report unknown_version", failures)

        write_json(runtime_root / "package.json", {"name": "openclaw", "version": "2026.3.23-2"})
        (dist_dir / "json-files-2-D1jkJB.js").write_text(UNPATCHED_HELPER, encoding="utf-8")
        manifest = {
            "schemaVersion": 1,
            "manifestDate": "2026-04-03",
            "profile": "fastlane",
            "dependencies": {"required": [], "optionalOrScopeLimited": []},
            "scheduledTasks": [],
            "restoreCoverage": {},
            "currentGatewayRuntime": {"runtimeRoot": str(runtime_root)},
            "recommendedTargetRuntime": {},
            "runtimePatches": {
                "required": [
                    {
                        "id": "openclaw_windows_atomic_write_eperm_retry",
                        "patchId": PATCH_ID,
                        "registryPath": str(PATCH_REGISTRY),
                        "runtimeRoot": str(runtime_root),
                        "role": "Runtime patch selftest",
                    }
                ],
                "optionalOrScopeLimited": [],
            },
        }
        manifest_path = workspace / "brain" / "config" / "me_anna_host_bootstrap_manifest.json"
        write_json(manifest_path, manifest)
        (workspace / "brain" / "tools").mkdir(parents=True, exist_ok=True)
        shutil.copy2(BOOTSTRAP_TOOL, workspace / "brain" / "tools" / BOOTSTRAP_TOOL.name)
        shutil.copy2(PATCH_TOOL, workspace / "brain" / "tools" / PATCH_TOOL.name)

        code, bootstrap = run_powershell(
            workspace / "brain" / "tools" / BOOTSTRAP_TOOL.name,
            "-Workspace",
            str(workspace),
            "-ManifestPath",
            str(manifest_path),
            "-Apply",
        )
        expect(code == 0, "bootstrap apply should succeed", failures)
        runtime_patches = bootstrap.get("runtimePatches") if isinstance(bootstrap.get("runtimePatches"), list) else []
        expect(runtime_patches and runtime_patches[0].get("state") == "patched", "bootstrap should surface the required runtime patch as patched", failures)
        expect(bootstrap.get("status") == "PASS", "bootstrap overall status should stay PASS when the patch is repaired", failures)

        auth_runtime_root = temp_root / "global-openclaw-auth"
        auth_dist_dir = auth_runtime_root / "dist"
        auth_dist_dir.mkdir(parents=True, exist_ok=True)
        write_json(auth_runtime_root / "package.json", {"name": "openclaw", "version": "2026.3.23-2"})
        (auth_dist_dir / "models-BAhq8aE1.js").write_text(UNPATCHED_MODELS_AUTH, encoding="utf-8")

        code, auth_status = run_powershell(
            PATCH_TOOL,
            "-WorkspaceRoot",
            str(WORKSPACE_DIR),
            "-RegistryPath",
            str(PATCH_REGISTRY),
            "-RuntimeRoot",
            str(auth_runtime_root),
            "-PatchId",
            AUTH_SCOPE_PATCH_ID,
        )
        expect(code == 0, "auth scope status check should succeed", failures)
        expect(auth_status.get("state") == "drifted", "fresh unpatched models auth helper should report drifted", failures)
        expect(bool(auth_status.get("needsApply")), "fresh unpatched models auth helper should need apply", failures)

        code, auth_applied = run_powershell(
            PATCH_TOOL,
            "-WorkspaceRoot",
            str(WORKSPACE_DIR),
            "-RegistryPath",
            str(PATCH_REGISTRY),
            "-RuntimeRoot",
            str(auth_runtime_root),
            "-PatchId",
            AUTH_SCOPE_PATCH_ID,
            "-Apply",
        )
        expect(code == 0, "auth scope apply should succeed", failures)
        expect(auth_applied.get("state") == "patched", "auth scope apply should converge to patched state", failures)
        expect(bool(auth_applied.get("patched")), "auth scope apply should report patched=true", failures)
        auth_text = (auth_dist_dir / "models-BAhq8aE1.js").read_text(encoding="utf-8")
        expect("function resolveModelsAuthAgentFlag(rawAgentId) {" in auth_text, "patched models auth helper should include argv agent resolver", failures)
        expect("const resolvedAgentId = resolveRequestedModelsAuthAgentId(config, resolveModelsAuthAgentFlag(rawAgentId));" in auth_text, "patched models auth helper should resolve the requested agent id", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS openclaw_runtime_patch_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
