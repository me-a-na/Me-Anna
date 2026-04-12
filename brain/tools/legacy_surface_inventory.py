#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import pathlib
from typing import Any


WORKSPACE_DEFAULT = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
CATALOG_REL = pathlib.Path("brain") / "config" / "me_anna_legacy_surface_catalog.json"
STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "legacy-surface-inventory-state.json"

CODE_SEARCH_ROOTS = (
    pathlib.Path("brain") / "tools",
    pathlib.Path("brain") / "config",
    pathlib.Path(".openclaw") / "extensions" / "brain-autorecall",
    pathlib.Path("vendor") / "openclaw-src" / "src",
)


def now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_json(path: pathlib.Path, fallback: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return fallback


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ME-ANNA legacy surface inventory")
    parser.add_argument("--workspace", default=str(WORKSPACE_DEFAULT))
    parser.add_argument("--viewer-path", default="")
    parser.add_argument("--no-persist", action="store_true")
    return parser.parse_args()


def viewer_path_default(workspace: pathlib.Path, catalog: dict[str, Any]) -> pathlib.Path | None:
    configured = coerce_text(catalog.get("viewerPathDefault"))
    if configured:
        return pathlib.Path(configured)
    candidate = pathlib.Path.home() / "Downloads" / "me_anna_unified_viewer_v7_oneness_map.html"
    return candidate


def extract_viewer_tree(payload: str) -> dict[str, Any]:
    marker = "const tree = "
    start = payload.find(marker)
    if start < 0:
        return {}
    start += len(marker)
    raw = payload[start:].lstrip()
    if not raw.startswith("{"):
        return {}
    depth = 0
    in_string = False
    escape = False
    end_index = -1
    for index, char in enumerate(raw):
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
            continue
        if char == "{":
            depth += 1
            continue
        if char == "}":
            depth -= 1
            if depth == 0:
                end_index = index + 1
                break
    if end_index <= 0:
        return {}
    raw = raw[:end_index].strip()
    try:
        parsed = json.loads(raw)
    except Exception:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def collect_viewer_node_ids(node: dict[str, Any], out: set[str]) -> None:
    node_id = coerce_text(node.get("id"))
    if node_id:
        out.add(node_id)
    for child in node.get("children") if isinstance(node.get("children"), list) else []:
        if isinstance(child, dict):
            collect_viewer_node_ids(child, out)


def load_viewer_roles(viewer_path: pathlib.Path | None) -> tuple[set[str], dict[str, Any]]:
    if not viewer_path or not viewer_path.exists():
        return set(), {"available": False, "viewerPath": str(viewer_path) if viewer_path else "", "reason": "viewer_missing"}
    try:
        raw = viewer_path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        return set(), {"available": False, "viewerPath": str(viewer_path), "reason": normalize_preview(exc, 220)}
    tree = extract_viewer_tree(raw)
    if not tree:
        return set(), {"available": False, "viewerPath": str(viewer_path), "reason": "viewer_tree_not_found"}
    node_ids: set[str] = set()
    collect_viewer_node_ids(tree, node_ids)
    return node_ids, {
        "available": True,
        "viewerPath": str(viewer_path),
        "nodeCount": len(node_ids),
    }


def iter_search_files(workspace: pathlib.Path) -> list[pathlib.Path]:
    out: list[pathlib.Path] = []
    for root_rel in CODE_SEARCH_ROOTS:
        root = workspace / root_rel
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            suffix = path.suffix.lower()
            if suffix not in {".py", ".ts", ".tsx", ".js", ".json", ".ps1", ".md"}:
                continue
            out.append(path)
    return out


def search_terms(paths: list[pathlib.Path], terms: list[str], *, limit: int = 24, exclude_paths: set[str] | None = None) -> list[dict[str, Any]]:
    normalized_terms = [coerce_text(item) for item in terms if coerce_text(item)]
    if not normalized_terms:
        return []
    excluded = {item.lower() for item in (exclude_paths or set())}
    matches: list[dict[str, Any]] = []
    for path in paths:
        if str(path).lower() in excluded:
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            continue
        for line_number, line in enumerate(lines, start=1):
            for term in normalized_terms:
                if term in line:
                    matches.append(
                        {
                            "path": str(path).replace("\\", "/"),
                            "line": line_number,
                            "match": term,
                            "preview": normalize_preview(line, 220),
                        }
                    )
                    if len(matches) >= limit:
                        return matches
    return matches


def load_recent_runtime_files(workspace: pathlib.Path) -> list[pathlib.Path]:
    candidates: list[pathlib.Path] = []
    turn_state_dir = workspace / "brain" / "_state" / "lifecycle" / "turn-state"
    debug_dir = workspace / "brain" / "_state" / "lifecycle" / "debug-context"
    for directory in (turn_state_dir, debug_dir):
        if directory.exists():
            files = sorted(
                [path for path in directory.glob("*.json") if path.is_file()],
                key=lambda item: item.stat().st_mtime,
                reverse=True,
            )
            candidates.extend(files[:6])
    for rel in (
        pathlib.Path("brain") / "_state" / "lifecycle" / "active-self-workspace.json",
        pathlib.Path("brain") / "_state" / "lifecycle" / "controller-daemon-events.jsonl",
        pathlib.Path("brain") / "_state" / "lifecycle" / "reply-surface-deploy-state.json",
        pathlib.Path("brain") / "_state" / "lifecycle" / "gateway-service-state.json",
    ):
        path = workspace / rel
        if path.exists():
            candidates.append(path)
    session_root = pathlib.Path.home() / ".openclaw-fastlane" / "agents" / "main" / "sessions"
    if session_root.exists():
        session_files = sorted(
            [path for path in session_root.glob("*.jsonl") if path.is_file()],
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        )
        candidates.extend(session_files[:4])
    log_dir = pathlib.Path(r"C:\tmp\openclaw")
    if log_dir.exists():
        log_files = sorted(
            [path for path in log_dir.glob("openclaw-*.log") if path.is_file()],
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        )
        candidates.extend(log_files[:2])
    deduped: list[pathlib.Path] = []
    seen: set[str] = set()
    for path in candidates:
        key = str(path).lower()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(path)
    return deduped


def classify_surface(spec: dict[str, Any], *, viewer_roles: list[str], static_callers: list[dict[str, Any]], runtime_evidence: list[dict[str, Any]], selftest_matches: list[dict[str, Any]]) -> tuple[str, dict[str, Any]]:
    classification = coerce_text(spec.get("classificationBase")).lower() or "compatibility"
    viewer_role_required = bool(spec.get("viewerRoleRequired"))
    controller_role_required = bool(spec.get("controllerTruthRoleRequired"))
    replacement_ready = bool(coerce_text(spec.get("replacementSurface")))
    viewer_blocks_deletion = viewer_role_required and bool(viewer_roles)
    controller_blocks_deletion = controller_role_required
    static_blocks_deletion = bool(static_callers)
    runtime_blocks_deletion = bool(runtime_evidence)
    selftest_blocks_deletion = bool(selftest_matches)
    allow_dead = bool(spec.get("allowDead"))
    proven_safe = (
        not viewer_blocks_deletion
        and not controller_blocks_deletion
        and not static_blocks_deletion
        and not runtime_blocks_deletion
        and not selftest_blocks_deletion
        and replacement_ready
        and allow_dead
    )
    if proven_safe:
        classification = "dead"
    delete_gate = {
        "viewerBlocksDeletion": viewer_blocks_deletion,
        "controllerTruthBlocksDeletion": controller_blocks_deletion,
        "staticCallersBlockDeletion": static_blocks_deletion,
        "runtimeEvidenceBlocksDeletion": runtime_blocks_deletion,
        "selftestDependenceBlocksDeletion": selftest_blocks_deletion,
        "replacementSurfaceReady": replacement_ready,
        "provenSafeToDelete": proven_safe,
    }
    return classification, delete_gate


def build_inventory(workspace: pathlib.Path, *, viewer_path: pathlib.Path | None = None, persist: bool = False) -> dict[str, Any]:
    workspace = workspace.resolve()
    catalog = read_json(workspace / CATALOG_REL, {})
    if not isinstance(catalog, dict):
        return {"status": "FAIL", "reason": "invalid_catalog"}
    viewer_path = viewer_path or viewer_path_default(workspace, catalog)
    viewer_nodes, viewer_meta = load_viewer_roles(viewer_path)
    search_files = iter_search_files(workspace)
    runtime_files = load_recent_runtime_files(workspace)
    excluded_static_paths = {
        str((workspace / CATALOG_REL).resolve()),
        str((workspace / STATE_REL).resolve()),
    }
    surfaces_payload = catalog.get("surfaces") if isinstance(catalog.get("surfaces"), list) else []
    surfaces: list[dict[str, Any]] = []
    counts = {"canonical": 0, "compatibility": 0, "transitional": 0, "dead": 0}
    for raw_surface in surfaces_payload:
        if not isinstance(raw_surface, dict):
            continue
        viewer_role_candidates = [coerce_text(item) for item in list(raw_surface.get("viewerRoleCandidates") or []) if coerce_text(item)]
        matched_viewer_roles = [item for item in viewer_role_candidates if item in viewer_nodes]
        missing_viewer_roles = [item for item in viewer_role_candidates if item not in viewer_nodes]
        static_callers = search_terms(
            search_files,
            [coerce_text(item) for item in list(raw_surface.get("staticCallerTerms") or [])],
            limit=24,
            exclude_paths=excluded_static_paths,
        )
        runtime_evidence = search_terms(runtime_files, [coerce_text(item) for item in list(raw_surface.get("runtimeEvidencePatterns") or [])], limit=16)
        selftest_roots = [path for path in search_files if path.name.endswith("selftest.py") or path.name.endswith(".test.ts")]
        selftest_matches = search_terms(selftest_roots, [coerce_text(item) for item in list(raw_surface.get("selftestTerms") or [])], limit=16)
        classification, delete_gate = classify_surface(
            raw_surface,
            viewer_roles=matched_viewer_roles,
            static_callers=static_callers,
            runtime_evidence=runtime_evidence,
            selftest_matches=selftest_matches,
        )
        counts[classification] = counts.get(classification, 0) + 1
        surfaces.append(
            {
                "surfaceId": coerce_text(raw_surface.get("surfaceId")),
                "layer": coerce_text(raw_surface.get("filePath")),
                "currentRole": coerce_text(raw_surface.get("currentRole")),
                "viewerRole": matched_viewer_roles,
                "viewerRoleMissing": missing_viewer_roles,
                "controllerTruthRole": coerce_text(raw_surface.get("controllerTruthRole")),
                "classification": classification,
                "replacementSurface": coerce_text(raw_surface.get("replacementSurface")),
                "staticCallers": static_callers,
                "runtimeEvidence": runtime_evidence,
                "selftestDependence": selftest_matches,
                "deleteGate": delete_gate,
                "notes": coerce_text(raw_surface.get("notes")),
            }
        )
    summary = (
        f"classified {len(surfaces)} surfaces: "
        f"canonical={counts.get('canonical', 0)}, compatibility={counts.get('compatibility', 0)}, "
        f"transitional={counts.get('transitional', 0)}, dead={counts.get('dead', 0)}"
    )
    result = {
        "status": "PASS",
        "kind": "me_anna_legacy_surface_inventory_v1",
        "generatedAt": now_iso(),
        "workspace": str(workspace),
        "viewer": viewer_meta,
        "catalogPath": str((workspace / CATALOG_REL).resolve()),
        "statePath": str((workspace / STATE_REL).resolve()),
        "summary": summary,
        "classificationCounts": counts,
        "surfaces": surfaces,
    }
    if persist:
        write_json(workspace / STATE_REL, result)
    return result


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / STATE_REL, {})
    return payload if isinstance(payload, dict) else {}


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    viewer_path = pathlib.Path(args.viewer_path).resolve() if coerce_text(args.viewer_path) else None
    result = build_inventory(workspace, viewer_path=viewer_path, persist=not bool(args.no_persist))
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if coerce_text(result.get("status")).upper() == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
