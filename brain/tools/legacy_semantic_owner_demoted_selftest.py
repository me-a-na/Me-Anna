#!/usr/bin/env python3
from __future__ import annotations

import me_anna_universal_turn_contract as universal


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    bad_direct = universal.validate_no_legacy_semantic_owner(
        {
            "operatorLanguageTurn": True,
            "semanticOwner": "directTurnClass",
            "semanticFamily": "operator_relationship",
        }
    )
    bad_ordinary = universal.validate_no_legacy_semantic_owner(
        {
            "operatorLanguageTurn": True,
            "semanticOwner": "legacy_fallback",
            "semanticFamily": "ordinary_execute",
        }
    )
    good = universal.validate_no_legacy_semantic_owner(
        {
            "operatorLanguageTurn": True,
            "semanticOwner": "main_ctl",
            "semanticFamily": "ordinary_execute",
        }
    )
    require(not bad_direct.get("valid"), "directTurnClass cannot own operator-language meaning", failures)
    require(not bad_ordinary.get("valid"), "legacy_fallback cannot own ordinary_execute meaning", failures)
    require(good.get("valid"), "Main/CTL may own an ordinary operator-language turn", failures)
    if failures:
        raise SystemExit("FAIL legacy_semantic_owner_demoted_selftest\n- " + "\n- ".join(failures))
    print("PASS legacy_semantic_owner_demoted_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
