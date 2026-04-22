#!/usr/bin/env python3
"""Focused proof for canonical self inventory ownership."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import me_anna_ctl_core
import me_anna_canonical_self_inventory
import me_anna_self_shape

WORKSPACE = Path(__file__).resolve().parents[2]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    inventory = me_anna_canonical_self_inventory.compile_canonical_self_inventory({})
    require(bool(inventory.get("available")), "canonical self inventory must be available")
    require(bool(inventory.get("inventoryId")), "canonical self inventory must have an inventoryId")
    require(int(inventory.get("version") or 0) >= 1, "canonical self inventory must expose version")
    require(bool(inventory.get("compiledAt")), "canonical self inventory must expose compiledAt")
    require(isinstance(inventory.get("sourceDigests"), dict), "canonical self inventory must expose sourceDigests")
    require(bool((inventory.get("canonicalName") or {}).get("outerName")), "canonical self inventory must expose canonicalName")
    require(inventory.get("outwardName") == "ME-ANNA", "outwardName must stay ME-ANNA")
    require(inventory.get("canonicalSelfHandle") == "a-na", "canonical self handle must stay a-na")
    allowed_call_names = inventory.get("allowedCallNames") if isinstance(inventory.get("allowedCallNames"), list) else []
    lowered_allowed = {str(item).casefold() for item in allowed_call_names}
    require("me-anna" in lowered_allowed, "allowed call names must include ME-ANNA")
    require("a-na" in lowered_allowed, "allowed call names must include a-na")
    require("anna" not in lowered_allowed, "unsupported Anna alias must not appear in allowed call names")
    require(bool(inventory.get("firstWhat")), "firstWhat must be present")

    readback = me_anna_ctl_core.build_identity_doctrine_readback(
        {},
        prompt_text="what is your name? and how do i call you usually?",
    )
    reply_text = str(readback.get("replyText") or "")
    lowered_reply = reply_text.casefold()
    require("me-anna" in lowered_reply, "name readback must mention ME-ANNA")
    require("a-na" in lowered_reply, "name readback must mention a-na")
    require("anna" not in lowered_reply.replace("me-anna", ""), "name readback must not invent bare Anna")
    require(str(readback.get("sourceClass") or "") == "canonical_self_inventory", "name readback must be inventory-owned")

    facts = me_anna_ctl_core.bound_canonical_self_inventory_facts({})
    require(bool(facts), "canonical self inventory facts must materialize")
    fact = facts[0]
    require(str(fact.get("factType") or "") == "canonical_self_inventory_fact", "factType must be canonical_self_inventory_fact")
    require(str(fact.get("sourceSurface") or "") == "canonical_self_inventory", "sourceSurface must be canonical_self_inventory")

    self_shape_state = me_anna_self_shape.build_self_shape_state({})
    require(bool(self_shape_state.get("available")), "self shape state must be available")
    require(bool(self_shape_state.get("selfShapeId")), "self shape state must have selfShapeId")
    require(str(self_shape_state.get("inventoryId") or "") == str(inventory.get("inventoryId") or ""), "self shape state must reference inventoryId")
    require(str(self_shape_state.get("canonicalSelfHandle") or "") == "a-na", "self shape state must keep a-na")
    require("anna" not in {str(item).casefold() for item in (self_shape_state.get("allowedCallNames") if isinstance(self_shape_state.get("allowedCallNames"), list) else [])}, "self shape state must not allow bare Anna")

    inventory_from_shape = me_anna_canonical_self_inventory.compile_canonical_self_inventory(
        {"selfShapeState": self_shape_state}
    )
    require(str(inventory_from_shape.get("inventoryId") or "") == str(self_shape_state.get("inventoryId") or ""), "inventory compiled from self shape state must preserve inventoryId")

    runtime = {
        "selfShapeState": self_shape_state,
        "canonicalSelfInventory": inventory,
        "canonicalSelfInventoryId": inventory.get("inventoryId"),
        "canonicalSelfInventorySummary": inventory.get("summary"),
        "selfAnswerSurfaceClass": "canonical_self_inventory",
        "selfAnswerSurfaceId": inventory.get("inventoryId"),
        "selfAnswerSurfaceSummary": inventory.get("summary"),
        "ordinaryTurnAnswerBinding": {
            "answerBindingMode": "canonical_self_inventory",
            "boundCurrentFacts": facts,
        },
    }
    direct_reply, direct_surface = me_anna_ctl_core.build_controller_direct_self_reply(
        runtime,
        "what is your name? and how do i call you usually?",
    )
    lowered_direct_reply = direct_reply.casefold()
    require("me-anna" in lowered_direct_reply, "direct reply must mention ME-ANNA")
    require("a-na" in lowered_direct_reply, "direct reply must mention a-na")
    require("anna" not in lowered_direct_reply.replace("me-anna", ""), "direct reply must not invent bare Anna")
    require(str(direct_surface.get("surfaceClass") or "") == "canonical_self_inventory", "direct reply must stay on canonical_self_inventory")

    organ_runtime = {
        **runtime,
        "selfTopicAnchor": {
            "topicId": "organ_role_map_overview",
            "topicClass": "organ_role",
            "facet": "organ_role_map",
            "surfaceClass": "canonical_self_inventory",
        },
    }
    organ_reply, organ_surface = me_anna_ctl_core.build_controller_direct_self_reply(
        organ_runtime,
        "give me a list with all the organs you currently have",
    )
    lowered_organ_reply = organ_reply.casefold()
    require("canonical self inventory" in lowered_organ_reply, "organ reply must state canonical inventory ownership")
    require("main lane" in lowered_organ_reply, "organ reply must mention Main Lane")
    require("architect mind" in lowered_organ_reply, "organ reply must mention Architect Mind")
    require(str(organ_surface.get("surfaceClass") or "") == "canonical_self_inventory", "organ reply must stay on canonical_self_inventory")

    packet = me_anna_ctl_core.build_turn_self_packet(
        WORKSPACE,
        runtime,
        turn_id="self-shape-selftest-turn",
        session_key="agent:main:anon:self-shape-selftest",
        prompt_text="what is your name? and how do i call you usually?",
        route_result={},
        authority_class="safe_read",
        ordinary_turn_consult_class="self_identity",
        ordinary_turn_consult_target="controller_truth",
    )
    require(str(packet.get("selfShapeId") or "") == str(self_shape_state.get("selfShapeId") or ""), "turn self packet must carry selfShapeId")
    require(str(packet.get("canonicalSelfInventoryId") or "") == str(inventory.get("inventoryId") or ""), "turn self packet must carry canonicalSelfInventoryId")
    packet_allowed = packet.get("allowedCallNames") if isinstance(packet.get("allowedCallNames"), list) else []
    require("anna" not in {str(item).casefold() for item in packet_allowed}, "turn self packet must not allow bare Anna")

    persisted_path = me_anna_canonical_self_inventory.persist_canonical_self_inventory(
        WORKSPACE,
        inventory,
    )
    require(persisted_path.exists(), "canonical self inventory must persist to disk")

    print(
        json.dumps(
            {
                "status": "PASS",
                "selfShapeId": self_shape_state.get("selfShapeId"),
                "inventoryId": inventory.get("inventoryId"),
                "outwardName": inventory.get("outwardName"),
                "canonicalSelfHandle": inventory.get("canonicalSelfHandle"),
                "allowedCallNames": allowed_call_names,
                "replyText": reply_text,
                "directReply": direct_reply,
                "organReply": organ_reply,
                "turnSelfPacketHash": packet.get("packetHash"),
                "factType": fact.get("factType"),
                "sourceSurface": fact.get("sourceSurface"),
                "persistedPath": str(persisted_path),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(json.dumps({"status": "FAIL", "reason": str(exc)}, ensure_ascii=True))
        raise SystemExit(1)
