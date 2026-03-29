#!/usr/bin/env python3
"""Thin structured proposal transport owned by the fastlane proposal agent config."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import time
from typing import Any

import ctl_foundation_io
import codex_temporal_directive_proposal as proposal_contract


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fastlane proposal transport for temporal/directive extraction")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--main-profile", default="fastlane")
    parser.add_argument("--proposal-agent", default="proposal")
    parser.add_argument("--thinking", default="low")
    parser.add_argument("--timeout-seconds", type=int, default=15)
    return parser.parse_args()


def proposal_agent_dir(main_profile: str, proposal_agent: str) -> pathlib.Path:
    profile_dir = pathlib.Path.home() / f".openclaw-{proposal_contract.coerce_text(main_profile) or 'fastlane'}"
    return profile_dir / "agents" / (proposal_contract.coerce_text(proposal_agent) or "proposal") / "agent"


def read_json(path: pathlib.Path) -> dict[str, Any]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return raw if isinstance(raw, dict) else {}


def resolve_agent_model(agent_dir: pathlib.Path, requested_agent: str) -> tuple[str, str]:
    models_path = agent_dir / "models.json"
    if not models_path.exists():
        return "", f"proposal agent missing models.json: {requested_agent}"
    payload = read_json(models_path)
    providers = payload.get("providers") if isinstance(payload.get("providers"), dict) else {}
    provider = providers.get("openai-codex") if isinstance(providers.get("openai-codex"), dict) else {}
    models = provider.get("models") if isinstance(provider.get("models"), list) else []
    for item in models:
        if not isinstance(item, dict):
            continue
        model_id = proposal_contract.coerce_text(item.get("id"))
        if model_id:
            return model_id, ""
    return "", f"proposal agent has no openai-codex model: {requested_agent}"


def resolve_auth_profile_ref(agent_dir: pathlib.Path, main_profile: str) -> str:
    payload = read_json(agent_dir / "auth-profiles.json")
    profiles = payload.get("profiles") if isinstance(payload.get("profiles"), dict) else {}
    keys = [proposal_contract.coerce_text(key) for key in profiles.keys() if proposal_contract.coerce_text(key)]
    return keys[0] if keys else proposal_contract.coerce_text(main_profile) or "fastlane"


def proposal_session_hash(parse_input: dict[str, Any]) -> str:
    seed = "|".join(
        [
            proposal_contract.coerce_text(parse_input.get("raw_utterance")),
            proposal_contract.coerce_text(parse_input.get("timestamp")),
            proposal_contract.coerce_text(parse_input.get("current_time_iso")),
            proposal_contract.coerce_text(parse_input.get("session_key")),
        ]
    )
    return hashlib.sha1(seed.encode("utf-8", errors="replace")).hexdigest()[:12]


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    if not workspace.exists():
        print(json.dumps({"status": "FAIL", "reason": f"workspace not found: {workspace}"}, ensure_ascii=True))
        return 1
    try:
        parse_input = proposal_contract.load_input(args.input_json)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": f"proposal input invalid: {exc}"}, ensure_ascii=True))
        return 1

    agent_dir = proposal_agent_dir(str(args.main_profile), str(args.proposal_agent))
    if not agent_dir.exists():
        print(json.dumps({"status": "FAIL", "reason": f"proposal agent dir missing: {agent_dir}"}, ensure_ascii=True))
        return 1
    model_id, model_error = resolve_agent_model(agent_dir, str(args.proposal_agent))
    if model_error:
        print(json.dumps({"status": "FAIL", "reason": model_error}, ensure_ascii=True))
        return 1
    auth_profile_ref = resolve_auth_profile_ref(agent_dir, str(args.main_profile))
    proposal_script = workspace / "brain" / "tools" / "codex_temporal_directive_proposal.py"
    if not proposal_script.exists():
        print(json.dumps({"status": "FAIL", "reason": f"proposal script missing: {proposal_script}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="fastlane-proposal-input-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        input_path = tmp_dir / f"proposal-{proposal_session_hash(parse_input)}.input.json"
        input_path.write_text(json.dumps(parse_input, ensure_ascii=True), encoding="utf-8")
        command = [
            sys.executable,
            str(proposal_script),
            "--workspace",
            str(workspace),
            "--input-json",
            str(input_path),
            "--model",
            model_id,
            "--reasoning-effort",
            proposal_contract.coerce_text(getattr(args, "thinking", "")) or "low",
            "--timeout-seconds",
            str(max(5, int(args.timeout_seconds or 15))),
        ]
        started = time.perf_counter()
        try:
            proc = ctl_foundation_io.run_hidden_subprocess(
                command,
                cwd=workspace,
                timeout=max(5, int(args.timeout_seconds or 15)) + 5,
            )
        except Exception as exc:
            print(
                json.dumps(
                    {
                        "status": "FAIL",
                        "reason": proposal_contract.normalize_preview(exc, 220),
                        "latencyMs": int((time.perf_counter() - started) * 1000),
                        "transportRef": "codex_fastlane_proposal_transport",
                        "authRef": str(args.main_profile),
                        "authProfileRef": auth_profile_ref,
                        "proposalAgentRef": str(args.proposal_agent),
                        "providerRef": "openai-codex",
                    },
                    ensure_ascii=True,
                )
            )
            return 1
        latency_ms = int((time.perf_counter() - started) * 1000)
        parsed = proposal_contract.parse_json_output(proc.stdout) if hasattr(proposal_contract, "parse_json_output") else None
        if not isinstance(parsed, dict):
            try:
                parsed = json.loads(proposal_contract.coerce_text(proc.stdout))
            except Exception:
                parsed = {}
        if proc.returncode != 0 or proposal_contract.coerce_text(parsed.get("status")).upper() != "PASS":
            print(
                json.dumps(
                    {
                        "status": "FAIL",
                        "reason": proposal_contract.normalize_preview(parsed.get("reason") or proc.stderr or proc.stdout or "proposal transport failed", 220),
                        "latencyMs": latency_ms,
                        "transportRef": "codex_fastlane_proposal_transport",
                        "authRef": str(args.main_profile),
                        "authProfileRef": auth_profile_ref,
                        "proposalAgentRef": str(args.proposal_agent),
                        "providerRef": "openai-codex",
                    },
                    ensure_ascii=True,
                )
            )
            return 1
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "latencyMs": latency_ms,
                    "proposal": parsed.get("proposal") if isinstance(parsed.get("proposal"), dict) else {},
                    "transportRef": "codex_fastlane_proposal_transport",
                    "authRef": str(args.main_profile),
                    "authProfileRef": auth_profile_ref,
                    "proposalAgentRef": str(args.proposal_agent),
                    "providerRef": "openai-codex",
                },
                ensure_ascii=True,
            )
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
