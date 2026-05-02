"""Read-only external-reference receipts for ME-ANNA.

This module is a controller evidence surface. It records and opens source
receipts; it does not decide semantic meaning, speak, or perform external
write/action side effects.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import hashlib
import html
import json
import os
import re
import shutil
import ssl
import subprocess
import urllib.parse
import urllib.request


EXTERNAL_REFERENCE_STATE_REL = Path("brain") / "_state" / "lifecycle" / "external-reference-state.json"
EXTERNAL_REFERENCE_RECEIPTS_REL = Path("brain") / "_state" / "lifecycle" / "external-reference-receipts.jsonl"
MAX_RECEIPTS = 24
MAX_OPEN_RECEIPTS = 8
MAX_FETCH_BYTES = 512_000
MAX_EXTRACT_CHARS = 12_000
MAX_SEARCH_RESULTS = 6
OPENCLAW_NATIVE_WEB_TIMEOUT_SECONDS = 240
URL_RE = re.compile(r"https?://[^\s<>'\"\\)\]]+", re.IGNORECASE)
OPENCLAW_SEARCH_PROVIDER_ENV_VARS = {
    "brave": ("BRAVE_API_KEY",),
    "exa": ("EXA_API_KEY",),
    "perplexity": ("PERPLEXITY_API_KEY", "OPENROUTER_API_KEY"),
    "tavily": ("TAVILY_API_KEY",),
    "firecrawl": ("FIRECRAWL_API_KEY",),
    "gemini": ("GEMINI_API_KEY",),
    "grok": ("XAI_API_KEY",),
    "kimi": ("KIMI_API_KEY", "MOONSHOT_API_KEY"),
    "minimax": ("MINIMAX_CODE_PLAN_KEY", "MINIMAX_CODING_API_KEY"),
    "searxng": ("SEARXNG_BASE_URL",),
}
DEFAULT_SEARXNG_BASE_URL = "http://127.0.0.1:8888"
CONTROLLER_BACKEND_CONFIG = Path(__file__).resolve().parents[1] / "config" / "me_anna_external_reference_backend.json"


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = coerce_text(value)
    if len(text) <= max_chars:
        return text
    return text[: max(0, max_chars - 3)].rstrip() + "..."


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json(path: Path, payload: Any) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True), encoding="utf-8")


def read_jsonl_tail(path: Path, max_items: int = MAX_RECEIPTS) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    try:
        for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines()[-max_items:]:
            try:
                parsed = json.loads(line)
            except Exception:
                parsed = {}
            if isinstance(parsed, dict):
                rows.append(parsed)
    except Exception:
        return []
    return rows


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    ensure_parent(path)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True, sort_keys=True) + "\n")


def dedupe_strings(values: Any, max_items: int = 16) -> list[str]:
    out: list[str] = []
    for value in values if isinstance(values, list) else []:
        text = coerce_text(value)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def normalize_claims(value: Any, receipt_id: str) -> list[dict[str, Any]]:
    claims: list[dict[str, Any]] = []
    for idx, item in enumerate(value if isinstance(value, list) else [], 1):
        if isinstance(item, dict):
            text = normalize_preview(item.get("claimText") or item.get("text") or item.get("claim"), 500)
            if not text:
                continue
            claim_id = coerce_text(item.get("claimId")) or f"claim_{idx}"
            claims.append(
                {
                    "claimId": claim_id,
                    "claimText": text,
                    "supportRef": coerce_text(item.get("supportRef")) or f"external_reference:{receipt_id}:{claim_id}",
                    "sourceUrl": coerce_text(item.get("sourceUrl") or item.get("url")),
                    "reliabilityClass": coerce_text(item.get("reliabilityClass")) or "source_claim",
                }
            )
        else:
            text = normalize_preview(item, 500)
            if text:
                claim_id = f"claim_{idx}"
                claims.append(
                    {
                        "claimId": claim_id,
                        "claimText": text,
                        "supportRef": f"external_reference:{receipt_id}:{claim_id}",
                        "sourceUrl": "",
                        "reliabilityClass": "source_claim",
                    }
                )
    return claims[:12]


def clean_url(value: Any) -> str:
    text = coerce_text(value)
    if not text:
        return ""
    return text.rstrip(".,;:!?)]}'\"")


def normalize_base_url(value: Any) -> str:
    text = coerce_text(value).rstrip("/")
    if not text.startswith(("http://", "https://")):
        return ""
    return text


def candidate_openclaw_config_paths() -> list[Path]:
    candidates: list[Path] = []
    for raw in (
        os.environ.get("OPENCLAW_CONFIG_PATH"),
        str(Path(coerce_text(os.environ.get("OPENCLAW_STATE_DIR"))) / "openclaw.json") if coerce_text(os.environ.get("OPENCLAW_STATE_DIR")) else "",
        str(Path.home() / ".openclaw-fastlane" / "openclaw.json"),
        str(Path(__file__).resolve().parents[3] / "state" / "openclaw.json"),
        str(Path.home() / ".openclaw" / "openclaw.json"),
    ):
        text = coerce_text(raw)
        if not text:
            continue
        path = Path(text)
        if path not in candidates:
            candidates.append(path)
    return candidates


def configured_searxng_base_url_from_controller_config() -> str:
    cfg = read_json(CONTROLLER_BACKEND_CONFIG, {})
    if not isinstance(cfg, dict):
        return ""
    external_reference = cfg.get("external_reference_surface") if isinstance(cfg.get("external_reference_surface"), dict) else {}
    searxng = external_reference.get("searxng") if isinstance(external_reference.get("searxng"), dict) else {}
    return normalize_base_url(searxng.get("baseUrl") or cfg.get("searxngBaseUrl"))


def configured_searxng_base_url_from_config() -> str:
    if coerce_text(os.environ.get("ME_ANNA_EXTERNAL_REFERENCE_IGNORE_OPENCLAW_CONFIG_SEARXNG")).lower() in {"1", "true", "yes"}:
        return ""
    for path in candidate_openclaw_config_paths():
        if not path.exists():
            continue
        cfg = read_json(path, {})
        if not isinstance(cfg, dict):
            continue
        plugins = cfg.get("plugins") if isinstance(cfg.get("plugins"), dict) else {}
        entries = plugins.get("entries") if isinstance(plugins.get("entries"), dict) else {}
        searxng = entries.get("searxng") if isinstance(entries.get("searxng"), dict) else {}
        plugin_config = searxng.get("config") if isinstance(searxng.get("config"), dict) else {}
        web_search = plugin_config.get("webSearch") if isinstance(plugin_config.get("webSearch"), dict) else {}
        tools = cfg.get("tools") if isinstance(cfg.get("tools"), dict) else {}
        web = tools.get("web") if isinstance(tools.get("web"), dict) else {}
        search = web.get("search") if isinstance(web.get("search"), dict) else {}
        search_searxng = search.get("searxng") if isinstance(search.get("searxng"), dict) else {}
        for candidate in (
            web_search.get("baseUrl"),
            search.get("baseUrl"),
            search_searxng.get("baseUrl"),
        ):
            base_url = normalize_base_url(candidate)
            if base_url:
                return base_url
    return ""


def configured_searxng_base_url(request: dict[str, Any] | None = None) -> str:
    req = request if isinstance(request, dict) else {}
    for candidate in (
        req.get("searxngBaseUrl"),
        os.environ.get("ME_ANNA_EXTERNAL_REFERENCE_SEARXNG_BASE_URL"),
        os.environ.get("SEARXNG_BASE_URL"),
        configured_searxng_base_url_from_controller_config(),
        configured_searxng_base_url_from_config(),
    ):
        base_url = normalize_base_url(candidate)
        if base_url:
            return base_url
    return ""


def usable_search_result_url(value: Any) -> str:
    url = clean_url(value)
    if not url.startswith(("http://", "https://")):
        return ""
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc.lower()
    path = parsed.path.lower()
    if "duckduckgo.com" in host:
        return ""
    if host == "www.w3.org" and path == "/2000/svg":
        return ""
    if host == "www.w3.org" and ("/tr/xhtml" in path or "/tr/html4/" in path or path.endswith(".dtd")):
        return ""
    if path.endswith((".ico", ".svg", ".png", ".jpg", ".jpeg", ".gif", ".css", ".js")):
        return ""
    return url


def source_reliability_rank(url: str) -> int:
    """Rank source URLs for fetch priority; this is evidence-quality ranking, not semantic routing."""
    parsed = urllib.parse.urlparse(clean_url(url))
    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    primary_markers = (
        ".edu",
        ".ac.",
        "oracc.museum.upenn.edu",
        "etcsl.orinst.ox.ac.uk",
        "enheduana.org",
        "britishmuseum.org",
        "penn.museum",
        "uchicago.edu",
        "ox.ac.uk",
        "cdli.mpiwg-berlin.mpg.de",
    )
    weak_markers = (
        "facebook.com",
        "reddit.com",
        "x.com",
        "twitter.com",
        "tiktok.com",
        "pinterest.",
        "quora.com",
    )
    reference_markers = (
        "wikipedia.org",
        "britannica.com",
        "worldhistory.org",
    )
    if any(marker in host for marker in weak_markers):
        return 90
    if any(marker in host for marker in primary_markers):
        return 0
    if any(marker in host for marker in reference_markers):
        return 20
    return 40


def ranked_fetch_urls_from_results(results: list[dict[str, Any]], *, max_items: int = 3) -> list[str]:
    candidates: list[tuple[int, int, str]] = []
    seen: set[str] = set()
    for idx, result in enumerate(results if isinstance(results, list) else []):
        url = coerce_text((result if isinstance(result, dict) else {}).get("url"))
        if not url or url in seen:
            continue
        seen.add(url)
        candidates.append((source_reliability_rank(url), idx, url))
    candidates.sort(key=lambda item: (item[0], item[1]))
    return [url for _rank, _idx, url in candidates[:max_items]]


def first_http_url(value: Any) -> str:
    if isinstance(value, dict):
        for item in value.values():
            found = first_http_url(item)
            if found:
                return found
        return ""
    if isinstance(value, list):
        for item in value:
            found = first_http_url(item)
            if found:
                return found
        return ""
    match = URL_RE.search(coerce_text(value))
    return clean_url(match.group(0)) if match else ""


def receipt_id_for(payload: dict[str, Any]) -> str:
    explicit = coerce_text(payload.get("receiptId") or payload.get("receipt_id"))
    if explicit:
        return explicit
    seed = "|".join(
        [
            coerce_text(payload.get("tool")),
            coerce_text(payload.get("query")),
            coerce_text(payload.get("url")),
            coerce_text(payload.get("snippet") or payload.get("title")),
            coerce_text(payload.get("fetchedAt") or payload.get("searchedAt") or payload.get("observedAt")),
        ]
    )
    return "extref-" + hashlib.sha1(seed.encode("utf-8", errors="replace")).hexdigest()[:12]


def normalize_receipt(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    receipt_id = receipt_id_for(payload)
    tool = coerce_text(payload.get("tool") or payload.get("toolName") or payload.get("kind")) or "external_reference"
    observed_at = (
        coerce_text(payload.get("observedAt"))
        or coerce_text(payload.get("fetchedAt"))
        or coerce_text(payload.get("searchedAt"))
        or now_iso()
    )
    url = coerce_text(payload.get("url") or payload.get("sourceUrl"))
    query = coerce_text(payload.get("query") or payload.get("searchQuery"))
    extracted_claims = normalize_claims(payload.get("extractedClaims") or payload.get("claims"), receipt_id)
    source_refs = dedupe_strings(
        [
            *([url] if url else []),
            *[coerce_text(claim.get("supportRef")) for claim in extracted_claims],
            *dedupe_strings(payload.get("sourceRefs") or payload.get("source_refs"), max_items=12),
        ],
        max_items=16,
    )
    return {
        "receiptId": receipt_id,
        "tool": tool,
        "provider": coerce_text(payload.get("provider")) or "openclaw_read_only_tool",
        "query": query,
        "url": url,
        "title": normalize_preview(payload.get("title"), 180),
        "snippet": normalize_preview(payload.get("snippet") or payload.get("summary"), 800),
        "sourceType": coerce_text(payload.get("sourceType")) or ("url_fetch" if url else "search_result"),
        "reliabilityClass": coerce_text(payload.get("reliabilityClass")) or "unclassified_source",
        "observedAt": observed_at,
        "toolCallId": coerce_text(payload.get("toolCallId")),
        "turnId": coerce_text(payload.get("turnId")),
        "sessionKey": coerce_text(payload.get("sessionKey")),
        "status": coerce_text(payload.get("status")) or "PASS",
        "extractedClaims": extracted_claims,
        "sourceRefs": source_refs,
        "contentSha256": coerce_text(payload.get("contentSha256")),
        "fetchedContentPreview": normalize_preview(payload.get("fetchedContentPreview"), 1200),
        "fetchTransport": coerce_text(payload.get("fetchTransport")),
    }


def load_state(workspace: Path) -> dict[str, Any]:
    state = read_json(workspace / EXTERNAL_REFERENCE_STATE_REL, {})
    receipts = [normalize_receipt(item) for item in read_jsonl_tail(workspace / EXTERNAL_REFERENCE_RECEIPTS_REL, MAX_RECEIPTS)]
    latest = receipts[-1] if receipts else {}
    return {
        "kind": "me_anna_external_reference_state_v1",
        "available": bool(receipts),
        "receipts": receipts,
        "latestReceipt": latest,
        "summary": (
            f"{len(receipts)} external reference receipt(s) recorded; latest={coerce_text(latest.get('receiptId'))}."
            if receipts
            else "No external reference receipts are currently recorded."
        ),
        "statePath": str(EXTERNAL_REFERENCE_STATE_REL),
        "receiptsPath": str(EXTERNAL_REFERENCE_RECEIPTS_REL),
        "lastUpdatedAt": coerce_text((state if isinstance(state, dict) else {}).get("lastUpdatedAt")),
    }


def write_state(workspace: Path) -> dict[str, Any]:
    state = load_state(workspace)
    state["lastUpdatedAt"] = now_iso()
    write_json(workspace / EXTERNAL_REFERENCE_STATE_REL, state)
    return state


def record_receipt(workspace: Path, payload: dict[str, Any]) -> dict[str, Any]:
    receipt = normalize_receipt(payload)
    append_jsonl(workspace / EXTERNAL_REFERENCE_RECEIPTS_REL, receipt)
    state = write_state(workspace)
    return {
        "status": "PASS",
        "reason": "external reference receipt recorded",
        "receipt": receipt,
        "externalReferenceState": state,
        "evidencePaths": [str(EXTERNAL_REFERENCE_RECEIPTS_REL), str(EXTERNAL_REFERENCE_STATE_REL)],
    }


def resolve_openclaw_invocation() -> list[str]:
    explicit = coerce_text(os.environ.get("ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_CMD"))
    if explicit:
        return [explicit]
    for candidate in (shutil.which("openclaw.cmd"), shutil.which("openclaw")):
        if candidate:
            return [candidate]
    appdata = coerce_text(os.environ.get("APPDATA"))
    if appdata:
        cmd = Path(appdata) / "npm" / "openclaw.cmd"
        if cmd.exists():
            return [str(cmd)]
    return ["openclaw.cmd"]


def installed_openclaw_package_root() -> Path:
    explicit = coerce_text(os.environ.get("ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_PACKAGE_ROOT"))
    if explicit:
        return Path(explicit)
    appdata = coerce_text(os.environ.get("APPDATA"))
    if appdata:
        return Path(appdata) / "npm" / "node_modules" / "openclaw"
    return Path()


def installed_openclaw_web_capability_status() -> dict[str, Any]:
    """Report the real OpenClaw web-tool capability without selecting truth.

    This is evidence for the external-reference transport layer. It does not
    decide the answer; it explains whether the native/tool backend is actually
    available or likely to fall into a weak keyless provider.
    """
    root = installed_openclaw_package_root()
    package_json = root / "package.json" if root else Path()
    version = ""
    if package_json.exists():
        try:
            package = json.loads(package_json.read_text(encoding="utf-8-sig"))
            if isinstance(package, dict):
                version = coerce_text(package.get("version"))
        except Exception:
            version = ""
    dist = root / "dist" if root else Path()
    supports_openai_codex_native = False
    if dist.exists():
        try:
            supports_openai_codex_native = any(
                "codex-native-web-search" in path.name
                for path in dist.glob("*.js")
            )
        except Exception:
            supports_openai_codex_native = False
    bundled_searxng_supported = False
    embedded = dist / "pi-embedded-CbCYZxIb.js"
    if embedded.exists():
        try:
            text = embedded.read_text(encoding="utf-8", errors="replace")
            bundled_searxng_supported = "searxng" in text[text.find("BUNDLED_WEB_SEARCH_PROVIDER_PLUGIN_IDS") : text.find("BUNDLED_WEB_SEARCH_PROVIDER_PLUGIN_IDS") + 600]
        except Exception:
            bundled_searxng_supported = False
    configured_providers: list[str] = []
    for provider, env_names in OPENCLAW_SEARCH_PROVIDER_ENV_VARS.items():
        if any(coerce_text(os.environ.get(env_name)) for env_name in env_names):
            configured_providers.append(provider)
    searxng_base_url = configured_searxng_base_url()
    configured_from_config = ["searxng"] if searxng_base_url and "searxng" not in configured_providers else []
    provider_backed = bool(supports_openai_codex_native or configured_providers or configured_from_config)
    return {
        "openclawPackageRoot": str(root) if root else "",
        "installedOpenClawVersion": version,
        "supportsOpenAICodexNativeWebSearch": supports_openai_codex_native,
        "supportsOpenClawBundledSearxngProvider": bundled_searxng_supported,
        "configuredSearchProvidersFromEnv": configured_providers,
        "configuredSearchProvidersFromConfig": configured_from_config,
        "configuredSearxngBaseUrl": searxng_base_url,
        "controllerSearxngAvailable": bool(searxng_base_url),
        "nativeOrProviderBackedWebAvailable": provider_backed,
        "managedSearchProviderRisk": (
            "no_configured_provider_keyless_duckduckgo_fallback"
            if not configured_providers and not configured_from_config
            else "configured_provider_available"
        ),
        "authority": "transport_diagnostic_only",
    }


def native_or_provider_backed_web_available(capability_status: dict[str, Any]) -> bool:
    if not isinstance(capability_status, dict):
        return False
    if bool(capability_status.get("supportsOpenAICodexNativeWebSearch")):
        return True
    configured = capability_status.get("configuredSearchProvidersFromEnv")
    configured_config = capability_status.get("configuredSearchProvidersFromConfig")
    return bool(
        (isinstance(configured, list) and any(coerce_text(item) for item in configured))
        or (isinstance(configured_config, list) and any(coerce_text(item) for item in configured_config))
    )


def openclaw_profile_for_external_reference(request: dict[str, Any]) -> str:
    return (
        coerce_text(request.get("openclawProfile"))
        or coerce_text(os.environ.get("ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_PROFILE"))
        or "fastlane"
    )


def openclaw_helper_cwd(workspace: Path) -> Path:
    explicit = coerce_text(os.environ.get("ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_CWD"))
    if explicit:
        cwd = Path(explicit)
    else:
        base = coerce_text(os.environ.get("TEMP") or os.environ.get("TMP")) or r"C:\tmp"
        cwd = Path(base) / "me-anna-openclaw-native-web"
    cwd.mkdir(parents=True, exist_ok=True)
    try:
        workspace_resolved = workspace.resolve()
        cwd_resolved = cwd.resolve()
        # Running from the ME-ANNA workspace loads brain-autorecall and can turn
        # the source-retrieval helper prompt into a foreground ME-ANNA turn.
        if cwd_resolved == workspace_resolved or workspace_resolved in cwd_resolved.parents:
            isolated = Path(coerce_text(os.environ.get("TEMP") or os.environ.get("TMP")) or r"C:\tmp") / "me-anna-openclaw-native-web"
            isolated.mkdir(parents=True, exist_ok=True)
            return isolated.resolve()
        return cwd_resolved
    except Exception:
        return cwd


def extract_json_value(text: str) -> Any:
    source = coerce_text(text)
    if not source:
        return {}
    decoder = json.JSONDecoder()
    for idx, char in enumerate(source):
        if char not in "[{":
            continue
        try:
            value, _end = decoder.raw_decode(source[idx:])
        except Exception:
            continue
        return value
    return {}


def payload_text_from_openclaw_json(stdout: str) -> tuple[str, dict[str, Any]]:
    parsed = extract_json_value(stdout)
    data = parsed if isinstance(parsed, dict) else {}
    texts: list[str] = []
    result = data.get("result") if isinstance(data.get("result"), dict) else {}
    payloads = result.get("payloads") if isinstance(result.get("payloads"), list) else []
    for payload in payloads:
        if isinstance(payload, dict):
            text = coerce_text(payload.get("text"))
            if text:
                texts.append(text)
    if not texts:
        texts.append(coerce_text(data.get("summary") or stdout))
    return "\n".join(texts).strip(), data


def openclaw_profile_root(profile: str) -> Path:
    explicit = coerce_text(os.environ.get("ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_ROOT"))
    if explicit:
        return Path(explicit).resolve()
    normalized = coerce_text(profile) or "fastlane"
    home = Path.home()
    if normalized in {"default", "main"}:
        return home / ".openclaw"
    return home / f".openclaw-{normalized}"


def latest_assistant_text_from_openclaw_session(profile: str, session_id: str) -> tuple[str, str]:
    normalized_session = coerce_text(session_id)
    if not normalized_session:
        return "", ""
    session_path = openclaw_profile_root(profile) / "agents" / "main" / "sessions" / f"{normalized_session}.jsonl"
    if not session_path.exists():
        return "", str(session_path)
    latest = ""
    try:
        for line in session_path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            try:
                row = json.loads(line)
            except Exception:
                continue
            if not isinstance(row, dict) or row.get("type") != "message":
                continue
            message = row.get("message") if isinstance(row.get("message"), dict) else {}
            if coerce_text(message.get("role")) != "assistant":
                continue
            parts: list[str] = []
            content = message.get("content")
            if isinstance(content, list):
                for item in content:
                    if isinstance(item, dict) and coerce_text(item.get("type")) == "text":
                        text = coerce_text(item.get("text"))
                        if text:
                            parts.append(text)
            elif isinstance(content, str):
                parts.append(content)
            text = "\n".join(parts).strip()
            if text:
                latest = text
    except Exception:
        return "", str(session_path)
    return latest, str(session_path)


def safe_claim_id(value: str, idx: int) -> str:
    base = re.sub(r"[^A-Za-z0-9_]+", "_", coerce_text(value).lower()).strip("_")
    return (base[:40] or f"claim_{idx}")[:60]


def source_items_from_native_payload(value: Any) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []

    def visit(node: Any, label: str = "") -> None:
        if isinstance(node, dict):
            receipts = node.get("receipts")
            if isinstance(receipts, list):
                for idx, receipt in enumerate(receipts, 1):
                    visit(receipt, f"receipt_{idx}")
                return
            url = first_http_url(node.get("url") or node.get("sourceUrl") or node)
            evidence = coerce_text(
                node.get("evidence")
                or node.get("snippet")
                or node.get("summary")
                or node.get("claimText")
                or node.get("text")
            )
            title = coerce_text(node.get("title")) or label
            if url and (evidence or title):
                item = dict(node)
                item["url"] = url
                item.setdefault("title", title)
                item.setdefault("snippet", evidence)
                items.append(item)
                return
            for key, child in node.items():
                if key in {"limitations", "errors", "notes"}:
                    continue
                visit(child, key)
            return
        if isinstance(node, list):
            for idx, child in enumerate(node, 1):
                visit(child, f"item_{idx}")

    visit(value)
    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in items:
        url = clean_url(item.get("url"))
        if not url or url in seen:
            continue
        seen.add(url)
        deduped.append(item)
    return deduped[:8]


def native_receipt_payloads_from_agent_text(
    text: str,
    *,
    query: str,
    turn_id: str,
    session_key: str,
    tool_call_id: str,
    run_id: str = "",
) -> list[dict[str, Any]]:
    parsed = extract_json_value(text)
    source_items = source_items_from_native_payload(parsed)
    payloads: list[dict[str, Any]] = []
    for idx, item in enumerate(source_items, 1):
        url = clean_url(item.get("url"))
        evidence = normalize_preview(
            item.get("snippet")
            or item.get("evidence")
            or item.get("summary")
            or item.get("claimText")
            or item.get("text"),
            1200,
        )
        title = normalize_preview(item.get("title") or url, 180)
        raw_claims = item.get("extractedClaims") or item.get("claims")
        if not isinstance(raw_claims, list) and evidence:
            raw_claims = [
                {
                    "claimId": safe_claim_id(title or url, idx),
                    "claimText": evidence,
                    "sourceUrl": url,
                    "reliabilityClass": coerce_text(item.get("reliabilityClass")) or "source_claim",
                }
            ]
        payloads.append(
            {
                "tool": coerce_text(item.get("tool")) or "web_search+web_fetch",
                "provider": "openclaw_native_agent_web",
                "query": query,
                "url": url,
                "title": title,
                "snippet": evidence,
                "sourceType": coerce_text(item.get("sourceType")) or "native_web_source",
                "reliabilityClass": coerce_text(item.get("reliabilityClass")) or "openclaw_native_web_receipt",
                "observedAt": now_iso(),
                "turnId": turn_id,
                "sessionKey": session_key,
                "toolCallId": f"{tool_call_id}:openclaw_native:{idx}",
                "extractedClaims": raw_claims if isinstance(raw_claims, list) else [],
                "sourceRefs": [url],
                "fetchedContentPreview": evidence,
                "nativeAgentRunId": run_id,
            }
        )
    return payloads


def build_openclaw_native_web_prompt(query: str, target_url: str = "") -> str:
    request_line = (
        f"Fetch this exact URL first, then search only if needed: {target_url}"
        if target_url
        else f"Search and fetch source evidence for this query: {query}"
    )
    return (
        "You are a read-only source retrieval helper for ME-ANNA's controller-owned "
        "external_reference_surface. Use OpenClaw web_search and web_fetch when available. "
        "Do not answer as ME-ANNA and do not decide her final truth. Return only JSON with "
        "this shape: {\"receipts\":[{\"url\":\"...\",\"title\":\"...\",\"snippet\":\"short "
        "source evidence excerpt\",\"sourceType\":\"url_fetch or search_result\","
        "\"reliabilityClass\":\"primary_or_scholarly_reference/source_claim/etc\","
        "\"extractedClaims\":[{\"claimId\":\"claim_1\",\"claimText\":\"claim supported by "
        "the source\",\"sourceUrl\":\"...\"}]}],\"limitations\":[\"...\"]}. "
        f"{request_line}"
    )


def run_openclaw_native_web_reference(
    workspace: Path,
    *,
    query: str,
    target_url: str = "",
    turn_id: str = "",
    session_key: str = "",
    tool_call_id: str = "",
    request: dict[str, Any] | None = None,
) -> dict[str, Any]:
    req = request if isinstance(request, dict) else {}
    search_query = coerce_text(query)
    url = clean_url(target_url)
    if not search_query and not url:
        return {"status": "FAIL", "reason": "native OpenClaw web request needs a query or URL", "events": []}
    capability_status = installed_openclaw_web_capability_status()
    allow_keyless_managed = bool(req.get("allowKeylessManagedSearch")) or coerce_text(
        os.environ.get("ME_ANNA_EXTERNAL_REFERENCE_ALLOW_KEYLESS_MANAGED_SEARCH")
    ).lower() in {"1", "true", "yes"}
    if (
        capability_status.get("configuredSearxngBaseUrl")
        and not capability_status.get("supportsOpenClawBundledSearxngProvider")
        and not capability_status.get("supportsOpenAICodexNativeWebSearch")
        and not allow_keyless_managed
    ):
        return {
            "status": "FAIL",
            "backend": "openclaw_native_agent_web",
            "reason": (
                "configured SearXNG endpoint exists, but this installed OpenClaw runtime does not expose "
                "a bundled SearXNG web_search provider; use controller_searxng backend or upgrade OpenClaw safely"
            ),
            "events": [],
            "openclawWebCapability": capability_status,
            "currentTurnReceiptCount": len(current_turn_receipts(workspace, turn_id=turn_id)),
        }
    if not native_or_provider_backed_web_available(capability_status) and not allow_keyless_managed:
        return {
            "status": "FAIL",
            "backend": "openclaw_native_agent_web",
            "reason": (
                "OpenClaw native/provider-backed web search is not available; refusing keyless managed "
                "DuckDuckGo fallback as a closing proof path"
            ),
            "events": [],
            "openclawWebCapability": capability_status,
            "currentTurnReceiptCount": len(current_turn_receipts(workspace, turn_id=turn_id)),
        }
    session_seed = hashlib.sha1(
        "|".join([turn_id, session_key, search_query, url, now_iso()]).encode("utf-8", errors="replace")
    ).hexdigest()[:12]
    native_session_id = coerce_text(req.get("openclawSessionId")) or f"meanna-external-web-{session_seed}"
    profile = openclaw_profile_for_external_reference(req)
    timeout_seconds = coerce_int(req.get("timeoutSeconds"), OPENCLAW_NATIVE_WEB_TIMEOUT_SECONDS)
    cmd = [
        *resolve_openclaw_invocation(),
        "--no-color",
        "--profile",
        profile,
        "agent",
        "--local",
        "--session-id",
        native_session_id,
        "--message",
        build_openclaw_native_web_prompt(search_query, url),
        "--thinking",
        coerce_text(req.get("thinking")) or "xhigh",
        "--json",
        "--timeout",
        str(max(30, timeout_seconds)),
    ]
    cwd = openclaw_helper_cwd(workspace)
    env = os.environ.copy()
    env["ME_ANNA_EXTERNAL_REFERENCE_HELPER"] = "1"
    env["ME_ANNA_SUPPRESS_CONTROLLER_HOOKS"] = "external_reference"
    try:
        completed = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(45, timeout_seconds + 30),
            check=False,
        )
    except Exception as exc:
        return {
            "status": "FAIL",
            "reason": f"OpenClaw native web bridge failed before completion: {coerce_text(exc)}",
            "events": [],
            "openclawWebCapability": capability_status,
        }
    stdout = coerce_text(completed.stdout)
    stderr = coerce_text(completed.stderr)
    if completed.returncode != 0:
        return {
            "status": "FAIL",
            "reason": normalize_preview(f"OpenClaw native web bridge exited {completed.returncode}: {stderr or stdout}", 600),
            "events": [],
            "openclawWebCapability": capability_status,
        }
    text, data = payload_text_from_openclaw_json(stdout)
    run_id = coerce_text(data.get("runId")) if isinstance(data, dict) else ""
    payloads = native_receipt_payloads_from_agent_text(
        text,
        query=search_query or url,
        turn_id=turn_id,
        session_key=session_key,
        tool_call_id=tool_call_id or f"external-reference-{session_seed}",
        run_id=run_id,
    )
    transcript_text = ""
    transcript_path = ""
    transcript_used = False
    if not payloads:
        transcript_text, transcript_path = latest_assistant_text_from_openclaw_session(profile, native_session_id)
        transcript_payloads = native_receipt_payloads_from_agent_text(
            transcript_text,
            query=search_query or url,
            turn_id=turn_id,
            session_key=session_key,
            tool_call_id=tool_call_id or f"external-reference-{session_seed}",
            run_id=run_id,
        )
        if transcript_payloads:
            payloads = transcript_payloads
            text = transcript_text
            transcript_used = True
    events: list[dict[str, Any]] = []
    for payload in payloads:
        events.append(record_receipt(workspace, payload))
    if not events:
        events.append(
            {
                "status": "FAIL",
                "reason": normalize_preview("OpenClaw native web bridge returned no usable source receipts: " + text, 600),
                "receipt": {},
            }
        )
    return {
        "status": "PASS" if any(coerce_text(event.get("status")) == "PASS" for event in events) else "FAIL",
        "backend": "openclaw_native_agent_web",
        "nativeSessionId": native_session_id,
        "nativeRunId": run_id,
        "nativeCwd": str(cwd),
        "nativeTranscriptPath": transcript_path,
        "nativeTranscriptUsed": transcript_used,
        "openclawWebCapability": capability_status,
        "events": events,
        "currentTurnReceiptCount": len(current_turn_receipts(workspace, turn_id=turn_id)),
    }


def html_to_text(raw: str) -> str:
    text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", raw)
    text = re.sub(r"(?is)<br\s*/?>", "\n", text)
    text = re.sub(r"(?is)</p\s*>", "\n", text)
    text = re.sub(r"(?is)<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s+", "\n", text)
    return text.strip()


SOURCE_EXCERPT_STOPWORDS = {
    "about",
    "answer",
    "does",
    "from",
    "include",
    "official",
    "page",
    "say",
    "source",
    "state",
    "that",
    "the",
    "this",
    "turn",
    "used",
    "verify",
    "whether",
    "with",
}


def relevant_source_excerpt(text: str, query: str, *, max_chars: int = MAX_EXTRACT_CHARS) -> str:
    source = coerce_text(text)
    if not source:
        return ""
    lowered = source.lower()
    raw_terms = re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", coerce_text(query))
    terms: list[str] = []
    for term in raw_terms:
        lowered_term = term.lower()
        if lowered_term in SOURCE_EXCERPT_STOPWORDS:
            continue
        if lowered_term not in terms:
            terms.append(lowered_term)
    positions = [lowered.find(term) for term in terms if lowered.find(term) >= 0]
    if not positions:
        return source[: max(1, max_chars)]
    center = min(positions)
    start = max(0, center - max_chars // 4)
    end = min(len(source), start + max_chars)
    excerpt = source[start:end].strip()
    if start > 0:
        excerpt = "..." + excerpt
    if end < len(source):
        excerpt = excerpt.rstrip() + "..."
    return excerpt


def urlopen_readonly(request: urllib.request.Request, *, timeout: int = 20):
    try:
        import certifi  # type: ignore

        context = ssl.create_default_context(cafile=certifi.where())
        return urllib.request.urlopen(request, timeout=timeout, context=context)
    except ImportError:
        return urllib.request.urlopen(request, timeout=timeout)


def fetch_url_bytes_readonly(request: urllib.request.Request, target_url: str, *, timeout: int = 20) -> tuple[bytes, str, str]:
    try:
        with urlopen_readonly(request, timeout=timeout) as response:
            return response.read(MAX_FETCH_BYTES), coerce_text(response.headers.get("content-type")), "python_urllib"
    except Exception as exc:
        reason = coerce_text(exc)
        if "CERTIFICATE_VERIFY_FAILED" not in reason:
            raise
        curl = shutil.which("curl.exe") or shutil.which("curl")
        if not curl:
            raise
        completed = subprocess.run(
            [
                curl,
                "--location",
                "--max-time",
                str(timeout),
                "--silent",
                "--show-error",
                "--user-agent",
                "ME-ANNA-external-reference/1.0 read-only fetch",
                target_url,
            ],
            cwd=str(Path.cwd()),
            text=False,
            capture_output=True,
            timeout=timeout + 5,
            check=False,
        )
        if completed.returncode != 0:
            detail = completed.stderr.decode("utf-8", errors="replace")[:300]
            raise RuntimeError(f"curl fallback failed after Python TLS verification failure: {detail}") from exc
        return completed.stdout[:MAX_FETCH_BYTES], "", "curl_fallback_after_python_tls_failure"


def fetch_url_receipt(
    workspace: Path,
    url: str,
    *,
    query: str = "",
    max_chars: int = MAX_EXTRACT_CHARS,
    turn_id: str = "",
    session_key: str = "",
    tool_call_id: str = "",
) -> dict[str, Any]:
    target_url = coerce_text(url)
    if not target_url.startswith(("http://", "https://")):
        return {"status": "FAIL", "reason": "web fetch supports http/https URLs only", "receipt": {}}
    request = urllib.request.Request(
        target_url,
        headers={
            "User-Agent": "ME-ANNA-external-reference/1.0 read-only fetch",
            "Accept-Language": "en-US,en;q=0.9",
        },
        method="GET",
    )
    raw, content_type, fetch_transport = fetch_url_bytes_readonly(request, target_url, timeout=20)
    decoded = raw.decode("utf-8", errors="replace")
    readable = html_to_text(decoded) if "html" in content_type.lower() or "<html" in decoded[:500].lower() else decoded
    title_match = re.search(r"(?is)<title[^>]*>(.*?)</title>", decoded)
    title = html.unescape(title_match.group(1)).strip() if title_match else target_url
    excerpt = relevant_source_excerpt(readable, query, max_chars=max_chars)
    receipt_payload = {
        "tool": "web_fetch",
        "provider": "controller_read_only_fetch",
        "query": query,
        "url": target_url,
        "title": title,
        "snippet": excerpt,
        "sourceType": "url_fetch",
        "reliabilityClass": "fetched_source",
        "observedAt": now_iso(),
        "turnId": turn_id,
        "sessionKey": session_key,
        "toolCallId": tool_call_id,
        "contentSha256": hashlib.sha256(raw).hexdigest(),
        "fetchedContentPreview": relevant_source_excerpt(readable, query, max_chars=min(max_chars, 1200)),
        "fetchTransport": fetch_transport,
    }
    return record_receipt(workspace, receipt_payload)


def extract_search_results(raw_html: str, *, max_results: int = MAX_SEARCH_RESULTS) -> list[dict[str, str]]:
    results: list[dict[str, str]] = []
    for match in re.finditer(r'(?is)<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', raw_html):
        href = html.unescape(match.group(1))
        parsed = urllib.parse.urlparse(href)
        query = urllib.parse.parse_qs(parsed.query)
        url = usable_search_result_url((query.get("uddg") or [""])[0] or href)
        title = html_to_text(match.group(2))
        if url and not any(item.get("url") == url for item in results):
            results.append({"url": url, "title": normalize_preview(title, 180)})
        if len(results) >= max_results:
            break
    if results:
        return results
    for match in URL_RE.finditer(raw_html):
        url = usable_search_result_url(html.unescape(match.group(0)))
        if url and not any(item.get("url") == url for item in results):
            results.append({"url": url, "title": url})
        if len(results) >= max_results:
            break
    return results


def search_web_receipt(
    workspace: Path,
    query: str,
    *,
    turn_id: str = "",
    session_key: str = "",
    tool_call_id: str = "",
    max_results: int = MAX_SEARCH_RESULTS,
) -> dict[str, Any]:
    search_query = coerce_text(query)
    if not search_query:
        return {"status": "FAIL", "reason": "web search query is empty", "receipt": {}, "results": []}
    params = urllib.parse.urlencode({"q": search_query})
    url = f"https://duckduckgo.com/html/?{params}"
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ME-ANNA-external-reference/1.0",
            "Accept-Language": "en-US,en;q=0.9",
        },
        method="GET",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        raw = response.read(MAX_FETCH_BYTES)
    decoded = raw.decode("utf-8", errors="replace")
    results = extract_search_results(decoded, max_results=max_results)
    receipt_payload = {
        "tool": "web_search",
        "provider": "controller_read_only_search_duckduckgo",
        "query": search_query,
        "url": url,
        "title": f"Search results for {search_query}",
        "snippet": "\n".join(f"{idx}. {item.get('title')} - {item.get('url')}" for idx, item in enumerate(results, 1)),
        "sourceType": "search_result",
        "reliabilityClass": "search_index",
        "observedAt": now_iso(),
        "turnId": turn_id,
        "sessionKey": session_key,
        "toolCallId": tool_call_id,
        "contentSha256": hashlib.sha256(raw).hexdigest(),
        "fetchedContentPreview": normalize_preview(decoded, 1200),
        "sourceRefs": [item.get("url") for item in results if item.get("url")],
    }
    recorded = record_receipt(workspace, receipt_payload)
    recorded["results"] = results
    return recorded


def search_searxng_receipt(
    workspace: Path,
    query: str,
    *,
    base_url: str = "",
    turn_id: str = "",
    session_key: str = "",
    tool_call_id: str = "",
    max_results: int = MAX_SEARCH_RESULTS,
) -> dict[str, Any]:
    search_query = coerce_text(query)
    if not search_query:
        return {"status": "FAIL", "reason": "SearXNG search query is empty", "receipt": {}, "results": []}
    resolved_base_url = normalize_base_url(base_url) or configured_searxng_base_url()
    if not resolved_base_url:
        return {"status": "FAIL", "reason": "SearXNG base URL is not configured", "receipt": {}, "results": []}
    params = urllib.parse.urlencode({"q": search_query, "format": "json"})
    url = f"{resolved_base_url}/search?{params}"
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "ME-ANNA-external-reference/1.0 SearXNG read-only search",
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9",
        },
        method="GET",
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        raw = response.read(MAX_FETCH_BYTES)
        content_type = coerce_text(response.headers.get("content-type"))
    decoded = raw.decode("utf-8", errors="replace")
    try:
        parsed = json.loads(decoded)
    except Exception as exc:
        return {
            "status": "FAIL",
            "reason": f"SearXNG did not return JSON; JSON format may be disabled: {coerce_text(exc)}",
            "receipt": {},
            "results": [],
            "contentType": content_type,
        }
    results: list[dict[str, str]] = []
    for item in parsed.get("results") if isinstance(parsed.get("results"), list) else []:
        if not isinstance(item, dict):
            continue
        result_url = usable_search_result_url(item.get("url"))
        if not result_url or any(existing.get("url") == result_url for existing in results):
            continue
        title = normalize_preview(item.get("title") or result_url, 180)
        snippet = normalize_preview(item.get("content") or item.get("snippet") or "", 500)
        results.append({"url": result_url, "title": title, "snippet": snippet})
        if len(results) >= max_results:
            break
    receipt_payload = {
        "tool": "web_search",
        "provider": "controller_read_only_search_searxng",
        "query": search_query,
        "url": url,
        "title": f"SearXNG search results for {search_query}",
        "snippet": "\n".join(
            f"{idx}. {item.get('title')} - {item.get('url')} {item.get('snippet') or ''}".strip()
            for idx, item in enumerate(results, 1)
        ),
        "sourceType": "search_result",
        "reliabilityClass": "search_index",
        "observedAt": now_iso(),
        "turnId": turn_id,
        "sessionKey": session_key,
        "toolCallId": tool_call_id,
        "contentSha256": hashlib.sha256(raw).hexdigest(),
        "fetchedContentPreview": normalize_preview(decoded, 1200),
        "sourceRefs": [item.get("url") for item in results if item.get("url")],
    }
    recorded = record_receipt(workspace, receipt_payload)
    recorded["results"] = results
    recorded["searxngBaseUrl"] = resolved_base_url
    return recorded


def current_turn_receipts(workspace: Path, *, turn_id: str) -> list[dict[str, Any]]:
    wanted = coerce_text(turn_id)
    if not wanted:
        return []
    state = load_state(workspace)
    return [
        receipt
        for receipt in (state.get("receipts") if isinstance(state.get("receipts"), list) else [])
        if coerce_text((receipt if isinstance(receipt, dict) else {}).get("turnId")) == wanted
    ]


def build_controller_basic_reference_receipts_for_turn(workspace: Path, request: dict[str, Any]) -> dict[str, Any]:
    item = request if isinstance(request, dict) else {}
    turn_id = coerce_text(item.get("turnId"))
    session_key = coerce_text(item.get("sessionKey"))
    tool_call_id = coerce_text(item.get("toolCallId")) or f"external-reference-{turn_id or hashlib.sha1(json.dumps(item, sort_keys=True).encode('utf-8', errors='replace')).hexdigest()[:8]}"
    query = coerce_text(item.get("query"))
    target_url = clean_url(item.get("url"))
    events: list[dict[str, Any]] = []
    if query and not target_url:
        try:
            search_result = search_web_receipt(
                workspace,
                query,
                turn_id=turn_id,
                session_key=session_key,
                tool_call_id=f"{tool_call_id}:search",
            )
            events.append(search_result)
            results = search_result.get("results") if isinstance(search_result.get("results"), list) else []
            fetch_urls = ranked_fetch_urls_from_results(results, max_items=3)
        except Exception as exc:
            events.append({"status": "FAIL", "reason": f"web search failed: {coerce_text(exc)}", "receipt": {}})
            fetch_urls = []
    else:
        fetch_urls = [target_url] if target_url else []
    for fetch_url in fetch_urls[:3]:
        try:
            events.append(
                fetch_url_receipt(
                    workspace,
                    fetch_url,
                    query=query,
                    turn_id=turn_id,
                    session_key=session_key,
                    tool_call_id=f"{tool_call_id}:fetch",
                )
            )
        except Exception as exc:
            events.append({"status": "FAIL", "reason": f"web fetch failed: {coerce_text(exc)}", "receipt": {}})
    return {
        "status": "PASS" if any(coerce_text(event.get("status")) == "PASS" for event in events) else "FAIL",
        "events": events,
        "currentTurnReceiptCount": len(current_turn_receipts(workspace, turn_id=turn_id)),
    }


def build_searxng_reference_receipts_for_turn(workspace: Path, request: dict[str, Any]) -> dict[str, Any]:
    item = request if isinstance(request, dict) else {}
    turn_id = coerce_text(item.get("turnId"))
    session_key = coerce_text(item.get("sessionKey"))
    tool_call_id = coerce_text(item.get("toolCallId")) or f"external-reference-{turn_id or hashlib.sha1(json.dumps(item, sort_keys=True).encode('utf-8', errors='replace')).hexdigest()[:8]}"
    query = coerce_text(item.get("query"))
    target_url = clean_url(item.get("url"))
    base_url = configured_searxng_base_url(item)
    events: list[dict[str, Any]] = []
    if query and not target_url:
        try:
            search_result = search_searxng_receipt(
                workspace,
                query,
                base_url=base_url,
                turn_id=turn_id,
                session_key=session_key,
                tool_call_id=f"{tool_call_id}:searxng-search",
            )
            events.append(search_result)
            results = search_result.get("results") if isinstance(search_result.get("results"), list) else []
            fetch_urls = ranked_fetch_urls_from_results(results, max_items=3)
        except Exception as exc:
            events.append({"status": "FAIL", "reason": f"SearXNG search failed: {coerce_text(exc)}", "receipt": {}})
            fetch_urls = []
    else:
        fetch_urls = [target_url] if target_url else []
    for fetch_url in fetch_urls[:3]:
        try:
            events.append(
                fetch_url_receipt(
                    workspace,
                    fetch_url,
                    query=query,
                    turn_id=turn_id,
                    session_key=session_key,
                    tool_call_id=f"{tool_call_id}:fetch",
                )
            )
        except Exception as exc:
            events.append({"status": "FAIL", "reason": f"web fetch failed: {coerce_text(exc)}", "receipt": {}})
    return {
        "status": "PASS" if any(coerce_text(event.get("status")) == "PASS" for event in events) else "FAIL",
        "backend": "controller_searxng",
        "searxngBaseUrl": base_url,
        "events": events,
        "currentTurnReceiptCount": len(current_turn_receipts(workspace, turn_id=turn_id)),
    }


def build_external_reference_receipts_for_turn(workspace: Path, request: dict[str, Any]) -> dict[str, Any]:
    item = request if isinstance(request, dict) else {}
    backend = (
        coerce_text(item.get("backend"))
        or coerce_text(os.environ.get("ME_ANNA_EXTERNAL_REFERENCE_BACKEND"))
        or "auto"
    ).lower()
    if backend in {"controller_basic", "controller_read_only", "duckduckgo", "python_basic"}:
        result = build_controller_basic_reference_receipts_for_turn(workspace, item)
        result["backend"] = "controller_basic"
        return result
    if backend in {"searxng", "controller_searxng", "searxng_http"}:
        return build_searxng_reference_receipts_for_turn(workspace, item)
    if backend == "auto" and configured_searxng_base_url(item):
        result = build_searxng_reference_receipts_for_turn(workspace, item)
        result["backendResolution"] = "configured_searxng_preferred"
        return result
    turn_id = coerce_text(item.get("turnId"))
    query = coerce_text(item.get("query"))
    target_url = clean_url(item.get("url"))
    native_result = run_openclaw_native_web_reference(
        workspace,
        query=query,
        target_url=target_url,
        turn_id=turn_id,
        session_key=coerce_text(item.get("sessionKey")),
        tool_call_id=coerce_text(item.get("toolCallId")),
        request=item,
    )
    if coerce_text(native_result.get("status")) == "PASS":
        return native_result
    if not bool(item.get("allowControllerBasicFallback")):
        return native_result
    fallback = build_controller_basic_reference_receipts_for_turn(workspace, item)
    events = [
        *([{"status": "FAIL", "reason": coerce_text(native_result.get("reason")), "receipt": {}}] if native_result else []),
        *(fallback.get("events") if isinstance(fallback.get("events"), list) else []),
    ]
    return {
        "status": "PASS" if any(coerce_text(event.get("status")) == "PASS" for event in events) else "FAIL",
        "backend": "openclaw_native_agent_web_with_controller_basic_fallback",
        "events": events,
        "nativeAttempt": {k: native_result.get(k) for k in ("status", "reason", "nativeSessionId", "nativeRunId", "nativeCwd", "nativeTranscriptPath", "nativeTranscriptUsed", "backend")},
        "currentTurnReceiptCount": len(current_turn_receipts(workspace, turn_id=turn_id)),
    }


def payload_size(value: Any) -> dict[str, int]:
    text = json.dumps(value, ensure_ascii=True, sort_keys=True)
    return {
        "chars": len(text),
        "approxTokens": max(1, len(text) // 4),
    }


def make_fact(
    fact_id: str,
    text: str,
    *,
    source_ref: str,
    confidence: float = 0.82,
    source_turn_id: str = "",
    source_timestamp: str = "",
) -> dict[str, Any]:
    return {
        "factId": fact_id,
        "factKind": "external_reference_evidence",
        "text": normalize_preview(text, 900),
        "sourceRef": source_ref,
        "sourceSurface": "external_reference_surface",
        "sourceRole": "external_reference_receipts",
        "sourceTurnId": source_turn_id,
        "sourceTimestamp": source_timestamp,
        "freshnessClass": "per_receipt",
        "confidence": confidence,
    }


def compact_open_attempt_result(result: dict[str, Any]) -> dict[str, Any]:
    item = result if isinstance(result, dict) else {}
    capability = item.get("openclawWebCapability") if isinstance(item.get("openclawWebCapability"), dict) else {}
    events: list[dict[str, Any]] = []
    for raw in item.get("events") if isinstance(item.get("events"), list) else []:
        event = raw if isinstance(raw, dict) else {}
        receipt = event.get("receipt") if isinstance(event.get("receipt"), dict) else {}
        events.append(
            {
                "status": coerce_text(event.get("status")),
                "reason": normalize_preview(event.get("reason"), 180),
                "receiptId": coerce_text(receipt.get("receiptId")),
                "tool": coerce_text(receipt.get("tool")),
                "provider": coerce_text(receipt.get("provider")),
                "url": normalize_preview(receipt.get("url"), 260),
                "title": normalize_preview(receipt.get("title"), 180),
                "turnId": coerce_text(receipt.get("turnId")),
                "observedAt": coerce_text(receipt.get("observedAt")),
            }
        )
    return {
        "status": coerce_text(item.get("status")),
        "backend": coerce_text(item.get("backend")),
        "backendResolution": coerce_text(item.get("backendResolution")),
        "searxngBaseUrl": coerce_text(item.get("searxngBaseUrl")),
        "nativeSessionId": coerce_text(item.get("nativeSessionId")),
        "nativeRunId": coerce_text(item.get("nativeRunId")),
        "openclawWebCapability": {
            "installedOpenClawVersion": coerce_text(capability.get("installedOpenClawVersion")),
            "supportsOpenAICodexNativeWebSearch": bool(capability.get("supportsOpenAICodexNativeWebSearch")),
            "supportsOpenClawBundledSearxngProvider": bool(capability.get("supportsOpenClawBundledSearxngProvider")),
            "nativeOrProviderBackedWebAvailable": bool(capability.get("nativeOrProviderBackedWebAvailable")),
            "configuredSearchProvidersFromEnv": [
                coerce_text(provider)
                for provider in (capability.get("configuredSearchProvidersFromEnv") if isinstance(capability.get("configuredSearchProvidersFromEnv"), list) else [])
                if coerce_text(provider)
            ][:8],
            "configuredSearchProvidersFromConfig": [
                coerce_text(provider)
                for provider in (capability.get("configuredSearchProvidersFromConfig") if isinstance(capability.get("configuredSearchProvidersFromConfig"), list) else [])
                if coerce_text(provider)
            ][:8],
            "controllerSearxngAvailable": bool(capability.get("controllerSearxngAvailable")),
            "managedSearchProviderRisk": coerce_text(capability.get("managedSearchProviderRisk")),
        },
        "currentTurnReceiptCount": len(events),
        "events": events[:5],
    }


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    base = base_deck if isinstance(base_deck, dict) else {}
    open_request = request if isinstance(request, dict) else {}
    workspace_text = coerce_text(((base.get("sourceCatalog") or {}) if isinstance(base.get("sourceCatalog"), dict) else {}).get("workspace"))
    workspace = Path(workspace_text).resolve() if workspace_text else Path.cwd()
    ensure_result: dict[str, Any] = {}
    external_request = open_request.get("externalReferenceOpenRequest") if isinstance(open_request.get("externalReferenceOpenRequest"), dict) else {}
    require_current_turn = bool(external_request.get("requireCurrentTurn"))
    if require_current_turn and not bool(external_request.get("skipExecution")):
        ensure_result = build_external_reference_receipts_for_turn(workspace, external_request)
    state = load_state(workspace)
    receipts = state.get("receipts") if isinstance(state.get("receipts"), list) else []
    current_turn_id = coerce_text(external_request.get("turnId")) or coerce_text(base.get("turnId"))
    if require_current_turn and current_turn_id:
        latest = [receipt for receipt in receipts if coerce_text((receipt if isinstance(receipt, dict) else {}).get("turnId")) == current_turn_id][-MAX_OPEN_RECEIPTS:]
    else:
        latest = receipts[-MAX_OPEN_RECEIPTS:]
    facts: list[dict[str, Any]] = []
    omitted: list[str] = []
    for receipt in latest:
        receipt_id = coerce_text(receipt.get("receiptId"))
        if not receipt_id:
            continue
        source_ref = coerce_text(receipt.get("url")) or receipt_id
        headline = coerce_text(receipt.get("title")) or coerce_text(receipt.get("query")) or source_ref
        facts.append(
            make_fact(
                f"external_reference:receipt:{receipt_id}",
                f"{coerce_text(receipt.get('tool'))} receipt {receipt_id}: {headline}.",
                source_ref=source_ref,
                confidence=0.78,
                source_turn_id=coerce_text(receipt.get("turnId")),
                source_timestamp=coerce_text(receipt.get("observedAt")),
            )
        )
        excerpt = coerce_text(receipt.get("fetchedContentPreview") or receipt.get("snippet"))
        if excerpt:
            facts.append(
                make_fact(
                    f"external_reference:{receipt_id}:content_excerpt",
                    excerpt,
                    source_ref=source_ref,
                    confidence=0.82,
                    source_turn_id=coerce_text(receipt.get("turnId")),
                    source_timestamp=coerce_text(receipt.get("observedAt")),
                )
            )
        for claim in receipt.get("extractedClaims") if isinstance(receipt.get("extractedClaims"), list) else []:
            claim_id = coerce_text((claim if isinstance(claim, dict) else {}).get("claimId"))
            claim_text = coerce_text((claim if isinstance(claim, dict) else {}).get("claimText"))
            if claim_id and claim_text:
                facts.append(
                    make_fact(
                        f"external_reference:{receipt_id}:{claim_id}",
                        claim_text,
                        source_ref=coerce_text((claim if isinstance(claim, dict) else {}).get("sourceUrl")) or source_ref,
                        confidence=0.84,
                        source_turn_id=coerce_text(receipt.get("turnId")),
                        source_timestamp=coerce_text(receipt.get("observedAt")),
                    )
                )
    if len(receipts) > len(latest):
        omitted.append(f"external_reference:receipts[0:{len(receipts) - len(latest)}]")
    if not facts:
        facts = [
            {
                "factId": "external_reference:limitation",
                "factKind": "surface_limitation",
                "text": (
                    "No current-turn external-reference receipt could be opened for this turn."
                    if require_current_turn
                    else "No external-reference receipts are open in this turn."
                ),
                "sourceRef": str(EXTERNAL_REFERENCE_RECEIPTS_REL),
                "sourceSurface": "external_reference_surface",
                "sourceRole": "controller_truth",
                "sourceTurnId": current_turn_id,
                "sourceTimestamp": now_iso(),
                "freshnessClass": "none",
                "confidence": 1.0,
            }
        ]
    payload = {
        "surfaceId": "external_reference_surface",
        "available": any(fact.get("factKind") != "surface_limitation" for fact in facts),
        "freshnessClass": "per_receipt" if receipts else "none",
        "sourceStateRefs": [str(EXTERNAL_REFERENCE_RECEIPTS_REL), str(EXTERNAL_REFERENCE_STATE_REL)],
        "summary": normalize_preview(state.get("summary"), 520),
        "facts": facts[:24],
        "receipts": latest,
        "currentTurnReceiptRequired": require_current_turn,
        "currentTurnReceiptCount": len(latest) if require_current_turn else 0,
        "openRequest": external_request,
        "openAttemptResult": compact_open_attempt_result(ensure_result),
        "omittedRefs": omitted,
        "claimBoundary": "External-reference facts are read-only source receipts. They do not authorize external writes/actions or turn operator-bestowed doctrine into philology unless the specific claim is supported by a fetched/search receipt.",
    }
    payload["payloadSize"] = payload_size(payload)
    return payload
