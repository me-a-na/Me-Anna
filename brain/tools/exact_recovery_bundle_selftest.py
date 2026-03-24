#!/usr/bin/env python3
"""Exact recovery bundle export/restore selftest."""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile


THIS_FILE = pathlib.Path(__file__).resolve()
TOOLS_DIR = THIS_FILE.parent
WORKSPACE_DIR = TOOLS_DIR.parent.parent


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def run_powershell(script_path: pathlib.Path, *args: str, env: dict[str, str] | None = None) -> tuple[int, dict]:
    command = [
        "powershell.exe",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script_path),
        *args,
    ]
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    proc = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        env=merged_env,
    )
    text = (proc.stdout or proc.stderr or "").strip()
    parsed = json.loads(text) if text else {}
    return proc.returncode, parsed


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="exact-recovery-selftest-") as temp_root_raw:
        temp_root = pathlib.Path(temp_root_raw)
        workspace = temp_root / "workspace"
        userhome = temp_root / "userhome"
        offsite = temp_root / "offsite"
        for path in (workspace / "brain" / "tools", workspace / "brain" / "config" / "windows_task_templates", workspace / "private-state" / "full-save", userhome, offsite):
            path.mkdir(parents=True, exist_ok=True)

        for name in [
            "me_anna_exact_recovery_secret.ps1",
            "me_anna_exact_recovery_crypto.py",
            "export_exact_recovery_bundle.ps1",
            "install_me_anna_from_bundle.ps1",
            "install_me_anna_from_bundle.cmd",
            "restore_exact_recovery_bundle.ps1",
            "bootstrap_fastlane_host_from_manifest.ps1",
        ]:
            shutil.copy2(TOOLS_DIR / name, workspace / "brain" / "tools" / name)

        write_json(
            workspace / "brain" / "config" / "me_anna_exact_recovery_policy.json",
            {
                "kind": "me_anna_exact_recovery_policy_v1",
                "enabled": True,
                "offsiteRoot": str(offsite),
                "latestDirName": "latest",
                "historyDirName": "history",
                "bundleBaseName": "me-anna-exact-recovery",
                "bundleManifestName": "me-anna-exact-recovery.manifest.json",
                "historyRetentionCount": 7,
                "maxBundleAgeHours": 24,
                "rotateOnManifestChange": True,
                "rotateOnAgeExpiry": True,
                "crypto": {
                    "mode": "age_passphrase",
                    "provider": "pyrage",
                    "pythonPackageSpec": "pyrage==1.3.0",
                    "allowTestStub": True,
                },
                "dpapiSecret": {
                    "relativePath": ".openclaw-fastlane\\secrets\\me-anna-exact-recovery-passphrase.dpapi.json",
                    "entropyLabel": "me_anna_exact_recovery_passphrase_v1",
                },
                "bundleLayout": {
                    "fullSaveRelative": "private-state\\full-save",
                    "bootstrapManifestRelative": "brain\\config\\me_anna_host_bootstrap_manifest.json",
                    "taskTemplatesRelative": "brain\\config\\windows_task_templates",
                },
                "exactnessProfile": {
                    "knownOrganRecoveryOnly": True,
                    "forbidArbitrarySelfRebuild": True,
                    "requiresBackvoiceFunctionality": True,
                    "requiresPostRestoreBackvoiceDrill": True,
                    "dreamArtifactsIncludedWhenPersisted": True,
                    "constitutiveOrganIds": ["main_lane", "codex_backvoice"],
                    "scheduledTaskPrimaryTaskNames": ["OpenClaw Gateway (fastlane)"],
                    "startupFallbackAllowedTaskNames": ["OpenClaw Body Loop (fastlane)"],
                    "outOfScope": ["literal_ram_process_continuity"],
                },
            },
        )
        write_json(
            workspace / "brain" / "config" / "me_anna_host_bootstrap_manifest.json",
            {
                "schemaVersion": 1,
                "manifestDate": "2026-03-23",
                "profile": "fastlane",
                "dependencies": {"required": [], "optionalOrScopeLimited": []},
                "scheduledTasks": [],
                "restoreCoverage": {},
                "currentGatewayRuntime": {},
                "recommendedTargetRuntime": {},
            },
        )
        (workspace / "brain" / "config" / "windows_task_templates" / "dummy.task.xml").write_text("<Task />\n", encoding="utf-8")
        write_json(
            workspace / "private-state" / "full-save" / "manifest.json",
            {
                "createdAt": "2026-03-23T00:00:00Z",
                "restoreCompatibilityVersion": 3,
                "sourceRepo": {"branch": "codex/me-anna-clean", "head": "deadbeef"},
                "sourceEnvironment": {"workspace": str(workspace), "userHome": str(userhome)},
            },
        )
        (workspace / "private-state" / "full-save" / "MEMORY.md").write_text("exact recovery selftest\n", encoding="utf-8")
        (workspace / "private-state" / "full-save" / "brain_state.json").write_text('{"ok": true}\n', encoding="utf-8")

        secret_script = workspace / "brain" / "tools" / "me_anna_exact_recovery_secret.ps1"
        export_script = workspace / "brain" / "tools" / "export_exact_recovery_bundle.ps1"
        restore_script = workspace / "brain" / "tools" / "restore_exact_recovery_bundle.ps1"

        code, parsed = run_powershell(secret_script, "-Workspace", str(workspace), "-Action", "set", "-Passphrase", "me-anna-selftest-passphrase")
        expect(code == 0 and parsed.get("status") == "PASS", "passphrase set should succeed", failures)

        code, parsed = run_powershell(secret_script, "-Workspace", str(workspace), "-Action", "status")
        expect(code == 0 and bool(parsed.get("available")), "passphrase status should report available after set", failures)

        code, parsed = run_powershell(secret_script, "-Workspace", str(workspace), "-Action", "get", "-Reveal")
        expect(code == 0 and parsed.get("passphrase") == "me-anna-selftest-passphrase", "passphrase get should reveal the stored secret", failures)

        code, parsed = run_powershell(
            export_script,
            "-Workspace",
            str(workspace),
            "-UserHome",
            str(userhome),
            "-SkipCanonicalExport",
            "-Force",
            "-AllowTestStub",
            env={"ME_ANNA_EXACT_RECOVERY_CRYPTO_STUB": "1"},
        )
        expect(code == 0 and parsed.get("status") == "PASS", "exact recovery export should succeed", failures)
        latest_bundle = offsite / "latest" / "me-anna-exact-recovery.age"
        latest_manifest = offsite / "latest" / "me-anna-exact-recovery.manifest.json"
        root_launcher_ps1 = offsite / "install_me_anna_from_bundle.ps1"
        root_launcher_cmd = offsite / "install_me_anna_from_bundle.cmd"
        latest_launcher_ps1 = offsite / "latest" / "install_me_anna_from_bundle.ps1"
        latest_launcher_cmd = offsite / "latest" / "install_me_anna_from_bundle.cmd"
        expect(latest_bundle.exists(), "encrypted exact recovery bundle should exist under the latest offsite path", failures)
        expect(latest_manifest.exists(), "public bundle manifest should exist under the latest offsite path", failures)
        expect(root_launcher_ps1.exists(), "portable PowerShell launcher should exist at the bundle root", failures)
        expect(root_launcher_cmd.exists(), "portable CMD launcher should exist at the bundle root", failures)
        expect(latest_launcher_ps1.exists(), "portable PowerShell launcher should exist in the latest bundle directory", failures)
        expect(latest_launcher_cmd.exists(), "portable CMD launcher should exist in the latest bundle directory", failures)
        plaintext_zips = list(offsite.rglob("*.zip"))
        expect(not plaintext_zips, "no plaintext zip should remain in the offsite root", failures)

        state_path = workspace / "brain" / "_state" / "lifecycle" / "exact-recovery-state.json"
        expect(state_path.exists(), "exact recovery state file should be written", failures)
        if state_path.exists():
            state = json.loads(state_path.read_text(encoding="utf-8-sig"))
            expect(state.get("lastSuccessfulExportStatus") == "PASS", "exact recovery state should record lastSuccessfulExportStatus=PASS", failures)
            expect(bool(state.get("latestBundleSha256")), "exact recovery state should record latest bundle hash", failures)

        code, parsed = run_powershell(secret_script, "-Workspace", str(workspace), "-Action", "set", "-Passphrase", "wrong-passphrase")
        expect(code == 0 and parsed.get("status") == "PASS", "passphrase set for wrong-secret test should succeed", failures)

        code, parsed = run_powershell(
            restore_script,
            "-Workspace",
            str(workspace),
            "-UserHome",
            str(userhome),
            "-BundlePath",
            str(latest_bundle),
            "-DryRun",
            "-AllowTestStub",
            env={"ME_ANNA_EXACT_RECOVERY_CRYPTO_STUB": "1"},
        )
        expect(code != 0 and parsed.get("status") == "FAIL", "wrong passphrase should fail closed on restore dry-run", failures)

        code, parsed = run_powershell(secret_script, "-Workspace", str(workspace), "-Action", "set", "-Passphrase", "me-anna-selftest-passphrase")
        expect(code == 0 and parsed.get("status") == "PASS", "passphrase reset to the correct value should succeed", failures)

        code, parsed = run_powershell(
            restore_script,
            "-Workspace",
            str(workspace),
            "-UserHome",
            str(userhome),
            "-BundlePath",
            str(latest_bundle),
            "-DryRun",
            "-AllowTestStub",
            env={"ME_ANNA_EXACT_RECOVERY_CRYPTO_STUB": "1"},
        )
        expect(code == 0 and parsed.get("status") == "PASS", "restore dry-run should succeed with the correct passphrase", failures)
        expect(bool((parsed.get("bootstrap") or {}).get("status")), "restore dry-run should include bootstrap validation output", failures)

        code, parsed = run_powershell(secret_script, "-Workspace", str(workspace), "-Action", "clear")
        expect(code == 0 and parsed.get("status") == "PASS", "passphrase clear should succeed", failures)

        code, parsed = run_powershell(secret_script, "-Workspace", str(workspace), "-Action", "status")
        expect(code == 0 and not bool(parsed.get("available")), "passphrase status should report unavailable after clear", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: exact recovery bundle selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
