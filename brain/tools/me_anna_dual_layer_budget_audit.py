#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import pathlib
from datetime import datetime, timezone
from typing import Any

import me_anna_call_budget


DUAL_LAYER_BUDGET_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "dual-layer-budget-audit-state.json"
OUTER_SIMPLE_INPUT_MAX = 12000
OUTER_NORMAL_INPUT_MAX = 32000


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def usage_input_tokens(usage: dict[str, Any]) -> int:
    for key in ("input_tokens", "inputTokens", "prompt_tokens", "promptTokens"):
        value = coerce_int(usage.get(key), -1)
        if value >= 0:
            return value
    return 0


def usage_output_tokens(usage: dict[str, Any]) -> int:
    for key in ("output_tokens", "outputTokens", "completion_tokens", "completionTokens"):
        value = coerce_int(usage.get(key), -1)
        if value >= 0:
            return value
    return 0


def normalize_usage(value: Any) -> dict[str, Any]:
    item = value if isinstance(value, dict) else {}
    input_tokens = usage_input_tokens(item)
    output_tokens = usage_output_tokens(item)
    total_tokens = coerce_int(item.get("total_tokens") or item.get("totalTokens"), input_tokens + output_tokens)
    return {
        "inputTokens": max(0, input_tokens),
        "outputTokens": max(0, output_tokens),
        "totalTokens": max(0, total_tokens),
        "raw": item,
    }


def looks_like_usage(value: Any) -> bool:
    item = value if isinstance(value, dict) else {}
    keys = set(item.keys())
    return bool(
        keys.intersection(
            {
                "input_tokens",
                "inputTokens",
                "prompt_tokens",
                "promptTokens",
                "output_tokens",
                "outputTokens",
                "completion_tokens",
                "completionTokens",
                "total_tokens",
                "totalTokens",
            }
        )
    )


def walk_usage(value: Any, path: str = "$") -> list[tuple[str, dict[str, Any]]]:
    found: list[tuple[str, dict[str, Any]]] = []
    if isinstance(value, dict):
        if looks_like_usage(value):
            found.append((path, normalize_usage(value)))
        for key, child in value.items():
            found.extend(walk_usage(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(walk_usage(child, f"{path}[{index}]"))
    return found


def classify_outer_usage(input_tokens: int, *, controller_reply_only: bool = False) -> dict[str, str]:
    if controller_reply_only and input_tokens == 0:
        return {"budgetClass": "bypassed_outer_model", "policyAction": "allow"}
    if input_tokens <= OUTER_SIMPLE_INPUT_MAX:
        return {"budgetClass": "outer_simple", "policyAction": "allow"}
    if input_tokens <= OUTER_NORMAL_INPUT_MAX:
        return {"budgetClass": "outer_normal", "policyAction": "allow"}
    return {"budgetClass": "outer_over_budget", "policyAction": "investigate"}


def iter_jsonl_files(state_dir: pathlib.Path) -> list[pathlib.Path]:
    if not state_dir.exists():
        return []
    jsonl_files = sorted(
        {path for path in state_dir.rglob("*.jsonl") if path.is_file()},
        key=lambda path: path.stat().st_mtime if path.exists() else 0,
        reverse=True,
    )
    aggregate_files = sorted(
        {path for path in state_dir.rglob("*.json") if path.is_file() and "session" in path.name.lower()},
        key=lambda path: path.stat().st_mtime if path.exists() else 0,
        reverse=True,
    )
    return [*jsonl_files, *aggregate_files]


def extract_outer_usage(
    state_dirs: list[pathlib.Path],
    *,
    latest: int = 20,
    session_filter: str = "",
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for state_dir in state_dirs:
        for path in iter_jsonl_files(state_dir):
            if len(records) >= latest:
                return records
            try:
                text = path.read_text(encoding="utf-8-sig", errors="replace")
            except Exception:
                continue
            if path.suffix.lower() == ".jsonl":
                numbered_lines = list(enumerate(text.splitlines(), start=1))
                numbered_lines.reverse()
                record_kind = "session_jsonl"
            else:
                numbered_lines = [(1, text)]
                record_kind = "session_aggregate"
            for line_number, line in numbered_lines:
                if not line.strip():
                    continue
                if session_filter and session_filter not in line and session_filter not in str(path):
                    continue
                try:
                    payload = json.loads(line)
                except Exception:
                    continue
                for usage_path, usage in walk_usage(payload):
                    input_tokens = max(0, coerce_int(usage.get("inputTokens")))
                    classification = classify_outer_usage(input_tokens)
                    records.append(
                        {
                            "layer": "outerOpenClaw",
                            "stateDir": str(state_dir),
                            "file": str(path),
                            "line": line_number,
                            "recordKind": record_kind,
                            "usagePath": usage_path,
                            "inputTokens": input_tokens,
                            "outputTokens": max(0, coerce_int(usage.get("outputTokens"))),
                            "totalTokens": max(0, coerce_int(usage.get("totalTokens"))),
                            "budgetClass": classification["budgetClass"],
                            "policyAction": classification["policyAction"],
                            "sessionFilterMatched": bool(session_filter),
                        }
                    )
                    if len(records) >= latest:
                        return records
    return records


def hidden_main_ctl_summary(workspace: pathlib.Path) -> dict[str, Any]:
    state = me_anna_call_budget.load_state(workspace)
    latest_preflight = state.get("latestMainPreflight") if isinstance(state.get("latestMainPreflight"), dict) else {}
    latest_recorded = state.get("latestMainRecordedCall") if isinstance(state.get("latestMainRecordedCall"), dict) else {}
    latest_over = state.get("latestOverBudgetDecision") if isinstance(state.get("latestOverBudgetDecision"), dict) else {}
    return {
        "layer": "hiddenMainCtl",
        "latestPreflight": latest_preflight,
        "latestRecordedCall": latest_recorded,
        "latestOverBudgetDecision": latest_over,
        "recentP50MainInputTokens": max(0, coerce_int(state.get("recentP50MainInputTokens"))),
        "recentP95MainInputTokens": max(0, coerce_int(state.get("recentP95MainInputTokens"))),
    }


def build_audit(
    *,
    workspace: pathlib.Path,
    state_dirs: list[pathlib.Path],
    latest: int = 20,
    session_filter: str = "",
) -> dict[str, Any]:
    hidden = hidden_main_ctl_summary(workspace)
    outer = extract_outer_usage(state_dirs, latest=latest, session_filter=session_filter)
    return {
        "kind": "me_anna_dual_layer_budget_audit_v1",
        "createdAt": now_iso(),
        "workspace": str(workspace),
        "hiddenMainCtl": hidden,
        "outerOpenClaw": {
            "stateDirs": [str(path) for path in state_dirs],
            "sessionFilter": session_filter,
            "latestUsage": outer,
            "latestUsageCount": len(outer),
        },
        "summary": {
            "hiddenLatestTotalInputTokens": max(0, coerce_int((hidden.get("latestRecordedCall") or {}).get("totalInputTokens"))),
            "outerLatestInputTokens": max(0, coerce_int((outer[0] if outer else {}).get("inputTokens"))),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit ME-ANNA hidden Main/CTL and outer OpenClaw token budgets separately.")
    parser.add_argument("--workspace", default=str(pathlib.Path.cwd()))
    parser.add_argument("--main-state", default=r"C:\Users\Ceausexu\.openclaw-fastlane")
    parser.add_argument("--backvoice-state", default=r"C:\Users\Ceausexu\.openclaw-fastlane-backvoice")
    parser.add_argument("--latest", type=int, default=20)
    parser.add_argument("--session-filter", default="")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    workspace = pathlib.Path(args.workspace).resolve()
    state_dirs = [pathlib.Path(args.main_state), pathlib.Path(args.backvoice_state)]
    audit = build_audit(
        workspace=workspace,
        state_dirs=state_dirs,
        latest=max(1, min(200, int(args.latest))),
        session_filter=coerce_text(args.session_filter),
    )
    write_json(workspace / DUAL_LAYER_BUDGET_STATE_REL, audit)
    if args.json:
        print(json.dumps(audit, ensure_ascii=True, indent=2))
    else:
        print(
            "hiddenLatestTotalInputTokens=%s outerLatestInputTokens=%s outerUsageCount=%s"
            % (
                audit["summary"]["hiddenLatestTotalInputTokens"],
                audit["summary"]["outerLatestInputTokens"],
                audit["outerOpenClaw"]["latestUsageCount"],
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
