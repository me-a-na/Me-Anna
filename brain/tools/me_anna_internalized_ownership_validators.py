from __future__ import annotations

from typing import Any


FORBIDDEN_OWNERS = {"backvoice"}
FORBIDDEN_TRUTH_STATUS = {"committed"}


def coerce_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def validate_backvoice_internalization(artifact: dict[str, Any] | None) -> list[str]:
    item = artifact if isinstance(artifact, dict) else {}
    if not item:
        return []
    issues: list[str] = []
    artifact_kind = coerce_text(item.get("kind")) or coerce_text(item.get("role")) or "artifact"
    owned_by = coerce_text(item.get("ownedBy")).lower()
    semantic_owner = coerce_text(item.get("semanticOwner")).lower()
    speaker_owner = coerce_text(item.get("speakerOwner")).lower()
    truth_status = coerce_text(item.get("truthStatus")).lower()
    if owned_by in FORBIDDEN_OWNERS:
        issues.append(f"{artifact_kind}:ownedBy_backvoice_forbidden")
    if semantic_owner in FORBIDDEN_OWNERS:
        issues.append(f"{artifact_kind}:semanticOwner_backvoice_forbidden")
    if speaker_owner in FORBIDDEN_OWNERS:
        issues.append(f"{artifact_kind}:speakerOwner_backvoice_forbidden")
    if bool(item.get("mayCommit")):
        issues.append(f"{artifact_kind}:mayCommit_true_forbidden")
    if bool(item.get("maySpeak")):
        issues.append(f"{artifact_kind}:maySpeak_true_forbidden")
    if truth_status in FORBIDDEN_TRUTH_STATUS:
        issues.append(f"{artifact_kind}:truthStatus_committed_forbidden")
    if artifact_kind == "internal_advisory_thought" and truth_status != "evidence_only":
        issues.append(f"{artifact_kind}:truthStatus_must_be_evidence_only")
    return issues
