#!/usr/bin/env python3
"""Build a reverse dependency and coherence map for the ME-ANNA docs corpus."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

import sys

THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import me_anna_ctl


DOCS_ROOT_REL = pathlib.Path("docs")
OUTPUT_DOC_REL = DOCS_ROOT_REL / "ME_ANNA_DOC_DEPENDENCY_MAP.md"
OUTPUT_HTML_REL = DOCS_ROOT_REL / "ME_ANNA_DOC_DEPENDENCY_MAP.html"
OUTPUT_JSON_REL = pathlib.Path("brain") / "_state" / "reports" / "me_anna_doc_dependency_graph.json"
OPERATOR_TRUTH_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "operator-truth-reconciliation-state.json"

DATED_RE = re.compile(r"(20\d\d-\d\d-\d\d)")
EXPLICIT_DOC_REF_RE = re.compile(
    r"""
    docs/([A-Za-z0-9_\-\.]+\.md)
    |
    \[.*?\]\([^)]*/docs/([A-Za-z0-9_\-\.]+\.md)\)
    |
    `([A-Za-z0-9_\-\.]+\.md)`
    """,
    re.VERBOSE,
)
DEPENDS_ON_HINTS = (
    "landed on top of",
    "depends on",
    "depends upon",
    "the next frontier",
    "the missing piece was",
    "follow-on backlog",
    "under ",
    "after ",
)

CANONICAL_NAME_SET = {
    "ME_ANNA_CANONICAL_IMPLEMENTATION_SPEC_2026-03-18.md",
    "ME_ANNA_MASTER_IMPLEMENTATION_AUDIT.md",
    "ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md",
    "ME_ANNA_MISSION_DOCTRINE.md",
    "ME_ANNA_CLAIM_LADDER.md",
    "ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md",
    "HEADVOICE_DFN_PROTOCOL.md",
    "PHASE_C_AUTONOMY_CONTRACT.md",
}

CANONICAL_ALIAS_MAP = {
    "ME_ANNA_MASTER_IMPLEMENTATION_AUDIT.md": ("master implementation audit", "implementation audit"),
    "ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md": ("consciousness checkpoint roadmap", "roadmap"),
    "ME_ANNA_CANONICAL_IMPLEMENTATION_SPEC_2026-03-18.md": ("canonical implementation spec",),
    "ME_ANNA_MISSION_DOCTRINE.md": ("mission doctrine",),
    "ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md": ("operator truth reconciliation", "truth reconciliation"),
    "ME_ANNA_ORDINARY_TURN_INNER_CONSULTATION_ESCALATION_2026-03-22.md": ("ordinary-turn inner consultation escalation", "ordinary turn inner consultation escalation"),
    "ME_ANNA_SEMANTIC_CONTROL_LAYER_PART1_2026-03-23.md": ("semantic control layer",),
    "ME_ANNA_OPERATOR_DIRECTIVE_CONTRACT_2026-03-23.md": ("operator directive contract",),
    "ME_ANNA_FULL_SUBSYSTEM_AUDIT_2026-03-20.md": ("full subsystem audit",),
    "HEADVOICE_DFN_PROTOCOL.md": ("headvoice dfn protocol", "dfn protocol"),
    "PHASE_C_AUTONOMY_CONTRACT.md": ("phase-c autonomy contract", "phase c autonomy contract"),
}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def ascii_safe(value: Any) -> str:
    text = coerce_text(value)
    replacements = {
        "\u2013": "-",
        "\u2014": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2026": "...",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.encode("ascii", "ignore").decode("ascii")


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: pathlib.Path, payload: Any) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def write_text(path: pathlib.Path, text: str) -> None:
    ensure_parent(path)
    path.write_text(text, encoding="utf-8")


def first_h1(text: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def date_info(name: str, text: str) -> tuple[str, str]:
    match = DATED_RE.search(name)
    if match:
        return "dated", match.group(1)
    match = DATED_RE.search(text[:500])
    return ("dated", match.group(1)) if match else ("undated", "")


def doc_family(name: str) -> str:
    stem = pathlib.Path(name).stem
    stem = re.sub(r"_CHECKPOINT(?=_|$)", "", stem)
    stem = re.sub(r"_V\d+(?=_|$)", "", stem)
    stem = re.sub(r"_FRESH(?=_|$)", "", stem)
    stem = re.sub(r"_(20\d\d-\d\d-\d\d)(?:_FRESH)?$", "", stem)
    return stem


def doc_kind(name: str, title: str) -> str:
    upper = name.upper()
    title_upper = title.upper()
    if name in CANONICAL_NAME_SET:
        return "canonical"
    if "ROADMAP" in upper or "PLAN" in upper:
        return "roadmap"
    if "AUDIT" in upper or "CLOSEOUT" in upper:
        return "audit"
    if "CHECKPOINT" in upper:
        return "checkpoint"
    if "STAGE4_EXTERNAL" in upper or "STAGE3_INTERNAL_PROOF" in upper:
        return "external-proof"
    if upper in {"BODY_V1_KICKOFF.MD", "FULL_BRAIN_RESTORE.MD", "HEADVOICE_DFN_PROTOCOL.MD", "GATEWAY_SELF_RESTART_HANDOFF.MD", "OPERATIONS_A_TO_Z.MD", "SESSION_LOG_AUTOSAVE.MD"}:
        return "ops/protocol"
    if "RESTORE" in upper or "BOOTSTRAP" in upper or "HANDOFF" in upper:
        return "session/restore/support"
    if title_upper.startswith("ME-ANNA"):
        return "tranche"
    return "support"


def historical_role(kind: str, name: str) -> str:
    if name == "ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md":
        return "current_truth_owner"
    if kind in {"canonical", "roadmap", "audit"}:
        return "current_truth_owner"
    if kind == "checkpoint":
        return "checkpoint_evidence"
    if kind in {"ops/protocol", "session/restore/support"}:
        return "support_note"
    return "historical_record"


def current_claim_weight(role: str) -> str:
    if role == "current_truth_owner":
        return "normative"
    if role == "support_note":
        return "informative"
    if role == "checkpoint_evidence":
        return "historical_only"
    return "informative"


def doc_group(kind: str, name: str) -> str:
    upper = name.upper()
    if "MISSION_DOCTRINE" in upper or "CLAIM_LADDER" in upper:
        return "doctrine/foundations"
    if "OUTBOUND" in upper or "CHECKIN" in upper or "RECIPROCITY" in upper or "TEMPORAL" in upper:
        return "reciprocity/outbound"
    if "CONSULT" in upper or "BACKVOICE" in upper or "SEMANTIC" in upper or "HEADVOICE" in upper:
        return "consult/provenance"
    if "STAGE4" in upper or "STAGE3" in upper or "AUDIT" in upper or "PROOF" in upper:
        return "proof/audit"
    if "RESTORE" in upper or "CONTINUITY" in upper or "BOOTSTRAP" in upper:
        return "controller/runtime floor"
    if kind == "checkpoint":
        return "checkpoints/history"
    if kind in {"ops/protocol", "session/restore/support"}:
        return "ops/protocol"
    return "controller/runtime floor"


def relative_path(path: pathlib.Path, root: pathlib.Path) -> str:
    return str(path.resolve().relative_to(root.resolve())).replace("\\", "/")


def build_doc_nodes(workspace: pathlib.Path) -> dict[str, dict[str, Any]]:
    docs_root = workspace / DOCS_ROOT_REL
    nodes: dict[str, dict[str, Any]] = {}
    for path in sorted(docs_root.glob("*.md")):
        if path.name == OUTPUT_DOC_REL.name:
            continue
        text = read_text(path)
        title = first_h1(text) or pathlib.Path(path.name).stem
        date_class, date_value = date_info(path.name, text)
        kind = doc_kind(path.name, title)
        role = historical_role(kind, path.name)
        nodes[path.name] = {
            "docId": pathlib.Path(path.name).stem,
            "title": title,
            "path": relative_path(path, workspace),
            "name": path.name,
            "dateClass": date_class,
            "dateValue": date_value,
            "docFamily": doc_family(path.name),
            "docKind": kind,
            "historicalRole": role,
            "currentClaimWeight": current_claim_weight(role),
            "group": doc_group(kind, path.name),
            "lineCount": len(text.splitlines()),
        }
    return nodes


def classify_edge(line_text: str) -> tuple[str, str]:
    lowered = line_text.lower()
    if "supersed" in lowered:
        return "superseded_by", "high"
    if "proof" in lowered or "evidence" in lowered or "signoff" in lowered:
        return "depends_on_proof", "high"
    if "policy" in lowered or "doctrine" in lowered or "contract" in lowered:
        return "depends_on_policy", "medium"
    if "runtime" in lowered or "controller" in lowered or "live floor" in lowered:
        return "depends_on_runtime_floor", "medium"
    if "queued_for_review" in lowered or "pending_backvoice" in lowered or "queued_operator_message" in lowered:
        return "depends_on_queue_truth", "medium"
    if "consult" in lowered or "backvoice" in lowered or "provenance" in lowered:
        return "depends_on_consult_truth", "medium"
    if "outbound" in lowered or "check-in" in lowered or "checkin" in lowered or "contact" in lowered:
        return "depends_on_outbound_truth", "medium"
    if any(token in lowered for token in DEPENDS_ON_HINTS):
        return "depends_on_claim", "medium"
    return "explicit_ref", "explicit"


def explicit_reference_edges(workspace: pathlib.Path, nodes: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    docs_root = workspace / DOCS_ROOT_REL
    edges: list[dict[str, Any]] = []
    for path in sorted(docs_root.glob("*.md")):
        if path.name == OUTPUT_DOC_REL.name:
            continue
        text = read_text(path)
        source = nodes[path.name]
        for line_number, line in enumerate(text.splitlines(), start=1):
            refs = set()
            for match in EXPLICIT_DOC_REF_RE.finditer(line):
                ref_name = next((item for item in match.groups() if item), "")
                ref_name = pathlib.Path(ref_name).name
                if ref_name and ref_name in nodes and ref_name != path.name:
                    refs.add(ref_name)
            for ref_name in sorted(refs):
                edge_type, confidence = classify_edge(line)
                edges.append(
                    {
                        "sourceDocId": source["docId"],
                        "targetDocId": nodes[ref_name]["docId"],
                        "edgeType": edge_type,
                        "confidence": confidence,
                        "rationale": normalize_preview(line, 220),
                        "sourceExcerpt": normalize_preview(line, 220),
                        "sourceLine": line_number,
                    }
                )
    return edges


def lineage_edges(nodes: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    by_family: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for node in nodes.values():
        by_family[node["docFamily"]].append(node)
    edges: list[dict[str, Any]] = []
    for family, items in by_family.items():
        if len(items) < 2:
            continue
        sorted_items = sorted(
            items,
            key=lambda item: (
                0 if item["docKind"] != "checkpoint" else 1,
                item["dateValue"] or "9999-99-99",
                item["name"],
            ),
        )
        parent = next((item for item in sorted_items if item["docKind"] != "checkpoint"), sorted_items[0])
        for item in sorted_items:
            if item["docId"] == parent["docId"]:
                continue
            edge_type = "historical_checkpoint_of" if item["docKind"] == "checkpoint" else "variant_of"
            edges.append(
                {
                    "sourceDocId": item["docId"],
                    "targetDocId": parent["docId"],
                    "edgeType": edge_type,
                    "confidence": "high",
                    "rationale": f"{item['name']} belongs to family {family} with parent {parent['name']}.",
                    "sourceExcerpt": "",
                    "sourceLine": 0,
                }
            )
    return edges


def canonical_alias_edges(workspace: pathlib.Path, nodes: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    docs_root = workspace / DOCS_ROOT_REL
    edges: list[dict[str, Any]] = []
    for path in sorted(docs_root.glob("*.md")):
        if path.name == OUTPUT_DOC_REL.name:
            continue
        text = read_text(path)
        source = nodes[path.name]
        lower_text = text.lower()
        for target_name, aliases in CANONICAL_ALIAS_MAP.items():
            if target_name == path.name or target_name not in nodes:
                continue
            for alias in aliases:
                if alias in lower_text:
                    edges.append(
                        {
                            "sourceDocId": source["docId"],
                            "targetDocId": nodes[target_name]["docId"],
                            "edgeType": "depends_on_claim",
                            "confidence": "medium",
                            "rationale": f"{source['name']} refers to canonical concept '{alias}'.",
                            "sourceExcerpt": alias,
                            "sourceLine": 0,
                        }
                    )
                    break
    return edges


def dedupe_edges(edges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[str, str, str, str]] = set()
    out: list[dict[str, Any]] = []
    for edge in edges:
        key = (
            coerce_text(edge.get("sourceDocId")),
            coerce_text(edge.get("targetDocId")),
            coerce_text(edge.get("edgeType")),
            coerce_text(edge.get("sourceExcerpt")),
        )
        if key in seen:
            continue
        seen.add(key)
        out.append(edge)
    return out


def collect_live_surfaces(workspace: pathlib.Path) -> dict[str, Any]:
    args = argparse.Namespace(workspace=str(workspace))
    return {
        "status": me_anna_ctl.cmd_status(args),
        "recover": me_anna_ctl.cmd_recover(args),
        "outboundActionReview": me_anna_ctl.cmd_outbound_action_review(args),
        "elevenDReview": me_anna_ctl.cmd_11d_review(args),
        "architectReview": me_anna_ctl.cmd_architect_review(args),
        "operatorTruthState": read_json(workspace / OPERATOR_TRUTH_STATE_REL, {}),
    }


def live_alignment_for_node(node: dict[str, Any], workspace: pathlib.Path) -> tuple[str, str, list[str]]:
    name = coerce_text(node.get("name"))
    evidence = [str(OPERATOR_TRUTH_STATE_REL)]
    if name == "ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md":
        return "aligned", "This doc is the canonical current truth owner for the reconciled reciprocity/outbound/consult branches.", evidence
    if name in {"ME_ANNA_MASTER_IMPLEMENTATION_AUDIT.md", "ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md"}:
        return "stale", "This doc historically contains broad closure wording that is now superseded by the branch truth note.", evidence
    if name == "ME_ANNA_ORDINARY_TURN_INNER_CONSULTATION_ESCALATION_2026-03-22.md":
        return "stale", "The consult policy landing still stands, but branch proof is now stricter than the original broad closeout wording.", evidence
    if any(token in name for token in ("CHECKIN", "QUEUE_ONLY", "APPROVAL_BOUNDARY_QUEUE_ONLY", "QUEUED_CHECKIN")):
        text = read_text(workspace / DOCS_ROOT_REL / name)
        if "ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md" in text:
            return "aligned", "This historical queue-stage record is preserved and explicitly superseded by the canonical reconciliation note.", evidence
        return "historical", "This is historical queue-stage evidence, not a current operator-facing capability claim.", evidence
    if node.get("historicalRole") == "checkpoint_evidence":
        return "historical", "Checkpoint evidence is historical and should not dominate current truth.", []
    if node.get("historicalRole") == "current_truth_owner":
        return "aligned", "No branch-specific contradiction was found for this current-truth owner at the node level.", []
    return "unknown", "No direct live-alignment rule matched this doc.", []


def build_live_alignment(nodes: dict[str, dict[str, Any]], workspace: pathlib.Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for node in nodes.values():
        alignment, why, refs = live_alignment_for_node(node, workspace)
        out.append(
            {
                "docId": node["docId"],
                "liveAlignment": alignment,
                "why": normalize_preview(why, 220),
                "evidenceRefs": refs[:8],
            }
        )
    return out


def build_roots(nodes: dict[str, dict[str, Any]], edges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    outgoing: dict[str, int] = defaultdict(int)
    for edge in edges:
        outgoing[coerce_text(edge.get("sourceDocId"))] += 1
    roots: list[dict[str, Any]] = []
    for node in nodes.values():
        if outgoing.get(node["docId"], 0) != 0:
            continue
        root_class = "doctrine_root" if node["group"] == "doctrine/foundations" else "proof_root" if node["group"] == "proof/audit" else "controller_root"
        roots.append({"docId": node["docId"], "rootClass": root_class, "title": node["title"]})
    return sorted(roots, key=lambda item: (item["rootClass"], item["docId"]))


def reverse_chains(nodes: dict[str, dict[str, Any]], edges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    predecessors: dict[str, list[str]] = defaultdict(list)
    for edge in edges:
        predecessors[coerce_text(edge.get("sourceDocId"))].append(coerce_text(edge.get("targetDocId")))
    sorted_nodes = sorted(
        nodes.values(),
        key=lambda node: (
            2 if node["historicalRole"] == "current_truth_owner" else 1 if node["dateClass"] == "dated" and node["dateValue"] else 0,
            node["dateValue"] or "",
            node["docId"],
        ),
        reverse=True,
    )
    chains: list[dict[str, Any]] = []
    for node in sorted_nodes:
        walk_order: list[str] = []
        queue = [node["docId"]]
        seen: set[str] = set()
        roots: set[str] = set()
        while queue:
            current = queue.pop(0)
            if current in seen:
                continue
            seen.add(current)
            walk_order.append(current)
            current_predecessors = predecessors.get(current, [])
            if not current_predecessors:
                roots.add(current)
                continue
            queue.extend(current_predecessors)
        chains.append(
            {
                "seedDocId": node["docId"],
                "walkOrder": walk_order,
                "rootDocIds": sorted(roots),
                "depth": max(0, len(walk_order) - 1),
            }
        )
    return chains


def branch_state(branches: list[dict[str, Any]], branch_key: str) -> str:
    for branch in branches:
        if coerce_text(branch.get("branchKey")) == branch_key:
            return coerce_text(branch.get("claimState"))
    return ""


def build_gaps(nodes: dict[str, dict[str, Any]], operator_truth_state: dict[str, Any]) -> list[dict[str, Any]]:
    initiative_branches = (operator_truth_state.get("operatorInitiativeTruth") or {}).get("branches") if isinstance((operator_truth_state.get("operatorInitiativeTruth") or {}), dict) else []
    consult_branches = (operator_truth_state.get("ordinaryTurnConsultTruth") or {}).get("branches") if isinstance((operator_truth_state.get("ordinaryTurnConsultTruth") or {}), dict) else []
    gaps: list[dict[str, Any]] = []

    def add_gap(gap_id: str, downstream_name: str, upstream_name: str, gap_type: str, required_state: str, actual_state: str, why: str, upgrade: str) -> None:
        gaps.append(
            {
                "gapId": gap_id,
                "downstreamDocId": nodes[downstream_name]["docId"],
                "upstreamDocId": nodes[upstream_name]["docId"],
                "gapType": gap_type,
                "requiredState": required_state,
                "actualState": actual_state,
                "whyItBlocksCoherence": normalize_preview(why, 220),
                "smallestUpgradeNeeded": normalize_preview(upgrade, 220),
            }
        )

    multi_state = branch_state(initiative_branches, "outbound_multi_send")
    long_state = branch_state(initiative_branches, "long_silence_autonomous_checkin")
    self_state = branch_state(consult_branches, "self_identity")
    relationship_state = branch_state(consult_branches, "relationship_policy")

    if multi_state not in {"implemented_and_proven"}:
        add_gap(
            "gap-broad-reciprocity-multi-send",
            "ME_ANNA_MASTER_IMPLEMENTATION_AUDIT.md",
            "ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md",
            "branch_proof_missing",
            "outbound_multi_send=implemented_and_proven",
            f"outbound_multi_send={multi_state or 'unknown'}",
            "The audit historically summarizes reciprocity/initiative broadly, but the live branch truth says multi-send delivery is not proven.",
            "Finish the multi-send controller-to-scheduler delivery path and capture a fresh two-send in-window proof.",
        )
        add_gap(
            "gap-roadmap-broad-reciprocity-multi-send",
            "ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md",
            "ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md",
            "stale_historical_claim",
            "outbound_multi_send=implemented_and_proven",
            f"outbound_multi_send={multi_state or 'unknown'}",
            "The roadmap historically reads as if reciprocity/initiative landed broadly, but current branch proof remains weaker.",
            "Keep later tranches from inheriting broad closure from the old roadmap wording.",
        )
    if long_state not in {"implemented_and_proven"}:
        add_gap(
            "gap-long-silence-autonomy",
            "ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md",
            "ME_ANNA_TEMPORAL_UNATTENDED_DURATION_QUEUE_ONLY_FOLLOW_THROUGH_2026-03-13.md",
            "queue_truth_not_delivery",
            "long_silence_autonomous_checkin=implemented_and_proven",
            f"long_silence_autonomous_checkin={long_state or 'unknown'}",
            "The long-silence chain shows queue-stage truth and expiry residue, not a fresh autonomous send proof.",
            "Upgrade the long-silence path from queue-only residue to a proof-bearing autonomous send path.",
        )
    if self_state not in {"implemented_and_proven"} or relationship_state not in {"implemented_and_proven"}:
        add_gap(
            "gap-consult-visible-provenance",
            "ME_ANNA_ORDINARY_TURN_INNER_CONSULTATION_ESCALATION_2026-03-22.md",
            "ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md",
            "artifact_chain_without_visible_provenance",
            "self_identity and relationship_policy visible consult provenance fully proven",
            f"self_identity={self_state or 'unknown'}, relationship_policy={relationship_state or 'unknown'}",
            "Fresh backvoice artifacts exist, but the controller still lacks a dedicated visible reply provenance proof layer for those consult branches.",
            "Persist a controller-owned consult provenance proof artifact or equivalent visible proof for consult-governed replies.",
        )
    return gaps


def recommended_upgrade_order(gaps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "rank": index,
            "gapId": gap["gapId"],
            "target": gap["smallestUpgradeNeeded"],
            "whyNow": gap["whyItBlocksCoherence"],
        }
        for index, gap in enumerate(gaps, start=1)
    ]


def mermaid_id(doc_id: str) -> str:
    return "N_" + re.sub(r"[^A-Za-z0-9_]", "_", doc_id)


def mermaid_class(node: dict[str, Any], alignment_by_doc: dict[str, str]) -> str:
    alignment = alignment_by_doc.get(node["docId"], "")
    if alignment == "stale":
        return "stale"
    if alignment == "contradicted":
        return "contradicted"
    if node["historicalRole"] == "checkpoint_evidence":
        return "historical"
    if node["historicalRole"] == "current_truth_owner":
        return "canonical"
    return "support"


def build_mermaid(nodes: dict[str, dict[str, Any]], edges: list[dict[str, Any]], live_alignment: list[dict[str, Any]]) -> str:
    alignment_by_doc = {item["docId"]: item["liveAlignment"] for item in live_alignment}
    groups = ("doctrine/foundations", "controller/runtime floor", "reciprocity/outbound", "consult/provenance", "proof/audit", "external review", "checkpoints/history", "ops/protocol")
    lines = ["flowchart TD"]
    by_group: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for node in nodes.values():
        by_group[node["group"]].append(node)
    for group in groups:
        items = sorted(by_group.get(group, []), key=lambda item: item["docId"])
        if not items:
            continue
        lines.append(f'  subgraph "{group}"')
        for node in items:
            label = normalize_preview(ascii_safe(node["title"]), 44).replace('"', "'")
            lines.append(f'    {mermaid_id(node["docId"])}["{label}"]')
        lines.append("  end")
    for edge in edges:
        source = mermaid_id(coerce_text(edge.get("sourceDocId")))
        target = mermaid_id(coerce_text(edge.get("targetDocId")))
        connector = "-.->" if coerce_text(edge.get("confidence")) != "explicit" else "-->"
        lines.append(f"  {source} {connector} {target}")
    lines.extend(
        [
            "  classDef canonical fill:#d7f0ff,stroke:#005a9c,color:#062341;",
            "  classDef historical fill:#f2f2f2,stroke:#777,color:#333;",
            "  classDef stale fill:#ffe7b3,stroke:#aa6c00,color:#5a3900;",
            "  classDef contradicted fill:#ffd6d6,stroke:#a40000,color:#5a0000;",
            "  classDef support fill:#e8ffe8,stroke:#2f7d32,color:#114512;",
        ]
    )
    for node in nodes.values():
        lines.append(f"  class {mermaid_id(node['docId'])} {mermaid_class(node, alignment_by_doc)};")
    return "\n".join(lines)


def build_output_doc(graph: dict[str, Any]) -> str:
    corpus = graph["corpus"]
    roots = graph["roots"][:12]
    gaps = graph["gaps"]
    chains = graph["reverseChains"][:12]
    lines = [
        "# ME-ANNA Docs Reverse-Dependency Map",
        "",
        "## Corpus Summary",
        f"- Docs scanned: {corpus['docCount']}",
        f"- Families detected: {corpus['familyCount']}",
        f"- Explicit edges: {corpus['explicitEdgeCount']}",
        f"- Total edges: {corpus['edgeCount']}",
        f"- Generated at: {graph['generatedAt']}",
        "",
        "## How To Read This Map",
        "- Every markdown doc in `docs/` is a node.",
        "- The graph mixes explicit references and labeled inferred dependencies.",
        "- `stale` means the doc's historical claim no longer matches live controller truth.",
        "- `historical` means the doc is preserved evidence, not a current truth owner.",
        "- Reverse chains walk from later/high-salience docs back toward their roots.",
        "",
        "## Latest Leaves -> Backward Chains",
    ]
    for chain in chains:
        lines.append(f"- `{ascii_safe(chain['seedDocId'])}`")
        lines.append(f"  roots: {', '.join(chain.get('rootDocIds') or []) or 'none'}")
        lines.append(f"  walk: {' -> '.join(chain.get('walkOrder') or [])}")
    lines.extend(["", "## Root Foundation Docs"])
    for root in roots:
        lines.append(f"- `{ascii_safe(root['docId'])}` ({ascii_safe(root['rootClass'])})")
    lines.extend(["", "## Coherence Graph", "```mermaid", graph["mermaid"], "```", "", "## Neural Breaks"])
    for gap in gaps:
        lines.append(f"- `{gap['gapId']}`")
        lines.append(f"  downstream: `{gap['downstreamDocId']}`")
        lines.append(f"  upstream: `{gap['upstreamDocId']}`")
        lines.append(f"  gap: `{gap['gapType']}`")
        lines.append(f"  required: {gap['requiredState']}")
        lines.append(f"  actual: {gap['actualState']}")
        lines.append(f"  why: {gap['whyItBlocksCoherence']}")
        lines.append(f"  upgrade: {gap['smallestUpgradeNeeded']}")
    lines.extend(
        [
            "",
            "## Current Live Contradictions vs Docs",
            f"- Operator initiative truth: {graph['liveOverlay']['operatorInitiativeTruthSummary']}",
            f"- Ordinary-turn consult truth: {graph['liveOverlay']['ordinaryTurnConsultTruthSummary']}",
            f"- 11D stabilization phase: {graph['liveOverlay']['activeStabilizationPhase'] or 'unknown'}",
            f"- Approval boundary summary: {graph['liveOverlay']['approvalBoundarySummary'] or 'unknown'}",
            "",
            "## Recommended Connection Order",
        ]
    )
    for item in graph["recommendedUpgradeOrder"]:
        lines.append(f"- {item['rank']}. {item['target']}")
        lines.append(f"  why now: {item['whyNow']}")
    return "\n".join(lines) + "\n"


def html_escape(text: Any) -> str:
    raw = ascii_safe(text)
    return (
        raw.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def build_output_html(graph: dict[str, Any]) -> str:
    corpus = graph["corpus"]
    gaps = graph["gaps"]
    latest_chains = graph["reverseChains"][:10]
    upgrade_items = graph["recommendedUpgradeOrder"]
    gap_items = []
    for gap in gaps:
        gap_items.append(
            "\n".join(
                [
                    "<li>",
                    f"<strong>{html_escape(gap['gapId'])}</strong><br/>",
                    f"downstream: <code>{html_escape(gap['downstreamDocId'])}</code><br/>",
                    f"upstream: <code>{html_escape(gap['upstreamDocId'])}</code><br/>",
                    f"gap: <code>{html_escape(gap['gapType'])}</code><br/>",
                    f"required: {html_escape(gap['requiredState'])}<br/>",
                    f"actual: {html_escape(gap['actualState'])}<br/>",
                    f"why: {html_escape(gap['whyItBlocksCoherence'])}<br/>",
                    f"upgrade: {html_escape(gap['smallestUpgradeNeeded'])}",
                    "</li>",
                ]
            )
        )
    chain_items = []
    for chain in latest_chains:
        chain_items.append(
            "\n".join(
                [
                    "<li>",
                    f"<strong><code>{html_escape(chain['seedDocId'])}</code></strong><br/>",
                    f"roots: {html_escape(', '.join(chain.get('rootDocIds') or []) or 'none')}<br/>",
                    f"walk: {html_escape(' -> '.join(chain.get('walkOrder') or []))}",
                    "</li>",
                ]
            )
        )
    upgrade_list = []
    for item in upgrade_items:
        upgrade_list.append(
            "\n".join(
                [
                    "<li>",
                    f"{item['rank']}. {html_escape(item['target'])}<br/>",
                    f"why now: {html_escape(item['whyNow'])}",
                    "</li>",
                ]
            )
        )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>ME-ANNA Docs Reverse-Dependency Map</title>
  <script type="module">
    import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
    mermaid.initialize({{
      startOnLoad: false,
      securityLevel: "loose",
      theme: "neutral",
      maxTextSize: 250000,
      maxEdges: 2000
    }});
    document.addEventListener("DOMContentLoaded", async () => {{
      const graphRoot = document.getElementById("graph-root");
      const graphScroll = document.getElementById("graph-scroll");
      const zoomLabel = document.getElementById("graph-zoom-label");
      if (!graphRoot || !graphScroll || !zoomLabel) return;
      await mermaid.run({{ querySelector: "#graph-root" }});
      const svg = graphRoot.querySelector("svg");
      if (!svg) return;
      let scale = 1;
      const viewBox = svg.viewBox && svg.viewBox.baseVal ? svg.viewBox.baseVal : null;
      const baseWidth = (viewBox && viewBox.width) || parseFloat(svg.getAttribute("width") || "0") || 1600;
      const baseHeight = (viewBox && viewBox.height) || parseFloat(svg.getAttribute("height") || "0") || 1000;
      svg.style.maxWidth = "none";
      svg.style.display = "block";
      const applyScale = () => {{
        svg.style.width = `${{Math.round(baseWidth * scale)}}px`;
        svg.style.height = `${{Math.round(baseHeight * scale)}}px`;
        zoomLabel.textContent = `${{Math.round(scale * 100)}}%`;
      }};
      document.getElementById("graph-zoom-in")?.addEventListener("click", () => {{
        scale = Math.min(3, scale + 0.2);
        applyScale();
      }});
      document.getElementById("graph-zoom-out")?.addEventListener("click", () => {{
        scale = Math.max(0.4, scale - 0.2);
        applyScale();
      }});
      document.getElementById("graph-zoom-reset")?.addEventListener("click", () => {{
        scale = 1;
        applyScale();
        graphScroll.scrollTo({{ left: 0, top: 0, behavior: "smooth" }});
      }});
      applyScale();
    }});
  </script>
  <style>
    :root {{
      --bg: #f6f4ef;
      --fg: #1f1b16;
      --muted: #6b6258;
      --card: #fffdf8;
      --line: #d7cdbf;
      --accent: #9d5c0d;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font: 15px/1.5 Georgia, "Times New Roman", serif;
      background: var(--bg);
      color: var(--fg);
    }}
    .wrap {{
      width: 100%;
      max-width: none;
      margin: 0;
      padding: 16px 18px 28px;
    }}
    h1, h2 {{ line-height: 1.2; }}
    .detail-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 20px;
      align-items: start;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 18px;
      box-shadow: 0 1px 2px rgba(0,0,0,0.04);
    }}
    .meta {{ color: var(--muted); }}
    code {{
      background: #f0ece3;
      padding: 0 4px;
      border-radius: 4px;
      font-family: Consolas, "Courier New", monospace;
      font-size: 0.95em;
    }}
    ul {{ padding-left: 22px; }}
    .mermaid {{
      background: #fff;
      padding: 12px;
      width: max-content;
      min-width: 100%;
    }}
    .graph-shell {{
      border: 1px solid var(--line);
      border-radius: 12px;
      background: #fff;
      overflow: hidden;
      width: 100%;
    }}
    .graph-toolbar {{
      display: flex;
      gap: 8px;
      align-items: center;
      padding: 10px 12px;
      border-bottom: 1px solid var(--line);
      background: #f7f1e7;
      position: sticky;
      top: 0;
      z-index: 2;
    }}
    .graph-toolbar button {{
      border: 1px solid var(--line);
      background: var(--card);
      color: var(--fg);
      border-radius: 8px;
      padding: 6px 10px;
      cursor: pointer;
      font: inherit;
    }}
    .graph-toolbar span {{
      color: var(--muted);
    }}
    .graph-scroll {{
      overflow: auto;
      height: calc(100vh - 170px);
      min-height: 72vh;
      padding: 10px;
      background: #fff;
    }}
    .graph-note {{
      color: var(--muted);
      font-size: 0.95rem;
      margin: 0 0 10px 0;
    }}
    @media (max-width: 980px) {{
      .detail-grid {{ grid-template-columns: 1fr; }}
      .graph-scroll {{
        height: calc(100vh - 210px);
        min-height: 65vh;
      }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>ME-ANNA Docs Reverse-Dependency Map</h1>
    <p class="meta">Docs scanned: {corpus['docCount']} | Families: {corpus['familyCount']} | Edges: {corpus['edgeCount']} | Gaps: {len(gaps)} | Generated at: {html_escape(graph['generatedAt'])}</p>
    <section class="card">
      <h2>Coherence Graph</h2>
      <p class="graph-note">Use the controls to zoom. Scroll to pan across the full graph. This viewer now gives the graph most of the page.</p>
      <div class="graph-shell">
        <div class="graph-toolbar">
          <button id="graph-zoom-out" type="button">-</button>
          <button id="graph-zoom-in" type="button">+</button>
          <button id="graph-zoom-reset" type="button">Reset</button>
          <span>Zoom: <strong id="graph-zoom-label">100%</strong></span>
        </div>
        <div id="graph-scroll" class="graph-scroll">
          <div id="graph-root" class="mermaid">
{html_escape(graph["mermaid"])}
          </div>
        </div>
      </div>
    </section>
    <div class="detail-grid" style="margin-top:20px;">
      <aside class="card">
        <h2>Top Gaps</h2>
        <ul>
          {''.join(gap_items)}
        </ul>
      </aside>
      <section class="card">
        <h2>Latest Leaves - Backward Chains</h2>
        <ul>
          {''.join(chain_items)}
        </ul>
      </section>
      <section class="card">
        <h2>Recommended Connection Order</h2>
        <ul>
          {''.join(upgrade_list)}
        </ul>
      </section>
      <section class="card">
        <h2>Current Live Contradictions vs Docs</h2>
        <ul>
          <li>Operator initiative truth: {html_escape(graph['liveOverlay']['operatorInitiativeTruthSummary'])}</li>
          <li>Ordinary-turn consult truth: {html_escape(graph['liveOverlay']['ordinaryTurnConsultTruthSummary'])}</li>
          <li>11D stabilization phase: {html_escape(graph['liveOverlay']['activeStabilizationPhase'] or 'unknown')}</li>
          <li>Approval boundary summary: {html_escape(graph['liveOverlay']['approvalBoundarySummary'] or 'unknown')}</li>
        </ul>
      </section>
    </div>
  </div>
</body>
</html>
"""


def build_graph(workspace: pathlib.Path, *, surfaces: dict[str, Any] | None = None) -> dict[str, Any]:
    nodes = build_doc_nodes(workspace)
    explicit_edges = explicit_reference_edges(workspace, nodes)
    lineage = lineage_edges(nodes)
    alias_edges = canonical_alias_edges(workspace, nodes)
    edges = dedupe_edges([*explicit_edges, *lineage, *alias_edges])
    live_surfaces = surfaces if isinstance(surfaces, dict) else collect_live_surfaces(workspace)
    operator_truth_state = live_surfaces.get("operatorTruthState") if isinstance(live_surfaces.get("operatorTruthState"), dict) else {}
    live_alignment = build_live_alignment(nodes, workspace)
    roots = build_roots(nodes, edges)
    chains = reverse_chains(nodes, edges)
    gaps = build_gaps(nodes, operator_truth_state)
    graph = {
        "kind": "me_anna_doc_dependency_graph_v1",
        "generatedAt": now_iso(),
        "workspace": str(workspace),
        "docsRoot": str(DOCS_ROOT_REL),
        "corpus": {
            "docCount": len(nodes),
            "familyCount": len({node["docFamily"] for node in nodes.values()}),
            "explicitEdgeCount": len(explicit_edges),
            "edgeCount": len(edges),
        },
        "liveOverlay": {
            "operatorInitiativeTruth": ((live_surfaces.get("status") or {}) if isinstance(live_surfaces.get("status"), dict) else {}).get("operatorInitiativeTruth") or operator_truth_state.get("operatorInitiativeTruth", {}),
            "operatorInitiativeTruthSummary": coerce_text(((live_surfaces.get("status") or {}) if isinstance(live_surfaces.get("status"), dict) else {}).get("operatorInitiativeTruthSummary")) or coerce_text(((operator_truth_state.get("operatorInitiativeTruth") or {}) if isinstance(operator_truth_state.get("operatorInitiativeTruth"), dict) else {}).get("summary")),
            "ordinaryTurnConsultTruth": ((live_surfaces.get("status") or {}) if isinstance(live_surfaces.get("status"), dict) else {}).get("ordinaryTurnConsultTruth") or operator_truth_state.get("ordinaryTurnConsultTruth", {}),
            "ordinaryTurnConsultTruthSummary": coerce_text(((live_surfaces.get("status") or {}) if isinstance(live_surfaces.get("status"), dict) else {}).get("ordinaryTurnConsultTruthSummary")) or coerce_text(((operator_truth_state.get("ordinaryTurnConsultTruth") or {}) if isinstance(operator_truth_state.get("ordinaryTurnConsultTruth"), dict) else {}).get("summary")),
            "approvalBoundarySummary": coerce_text((((live_surfaces.get("status") or {}) if isinstance(live_surfaces.get("status"), dict) else {}).get("recovery") or {}).get("selfModel", {}).get("candidateActiveRootText")),
            "backvoiceLifecycleSummary": coerce_text((((live_surfaces.get("status") or {}) if isinstance(live_surfaces.get("status"), dict) else {}).get("recovery") or {}).get("dispatches", [{}])[0].get("preview")),
            "activeStabilizationPhase": coerce_text(((live_surfaces.get("elevenDReview") or {}) if isinstance(live_surfaces.get("elevenDReview"), dict) else {}).get("activeStabilizationPhase")),
            "evidenceRefs": [str(OPERATOR_TRUTH_STATE_REL)],
        },
        "nodes": sorted(nodes.values(), key=lambda item: item["docId"]),
        "edges": edges,
        "reverseChains": chains,
        "roots": roots,
        "liveAlignment": live_alignment,
        "gaps": gaps,
        "recommendedUpgradeOrder": recommended_upgrade_order(gaps),
    }
    graph["mermaid"] = build_mermaid(nodes, edges, live_alignment)
    return graph


def write_outputs(workspace: pathlib.Path, graph: dict[str, Any]) -> dict[str, str]:
    write_json(workspace / OUTPUT_JSON_REL, graph)
    write_text(workspace / OUTPUT_DOC_REL, build_output_doc(graph))
    write_text(workspace / OUTPUT_HTML_REL, build_output_html(graph))
    return {
        "docPath": str(OUTPUT_DOC_REL).replace("\\", "/"),
        "htmlPath": str(OUTPUT_HTML_REL).replace("\\", "/"),
        "jsonPath": str(OUTPUT_JSON_REL).replace("\\", "/"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the ME-ANNA docs reverse dependency and coherence graph.")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    graph = build_graph(workspace)
    outputs = write_outputs(workspace, graph) if not args.dry_run else {
        "docPath": str(OUTPUT_DOC_REL).replace("\\", "/"),
        "htmlPath": str(OUTPUT_HTML_REL).replace("\\", "/"),
        "jsonPath": str(OUTPUT_JSON_REL).replace("\\", "/"),
    }
    print(
        json.dumps(
            {
                "status": "PASS",
                "reason": normalize_preview(f"Built docs dependency graph for {graph['corpus']['docCount']} docs with {graph['corpus']['edgeCount']} edges.", 220),
                "docCount": graph["corpus"]["docCount"],
                "edgeCount": graph["corpus"]["edgeCount"],
                "gapCount": len(graph["gaps"]),
                "outputs": outputs,
                "topGaps": graph["gaps"][:8],
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
