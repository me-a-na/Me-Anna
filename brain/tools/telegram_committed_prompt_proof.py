#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import time
from typing import Any

import me_anna_ctl_core as ctl


DEFAULT_WORKSPACE = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
DEFAULT_OPENCLAW_STATE_DIR = pathlib.Path(r"C:\Users\Ceausexu\.openclaw-fastlane")
DEFAULT_OPENCLAW_CONFIG_PATH = DEFAULT_OPENCLAW_STATE_DIR / "openclaw.json"
DEFAULT_NODE = pathlib.Path(r"C:\Program Files\nodejs\node.exe")
DEFAULT_OPENCLAW = pathlib.Path(r"C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\openclaw.mjs")


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def parse_json_from_output(text: str) -> dict[str, Any]:
    raw = text or ""
    decoder = json.JSONDecoder()
    for idx, char in enumerate(raw):
        if char != "{":
            continue
        try:
            value, _end = decoder.raw_decode(raw[idx:])
        except Exception:
            continue
        if isinstance(value, dict):
            return value
    raise ValueError(f"JSON object not found in output tail: {raw[-1000:]}")


def find_delivery_message_id(value: Any) -> str:
    if isinstance(value, dict):
        for key in ("messageId", "message_id", "telegramMessageId", "deliveryMessageId"):
            item = value.get(key)
            if isinstance(item, (str, int)) and str(item).strip():
                return str(item).strip()
        for item in value.values():
            found = find_delivery_message_id(item)
            if found:
                return found
    if isinstance(value, list):
        for item in value:
            found = find_delivery_message_id(item)
            if found:
                return found
    return ""


def run_json_command(cmd: list[str], *, cwd: pathlib.Path, env: dict[str, str], timeout: int) -> tuple[dict[str, Any], str]:
    proc = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    text = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        raise RuntimeError(f"command failed rc={proc.returncode}: {' '.join(cmd)}\n{text[-4000:]}")
    return parse_json_from_output(text), text


def run_controller_turn(args: argparse.Namespace, prompt: str, index: int) -> dict[str, Any]:
    source_message_id = f"{args.source_prefix}-{index:03d}"
    cmd = [
        sys.executable,
        "-X",
        "utf8",
        str(args.workspace / "brain" / "tools" / "turn_full_proof_harness.py"),
        "--workspace",
        str(args.workspace),
        "--prompt",
        prompt,
        "--session-key",
        args.session_key,
        "--source-surface",
        "telegram",
        "--source-message-id",
        source_message_id,
        "--timeout-seconds",
        str(args.turn_timeout_seconds),
    ]
    data, raw = run_json_command(cmd, cwd=args.workspace, env=os.environ.copy(), timeout=args.turn_timeout_seconds + 180)
    state = data.get("turnState") if isinstance(data.get("turnState"), dict) else {}
    answer = str(state.get("assistantText") or state.get("controllerReplyOnly") or "").strip()
    if not answer:
        raise RuntimeError(f"controller produced empty answer for prompt {index}: {prompt!r}\n{raw[-4000:]}")
    return {
        "sourceMessageId": source_message_id,
        "harness": data,
        "turnState": state,
        "answer": answer,
    }


def send_telegram(args: argparse.Namespace, text: str) -> tuple[dict[str, Any], str, str]:
    env = os.environ.copy()
    env["OPENCLAW_STATE_DIR"] = str(args.openclaw_state_dir)
    env["OPENCLAW_CONFIG_PATH"] = str(args.openclaw_config_path)
    cmd = [
        str(args.node),
        str(args.openclaw),
        "message",
        "send",
        "--channel",
        "telegram",
        "--target",
        args.telegram_target,
        "--message",
        text,
        "--json",
    ]
    payload, raw = run_json_command(cmd, cwd=args.workspace, env=env, timeout=args.send_timeout_seconds)
    delivery_id = find_delivery_message_id(payload)
    if not delivery_id:
        raise RuntimeError(f"Telegram send did not expose a delivery message id:\n{raw[-4000:]}")
    return payload, raw, delivery_id


def attach_delivery_receipt(args: argparse.Namespace, state: dict[str, Any], answer: str, delivery_id: str) -> dict[str, Any]:
    turn_id = str(state.get("turnId") or "").strip()
    if not turn_id:
        raise RuntimeError("turnId missing from controller turn state")
    session_key = str(state.get("sessionKey") or args.session_key).strip()
    payload = {
        "turnId": turn_id,
        "sessionKey": session_key,
        "deliveryMessageId": delivery_id,
        "telegramDeliveryMessageId": delivery_id,
        "target": args.telegram_target,
        "content": answer,
        "deliveredAt": now_iso(),
        "telegramSendCompletedAt": now_iso(),
    }
    cmd = [
        sys.executable,
        str(args.workspace / "brain" / "tools" / "me_anna_ctl_core.py"),
        "--workspace",
        str(args.workspace),
        "record-telegram-delivery-receipt",
    ]
    proc = subprocess.run(
        cmd,
        input=json.dumps(payload, ensure_ascii=True),
        cwd=str(args.workspace),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    raw = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        raise RuntimeError(f"receipt attach failed rc={proc.returncode}:\n{raw[-4000:]}")
    result = parse_json_from_output(raw)
    if str(result.get("status") or "").upper() != "PASS":
        raise RuntimeError(f"receipt attach returned non-pass: {result}")
    return result


def load_turn_state(workspace: pathlib.Path, turn_id: str) -> dict[str, Any]:
    path = workspace / "brain" / "_state" / "lifecycle" / "turn-state" / f"{turn_id}.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8-sig"))


def run_prompt(args: argparse.Namespace, prompt: str, index: int) -> dict[str, Any]:
    controller = run_controller_turn(args, prompt, index)
    state = controller["turnState"]
    answer = controller["answer"]
    send_payload, send_raw, delivery_id = send_telegram(args, answer)
    attach = attach_delivery_receipt(args, state, answer, delivery_id)
    refreshed = load_turn_state(args.workspace, str(state.get("turnId") or ""))
    validation = refreshed.get("visibleAnswerValidation") if isinstance(refreshed.get("visibleAnswerValidation"), dict) else {}
    result = {
        "index": index,
        "prompt": prompt,
        "turnId": state.get("turnId"),
        "sessionKey": state.get("sessionKey") or args.session_key,
        "answer": answer,
        "deliveryMessageId": delivery_id,
        "telegramDeliveryMessageId": refreshed.get("telegramDeliveryMessageId"),
        "visibleAnswerValidationStatus": validation.get("status"),
        "semanticFamily": (refreshed.get("turnUnderstandingContract") or {}).get("semanticFamily")
        if isinstance(refreshed.get("turnUnderstandingContract"), dict)
        else "",
        "openedSurfaceIds": (((refreshed.get("turnUnderstandingEvidence") or {}).get("mainCtlShadow") or {}).get("selectedEvidenceDeck") or {}).get("openedSurfaceIds")
        if isinstance(((refreshed.get("turnUnderstandingEvidence") or {}).get("mainCtlShadow") or {}), dict)
        else [],
        "sendPayload": send_payload,
        "attachResult": attach,
    }
    if result["telegramDeliveryMessageId"] != delivery_id:
        raise RuntimeError(f"turn state delivery id mismatch for {state.get('turnId')}: {result}")
    return result


def read_prompts(args: argparse.Namespace) -> list[str]:
    prompts = [item.strip() for item in args.prompt if item and item.strip()]
    if args.prompts_json:
        data = json.loads(pathlib.Path(args.prompts_json).read_text(encoding="utf-8-sig"))
        if isinstance(data, list):
            prompts.extend(str(item).strip() for item in data if str(item).strip())
    return prompts


def main() -> int:
    parser = argparse.ArgumentParser(description="Run committed ME-ANNA controller prompts and prove exact Telegram delivery receipts.")
    parser.add_argument("--workspace", type=pathlib.Path, default=DEFAULT_WORKSPACE)
    parser.add_argument("--openclaw-state-dir", type=pathlib.Path, default=DEFAULT_OPENCLAW_STATE_DIR)
    parser.add_argument("--openclaw-config-path", type=pathlib.Path, default=DEFAULT_OPENCLAW_CONFIG_PATH)
    parser.add_argument("--node", type=pathlib.Path, default=DEFAULT_NODE)
    parser.add_argument("--openclaw", type=pathlib.Path, default=DEFAULT_OPENCLAW)
    parser.add_argument("--telegram-target", default="685428367")
    parser.add_argument("--session-key", default="agent:main:telegram:direct:phase14e-telegram-proof-suite")
    parser.add_argument("--source-prefix", default="phase14e-telegram-proof-suite")
    parser.add_argument("--prompt", action="append", default=[])
    parser.add_argument("--prompts-json", default="")
    parser.add_argument("--turn-timeout-seconds", type=int, default=240)
    parser.add_argument("--send-timeout-seconds", type=int, default=120)
    parser.add_argument("--output-jsonl", type=pathlib.Path, default=pathlib.Path("brain/_state/lifecycle/telegram-committed-proof-suite.jsonl"))
    args = parser.parse_args()
    args.workspace = args.workspace.resolve()
    prompts = read_prompts(args)
    if not prompts:
        raise SystemExit("at least one --prompt or --prompts-json item is required")
    output_path = args.workspace / args.output_jsonl
    output_path.parent.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    for index, prompt in enumerate(prompts, start=1):
        result = run_prompt(args, prompt, index)
        results.append(result)
        with output_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({**result, "recordedAt": now_iso()}, ensure_ascii=True, sort_keys=True) + "\n")
        print(json.dumps(result, ensure_ascii=True, indent=2))
    print(json.dumps({"status": "PASS", "count": len(results), "outputJsonl": str(output_path)}, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
