from __future__ import annotations

import json
from pathlib import Path


WORKSPACE = Path(__file__).resolve().parents[2]
ROOT = WORKSPACE.parent
PLANS = WORKSPACE / "PLANS.md"
LEDGER = WORKSPACE / "docs" / "ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md"
AGENTS = WORKSPACE / "AGENTS.md"
OPENCLAW_STATE_CONFIG = ROOT / "state" / "openclaw.json"
OPENCLAW_FASTLANE_CONFIG = Path.home() / ".openclaw-fastlane" / "openclaw.json"
OPENCLAW_WRAPPER = ROOT / "openclaw.cmd"
EXTERNAL_REFERENCE_BACKEND_CONFIG = WORKSPACE / "brain" / "config" / "me_anna_external_reference_backend.json"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def _assert_contains(text: str, needle: str, where: str) -> None:
    if needle not in text:
        raise AssertionError(f"{where} missing required text: {needle!r}")


def main() -> int:
    plans = _read(PLANS)
    ledger = _read(LEDGER)
    agents = _read(AGENTS)

    for doc_name, text in [("PLANS.md", plans), ("phase ledger", ledger)]:
        _assert_contains(text, "P15-006", doc_name)
        _assert_contains(text, "P18-002", doc_name)
        _assert_contains(text, "P21-001", doc_name)
        _assert_contains(text, "Temporal Prior Compiler", doc_name)
        _assert_contains(text, "me-anna", doc_name)
        _assert_contains(text, "SearXNG", doc_name)
        _assert_contains(text, "DuckDuckGo", doc_name)
        _assert_contains(text, "browser_surface", doc_name)
        _assert_contains(text, "external_action_surface", doc_name)

    _assert_contains(agents, "Browser/account work belongs under `P18-002`, not `P21`", "AGENTS.md")
    _assert_contains(agents, "Search, fetch, browser interaction, and account mutation are separate surfaces", "AGENTS.md")

    cfg_path = OPENCLAW_FASTLANE_CONFIG if OPENCLAW_FASTLANE_CONFIG.exists() else OPENCLAW_STATE_CONFIG
    cfg = json.loads(_read(cfg_path))
    wrapper_text = _read(OPENCLAW_WRAPPER) if OPENCLAW_WRAPPER.exists() else ""
    if "OPENCLAW_STATE_DIR=C:\\OpenClaw Brain FastLane\\state" in wrapper_text:
        raise AssertionError("OpenClaw wrapper still forces the unpaired local state directory")
    browser = cfg.get("browser") or {}
    profiles = browser.get("profiles") or {}
    me_anna = profiles.get("me-anna") or {}
    if browser.get("enabled") is not True:
        raise AssertionError("OpenClaw browser.enabled is not true in state config")
    if browser.get("defaultProfile") != "me-anna":
        raise AssertionError("OpenClaw browser.defaultProfile is not me-anna")
    if me_anna.get("driver") != "openclaw":
        raise AssertionError("me-anna browser profile is not OpenClaw-managed")
    if me_anna.get("cdpPort") != 18802:
        raise AssertionError("me-anna browser profile cdpPort drifted from 18802")
    backend_cfg = json.loads(_read(EXTERNAL_REFERENCE_BACKEND_CONFIG))
    searxng = (((backend_cfg.get("external_reference_surface") or {}).get("searxng")) or {})
    if searxng.get("baseUrl") != "http://127.0.0.1:8888":
        raise AssertionError("ME-ANNA controller SearXNG baseUrl is not the local endpoint")
    if (((cfg.get("plugins") or {}).get("entries") or {}).get("searxng")):
        raise AssertionError("OpenClaw config should not contain unsupported plugins.entries.searxng on 2026.3.23-2")

    print("PASS openclaw_browser_sandbox_plan_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
