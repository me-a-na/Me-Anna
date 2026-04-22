#!/usr/bin/env python3
"""Generate the reality-grounded owner inventory before semantic edits."""

from __future__ import annotations

from pathlib import Path
import argparse
import json
import re
import time


PATTERNS = {
    "promptSpecificSemanticHelpers": [r"prompt_is_.*self", r"what is your purpose", r"what is your name", r"what is architect mind", r"who is anna"],
    "finalAnswerWriters": [r"assistantText", r"finalAnswerObedienceAudit", r"directReplyText"],
    "assistantTextCaptureOwners": [r"assistantText", r"assistant_answer", r"visible answer"],
    "assistantAnswerFrameBuilders": [r"assistantAnswerFrames"],
    "turnSelfPacketReaders": [r"turnSelfPacket"],
    "turnSelfPacketWriters": [r"build_turn_self_packet", r"turnSelfPacket\\s*="],
    "authoritySealReaders": [r"authoritySeal"],
    "authoritySealWriters": [r"authoritySeal\\s*="],
    "canonicalSelfInventoryFiles": [r"canonicalSelfInventory", r"compile_canonical_self_inventory"],
    "selfShapeStateFiles": [r"selfShapeState", r"SELF_SHAPE_STATE_REL"],
    "claimLedgerWriters": [r"claimLedger", r"claim-ledger", r"append_turn_claim_ledger_entries"],
    "hiddenMainRouteCallers": [r"call_main_lane", r"main_ctl_", r"mainCtlShadow"],
    "backvoiceConsultCallers": [r"backvoice", r"call_backvoice", r"ordinaryTurnConsult"],
    "legacy11dWrappers": [r"load_candidates", r"load_opportunity_state", r"candidate", r"opportunity", r"overlay", r"canary"],
    "quotedArtifactForensicsOwners": [r"quoted_artifact_forensics"],
    "localSelfAnswerOwners": [r"current_self_identity", r"current_self_topology", r"recent_followup_carry", r"selfRoutingShadow"],
    "openClawFallbackPaths": [r"openclaw agent", r"agentCommandFromIngress", r"fallback"],
}


def scan(repo: Path) -> dict[str, object]:
    tools = repo / "brain" / "tools"
    report: dict[str, object] = {key: [] for key in PATTERNS}
    prompt_hits: list[dict[str, str]] = []
    for path in tools.rglob("*.py"):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        lowered = text.lower()
        for key, patterns in PATTERNS.items():
            if any(re.search(pattern, text, flags=re.I) for pattern in patterns):
                current = report.get(key)
                if isinstance(current, list):
                    current.append(str(path))
        for literal in (
            "what is your purpose?",
            "what is your name?",
            "what is architect mind?",
            "who is anna?",
            "wtf did you just answer to?",
        ):
            if literal in lowered:
                prompt_hits.append({"path": str(path), "literal": literal})
    for key, value in list(report.items()):
        if isinstance(value, list):
            report[key] = sorted(set(str(item) for item in value))
    report["promptLiteralHits"] = prompt_hits
    report["createdAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    report = scan(workspace)
    out_dir = workspace / "brain" / "_state" / "proof"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"preflight-owner-inventory-{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

