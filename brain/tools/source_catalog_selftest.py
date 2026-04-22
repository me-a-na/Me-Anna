#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

import me_anna_source_catalog


WORKSPACE = Path(__file__).resolve().parents[2]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    catalog = me_anna_source_catalog.resolve_source_catalog(WORKSPACE, include_payload=False)
    require(catalog.get("catalogVersion") == 1, "catalogVersion must be 1")
    sources = catalog.get("sources") if isinstance(catalog.get("sources"), dict) else {}
    for name in ("organism_identity_state", "organism_contract", "self_shape_state", "doctrine_registry", "claim_ledger"):
        item = sources.get(name) if isinstance(sources.get(name), dict) else {}
        require(bool(item.get("present")), f"required source must be present: {name}")
        require(bool(item.get("digest")), f"required source must have digest: {name}")
        require(bool(item.get("path")), f"required source must have path: {name}")
    require(not catalog.get("missingRequired"), "missingRequired must be empty in the live workspace")
    require(bool(catalog.get("truthRefs")), "truthRefs must not be empty")
    print(
        json.dumps(
            {
                "status": "PASS",
                "summary": me_anna_source_catalog.source_catalog_summary(catalog),
                "truthRefs": catalog.get("truthRefs"),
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

