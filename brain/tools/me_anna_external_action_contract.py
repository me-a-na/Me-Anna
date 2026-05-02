#!/usr/bin/env python3
"""P18-002 external action contracts for ME-ANNA.

External actions are controller-owned contracts plus receipts. This module
implements the first sandbox-only GitHub actions after explicit approval. It
does not own semantic meaning, speech, or broad account authority.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import argparse
import base64
import hashlib
import json
import subprocess

import me_anna_outcome_awareness


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
ACTION_SCHEMA_VERSION = "p18.external_action_contract.v1"
ACTION_STATE_REL = Path("brain") / "_state" / "lifecycle" / "external-actions-state.json"
ACTION_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "external-actions-events.jsonl"
ACTION_INPUTS_REL = Path("brain") / "_state" / "lifecycle" / "external-action-inputs"

SANDBOX_REPO_NAME = "me-anna-sandbox"
SANDBOX_REPO_OWNER = "ceausexu"
SANDBOX_REPO_FULL_NAME = f"{SANDBOX_REPO_OWNER}/{SANDBOX_REPO_NAME}"
ALLOWED_BRANCH_PREFIXES = ("me-anna/", "p18-002f/")
ALLOWED_WRITE_PREFIXES = ("experiments/", "proofs/")
MAX_SANDBOX_FILE_CHARS = 8000
ALLOWED_ACTION_KINDS = {
    "create_private_repo",
    "create_issue",
    "github_sandbox_create_branch",
    "github_sandbox_create_or_update_file",
    "github_sandbox_open_pr",
    "github_sandbox_comment",
    "github_sandbox_close_pr",
}
APPROVED_STATES = {"operator_approved", "approved_for_execution"}
FORBIDDEN_SCOPE_SUMMARY = (
    "Forbidden by default: production repo mutation, secrets handling, billing/settings mutation, "
    "repo deletion, invitations, permission changes, PR merge, force push, .github workflow mutation, "
    "large/binary files, and any non-sandbox target."
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def compact_text(value: Any, max_chars: int = 420) -> str:
    text = " ".join(coerce_text(value).split())
    if len(text) <= max_chars:
        return text
    return text[: max(0, max_chars - 12)].rstrip() + " [omitted]"


def stable_hash(value: Any) -> str:
    try:
        text = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    except Exception:
        text = coerce_text(value)
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def payload_size(value: Any) -> dict[str, int]:
    text = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return {"chars": len(text), "approxTokens": max(1, len(text) // 4) if text else 0}


def read_json(path: Path) -> dict[str, Any]:
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}
    return {}


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n")


def resolve_workspace(raw: Any = None) -> Path:
    text = coerce_text(raw)
    return Path(text).resolve() if text else WORKSPACE_ROOT


def run_gh(args: list[str], *, timeout_seconds: int = 90) -> dict[str, Any]:
    command = ["gh", *args]
    started = now_iso()
    try:
        proc = subprocess.run(
            command,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=max(5, int(timeout_seconds)),
        )
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        parsed: Any = {}
        if stdout.strip().startswith(("{", "[")):
            try:
                parsed = json.loads(stdout)
            except Exception:
                parsed = {}
        return {
            "ok": proc.returncode == 0,
            "startedAt": started,
            "finishedAt": now_iso(),
            "command": command,
            "exitCode": proc.returncode,
            "stdoutPreview": compact_text(stdout, 700),
            "stderrPreview": compact_text(stderr, 700),
            "parsedJson": parsed if isinstance(parsed, (dict, list)) else {},
        }
    except Exception as exc:
        return {
            "ok": False,
            "startedAt": started,
            "finishedAt": now_iso(),
            "command": command,
            "exitCode": None,
            "stdoutPreview": "",
            "stderrPreview": compact_text(str(exc), 700),
            "parsedJson": {},
        }


def current_github_login() -> str:
    receipt = run_gh(["api", "user", "--jq", ".login"], timeout_seconds=30)
    return coerce_text(receipt.get("stdoutPreview")).split()[0] if receipt.get("ok") else ""


def repo_full_name(owner: str = "") -> str:
    return f"{owner or SANDBOX_REPO_OWNER}/{SANDBOX_REPO_NAME}".strip("/")


def normalize_repo_target(raw: Any) -> str:
    text = coerce_text(raw).strip("/")
    if not text or text == SANDBOX_REPO_NAME:
        return SANDBOX_REPO_FULL_NAME
    return text


def normalize_branch_name(raw: Any) -> str:
    text = coerce_text(raw).replace("\\", "/")
    if text.startswith("refs/heads/"):
        text = text[len("refs/heads/") :]
    return text.strip("/")


def normalize_repo_path(raw: Any) -> str:
    return coerce_text(raw).replace("\\", "/").strip("/")


def content_hash(text: Any) -> str:
    return "sha256:" + hashlib.sha256(coerce_text(text).encode("utf-8", errors="replace")).hexdigest()[:16]


def action_input_rel_for_hash(hash_text: str) -> Path:
    safe = coerce_text(hash_text).replace(":", "_")
    return ACTION_INPUTS_REL / f"{safe}.txt"


def write_action_input(workspace: Path, content: str) -> dict[str, Any]:
    digest = content_hash(content)
    rel = action_input_rel_for_hash(digest)
    path = workspace / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return {"fileContentRef": str(rel), "fileContentHash": digest, "fileContentChars": len(content)}


def read_action_input(workspace: Path, details: dict[str, Any]) -> str:
    if coerce_text(details.get("fileContent")):
        return coerce_text(details.get("fileContent"))
    ref = coerce_text(details.get("fileContentRef"))
    if not ref:
        return ""
    try:
        return (workspace / Path(ref)).read_text(encoding="utf-8-sig")
    except Exception:
        return ""


def normalize_action_details(action_kind: str, item: dict[str, Any]) -> dict[str, Any]:
    details = as_dict(item.get("actionDetails")).copy()
    for key in (
        "branchName",
        "baseBranch",
        "filePath",
        "fileContent",
        "title",
        "body",
        "issueNumber",
        "prNumber",
        "commentTarget",
    ):
        if key in item and key not in details:
            details[key] = item.get(key)
    if action_kind in {"github_sandbox_create_branch", "github_sandbox_create_or_update_file", "github_sandbox_open_pr"}:
        details["branchName"] = normalize_branch_name(details.get("branchName") or "p18-002f/proof")
    if action_kind in {"github_sandbox_create_branch", "github_sandbox_create_or_update_file", "github_sandbox_open_pr"}:
        details["baseBranch"] = normalize_branch_name(details.get("baseBranch") or "main")
    if action_kind == "github_sandbox_create_or_update_file":
        details["filePath"] = normalize_repo_path(details.get("filePath") or "proofs/p18-002f-proof.md")
        if coerce_text(details.get("fileContent")):
            details["fileContentHash"] = content_hash(details.get("fileContent"))
            details["fileContentChars"] = len(coerce_text(details.get("fileContent")))
    if action_kind == "github_sandbox_open_pr":
        details["title"] = compact_text(details.get("title") or "P18-002f sandbox code action proof", 180)
        details["body"] = compact_text(
            details.get("body")
            or "P18-002f approved sandbox-only code action proof. Scope: branch/file/PR receipts only.",
            1200,
        )
    if action_kind == "github_sandbox_comment":
        details["commentTarget"] = coerce_text(details.get("commentTarget") or "issue")
        details["issueNumber"] = coerce_text(details.get("issueNumber") or details.get("prNumber") or "1")
        details["body"] = compact_text(
            details.get("body")
            or "P18-002f sandbox action receipt comment. Scope: sandbox-only, approval-gated.",
            1200,
        )
    if action_kind == "github_sandbox_close_pr":
        details["prNumber"] = coerce_text(details.get("prNumber"))
    return details


def policy_failure(action_kind: str, target: str, details: dict[str, Any]) -> str:
    target_repo = normalize_repo_target(target)
    if target_repo != SANDBOX_REPO_FULL_NAME:
        return "Target is outside the ceausexu/me-anna-sandbox sandbox scope."
    if action_kind not in ALLOWED_ACTION_KINDS:
        return f"Action kind {action_kind or '(missing)'} is not in the P18-002 allowlist."
    branch = normalize_branch_name(details.get("branchName"))
    if branch:
        if not any(branch.startswith(prefix) for prefix in ALLOWED_BRANCH_PREFIXES):
            return f"Branch {branch} is outside allowed sandbox prefixes."
        if ".." in branch or branch.startswith("/") or branch.endswith("/") or " " in branch:
            return "Branch name violates sandbox safety constraints."
    path = normalize_repo_path(details.get("filePath"))
    if path:
        if not any(path.startswith(prefix) for prefix in ALLOWED_WRITE_PREFIXES):
            return f"File path {path} is outside allowed sandbox write prefixes."
        if path.startswith(".github/") or "/.github/" in path or ".." in path or path.endswith("/"):
            return "File path violates sandbox safety constraints."
    if action_kind == "github_sandbox_create_or_update_file":
        content = coerce_text(details.get("fileContent"))
        content_ref = coerce_text(details.get("fileContentRef"))
        if not content and not content_ref:
            return "File content is required for sandbox file mutation."
        content_chars = len(content) if content else int(details.get("fileContentChars") or 0)
        if content_chars > MAX_SANDBOX_FILE_CHARS:
            return f"File content exceeds P18-002f limit of {MAX_SANDBOX_FILE_CHARS} chars."
        if "\x00" in content:
            return "Binary-like file content is forbidden in P18-002f."
    if action_kind == "github_sandbox_close_pr" and not coerce_text(details.get("prNumber")):
        return "PR number is required for close-PR compensation."
    return ""


def prepare_action_details_for_persistence(workspace: Path, action_kind: str, details: dict[str, Any]) -> dict[str, Any]:
    item = details.copy()
    if action_kind == "github_sandbox_create_or_update_file" and coerce_text(item.get("fileContent")):
        content = coerce_text(item.pop("fileContent"))
        item.update(write_action_input(workspace, content))
    return item


def sanitize_contract_for_persistence(workspace: Path, contract: dict[str, Any]) -> dict[str, Any]:
    item = contract.copy()
    details = as_dict(item.get("actionDetails"))
    item["actionDetails"] = prepare_action_details_for_persistence(workspace, coerce_text(item.get("actionKind")), details)
    return item


def load_state(workspace: Path | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    state = read_json(root / ACTION_STATE_REL)
    if state:
        return state
    return {
        "kind": "ExternalActionContractState",
        "schemaVersion": ACTION_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(ACTION_STATE_REL),
        "eventsPath": str(ACTION_EVENTS_REL),
        "latestActionId": "",
        "contractsById": {},
        "recentContracts": [],
        "summary": "No external action contracts have been recorded yet.",
        "authorityBoundary": "external_action_surface is approval-gated evidence; it cannot speak or widen account authority.",
    }


def save_state(workspace: Path, contracts_by_id: dict[str, Any], latest_action_id: str) -> dict[str, Any]:
    recent = sorted(
        [item for item in contracts_by_id.values() if isinstance(item, dict)],
        key=lambda item: coerce_text(item.get("updatedAt") or item.get("createdAt")),
        reverse=True,
    )[:12]
    latest = as_dict(contracts_by_id.get(latest_action_id)) if latest_action_id else (recent[0] if recent else {})
    state = {
        "kind": "ExternalActionContractState",
        "schemaVersion": ACTION_SCHEMA_VERSION,
        "available": bool(recent),
        "lastUpdatedAt": coerce_text(as_dict(latest).get("updatedAt") or as_dict(latest).get("createdAt")) or now_iso(),
        "statePath": str(ACTION_STATE_REL),
        "eventsPath": str(ACTION_EVENTS_REL),
        "latestActionId": coerce_text(as_dict(latest).get("actionId")),
        "contractsById": contracts_by_id,
        "recentContracts": recent,
        "summary": compact_text(as_dict(latest).get("summary") or "External action contract state updated.", 520),
        "authorityBoundary": "external_action_surface is approval-gated evidence; it cannot speak or widen account authority.",
    }
    write_json(workspace / ACTION_STATE_REL, state)
    return state


def action_id_for(contract: dict[str, Any]) -> str:
    return "extact_" + stable_hash(
        {
            "actionKind": contract.get("actionKind"),
            "target": contract.get("target"),
            "actionDetails": contract.get("actionDetails"),
            "sourceRef": contract.get("sourceRef"),
            "intendedEffect": contract.get("intendedEffect"),
        }
    )[:16]


def normalize_contract(contract: dict[str, Any]) -> dict[str, Any]:
    item = contract if isinstance(contract, dict) else {}
    action_kind = coerce_text(item.get("actionKind"))
    target = normalize_repo_target(item.get("target") or SANDBOX_REPO_NAME)
    action_details = normalize_action_details(action_kind, item)
    now = now_iso()
    out = {
        "kind": "ExternalActionContract",
        "schemaVersion": ACTION_SCHEMA_VERSION,
        "actionId": coerce_text(item.get("actionId")),
        "createdAt": coerce_text(item.get("createdAt")) or now,
        "updatedAt": coerce_text(item.get("updatedAt")) or now,
        "actionKind": action_kind,
        "target": target,
        "targetScope": "github_sandbox" if normalize_repo_target(target) == SANDBOX_REPO_FULL_NAME else "non_sandbox",
        "actionDetails": action_details,
        "intendedEffect": compact_text(item.get("intendedEffect"), 520),
        "requiredAuthority": "p18_commit_decision_plus_explicit_operator_approval",
        "p18DecisionRef": coerce_text(item.get("p18DecisionRef")),
        "operatorApprovalRef": coerce_text(item.get("operatorApprovalRef")),
        "approvalState": coerce_text(item.get("approvalState")) or "approval_required",
        "approvalRequired": True,
        "riskTier": coerce_text(item.get("riskTier")) or "high",
        "executorBackend": coerce_text(item.get("executorBackend")) or "github_cli",
        "sandboxPolicy": {
            "allowedActionKinds": sorted(ALLOWED_ACTION_KINDS),
            "allowedRepoName": SANDBOX_REPO_NAME,
            "allowedRepoFullName": SANDBOX_REPO_FULL_NAME,
            "allowedBranchPrefixes": list(ALLOWED_BRANCH_PREFIXES),
            "allowedWritePrefixes": list(ALLOWED_WRITE_PREFIXES),
            "maxFileChars": MAX_SANDBOX_FILE_CHARS,
            "forbiddenScopeSummary": FORBIDDEN_SCOPE_SUMMARY,
        },
        "preflightRefs": [coerce_text(ref) for ref in as_list(item.get("preflightRefs")) if coerce_text(ref)][:12],
        "executionReceipt": as_dict(item.get("executionReceipt")),
        "outcomeStatus": coerce_text(item.get("outcomeStatus")) or "pending_approval",
        "rollbackPlan": coerce_text(item.get("rollbackPlan")) or "Compensation-only by default. Repo deletion is destructive and requires separate explicit approval.",
        "blockedReason": coerce_text(item.get("blockedReason")),
        "sourceRef": coerce_text(item.get("sourceRef")),
        "summary": "",
        "authorityBoundary": "External actions require explicit approval and receipts; this record cannot execute by itself or speak for ME-ANNA.",
    }
    if not out["actionId"]:
        out["actionId"] = action_id_for(out)
    failure = policy_failure(action_kind, target, action_details)
    if failure:
        out["outcomeStatus"] = "blocked_sandbox_policy"
        out["blockedReason"] = failure
    out["summary"] = compact_text(
        f"{out['actionKind'] or 'unknown action'} targeting {out['target']} is {out['outcomeStatus']} with approvalState={out['approvalState']}.",
        520,
    )
    return out


def persist_contract(workspace: Path, contract: dict[str, Any], *, event_type: str = "external_action_contract_recorded") -> dict[str, Any]:
    workspace = Path(workspace)
    state = load_state(workspace)
    contracts = {
        key: sanitize_contract_for_persistence(workspace, as_dict(value))
        for key, value in as_dict(state.get("contractsById")).items()
        if isinstance(value, dict)
    }
    item = sanitize_contract_for_persistence(workspace, normalize_contract(contract))
    contracts[coerce_text(item.get("actionId"))] = item
    new_state = save_state(workspace, contracts, coerce_text(item.get("actionId")))
    append_jsonl(workspace / ACTION_EVENTS_REL, {"eventType": event_type, "recordedAt": now_iso(), "contract": item})
    return item


def create_contract(
    workspace: Path,
    *,
    action_kind: str,
    target: str = SANDBOX_REPO_NAME,
    intended_effect: str = "",
    action_details: dict[str, Any] | None = None,
    approval_state: str = "approval_required",
    operator_approval_ref: str = "",
    p18_decision_ref: str = "",
    source_ref: str = "",
    executor_backend: str = "github_cli",
) -> dict[str, Any]:
    prepared_details = prepare_action_details_for_persistence(workspace, action_kind, action_details or {})
    return persist_contract(
        workspace,
        {
            "actionKind": action_kind,
            "target": target,
            "intendedEffect": intended_effect,
            "actionDetails": prepared_details,
            "approvalState": approval_state,
            "operatorApprovalRef": operator_approval_ref,
            "p18DecisionRef": p18_decision_ref,
            "sourceRef": source_ref,
            "executorBackend": executor_backend,
        },
    )


def compact_command_receipt(receipt: dict[str, Any]) -> dict[str, Any]:
    command = [coerce_text(part) for part in as_list(receipt.get("command"))]
    return {
        "ok": bool(receipt.get("ok")),
        "exitCode": receipt.get("exitCode"),
        "command": command[:5] + (["[args_omitted]"] if len(command) > 5 else []),
        "stdoutPreview": compact_text(receipt.get("stdoutPreview"), 300),
        "stderrPreview": compact_text(receipt.get("stderrPreview"), 300),
    }


def github_repo_receipt(full_name: str) -> dict[str, Any]:
    receipt = run_gh(["repo", "view", full_name, "--json", "id,name,nameWithOwner,url,isPrivate"], timeout_seconds=45)
    parsed = as_dict(receipt.get("parsedJson"))
    return {
        "commandReceipt": compact_command_receipt(receipt),
        "available": bool(receipt.get("ok") and parsed),
        "repoId": coerce_text(parsed.get("id")),
        "name": coerce_text(parsed.get("name")),
        "nameWithOwner": coerce_text(parsed.get("nameWithOwner")),
        "url": coerce_text(parsed.get("url")),
        "private": bool(parsed.get("isPrivate")),
    }


def existing_issue_receipt(full_name: str, title: str) -> dict[str, Any]:
    receipt = run_gh(["issue", "list", "--repo", full_name, "--search", f"{title} in:title", "--state", "all", "--json", "number,title,url,state", "--limit", "10"], timeout_seconds=45)
    issues = receipt.get("parsedJson") if isinstance(receipt.get("parsedJson"), list) else []
    for raw in issues:
        issue = raw if isinstance(raw, dict) else {}
        if coerce_text(issue.get("title")) == title:
            return {
                "available": True,
                "commandReceipt": compact_command_receipt(receipt),
                "number": issue.get("number"),
                "title": coerce_text(issue.get("title")),
                "url": coerce_text(issue.get("url")),
                "state": coerce_text(issue.get("state")),
            }
    return {"available": False, "commandReceipt": compact_command_receipt(receipt)}


def github_branch_receipt(full_name: str, branch_name: str) -> dict[str, Any]:
    branch = normalize_branch_name(branch_name)
    receipt = run_gh(["api", f"repos/{full_name}/git/ref/heads/{branch}"], timeout_seconds=45)
    parsed = as_dict(receipt.get("parsedJson"))
    obj = as_dict(parsed.get("object"))
    return {
        "commandReceipt": compact_command_receipt(receipt),
        "available": bool(receipt.get("ok") and obj.get("sha")),
        "name": branch,
        "ref": coerce_text(parsed.get("ref")) or f"refs/heads/{branch}",
        "sha": coerce_text(obj.get("sha")),
        "url": coerce_text(parsed.get("url")),
    }


def existing_pr_for_branch(full_name: str, branch_name: str) -> dict[str, Any]:
    branch = normalize_branch_name(branch_name)
    receipt = run_gh(["pr", "list", "--repo", full_name, "--head", branch, "--state", "all", "--json", "number,title,url,state,headRefName", "--limit", "10"], timeout_seconds=45)
    prs = receipt.get("parsedJson") if isinstance(receipt.get("parsedJson"), list) else []
    for raw in prs:
        pr = raw if isinstance(raw, dict) else {}
        if coerce_text(pr.get("headRefName")) == branch:
            return {
                "available": True,
                "commandReceipt": compact_command_receipt(receipt),
                "number": pr.get("number"),
                "title": coerce_text(pr.get("title")),
                "url": coerce_text(pr.get("url")),
                "state": coerce_text(pr.get("state")),
                "headRefName": branch,
            }
    return {"available": False, "commandReceipt": compact_command_receipt(receipt)}


def execute_github_sandbox_create_branch(contract: dict[str, Any]) -> dict[str, Any]:
    full_name = normalize_repo_target(contract.get("target"))
    details = as_dict(contract.get("actionDetails"))
    branch = normalize_branch_name(details.get("branchName"))
    base = normalize_branch_name(details.get("baseBranch") or "main")
    repo = github_repo_receipt(full_name)
    if not repo.get("available"):
        return {"status": "blocked_missing_sandbox_repo", "summary": "Sandbox repository is missing; branch creation is blocked.", "repo": repo, "commandReceipts": [repo.get("commandReceipt")]}
    existing = github_branch_receipt(full_name, branch)
    if existing.get("available"):
        return {"status": "already_exists", "summary": f"Sandbox branch already exists: {branch}.", "repo": repo, "branch": existing, "commandReceipts": [existing.get("commandReceipt")]}
    base_ref = github_branch_receipt(full_name, base)
    if not base_ref.get("available"):
        return {"status": "blocked_missing_base_branch", "summary": f"Base branch {base} is missing; branch creation is blocked.", "repo": repo, "baseBranch": base_ref, "commandReceipts": [base_ref.get("commandReceipt")]}
    create = run_gh(["api", "--method", "POST", f"repos/{full_name}/git/refs", "-f", f"ref=refs/heads/{branch}", "-f", f"sha={base_ref.get('sha')}"], timeout_seconds=90)
    branch_receipt = github_branch_receipt(full_name, branch)
    status = "executed" if branch_receipt.get("available") else "failed"
    return {
        "status": status,
        "summary": f"Sandbox branch creation {status}: {branch} sha={branch_receipt.get('sha') or 'missing'}.",
        "repo": repo,
        "branch": branch_receipt,
        "baseBranch": base_ref,
        "commandReceipts": [compact_command_receipt(create), branch_receipt.get("commandReceipt")],
    }


def execute_github_sandbox_create_or_update_file(workspace: Path, contract: dict[str, Any]) -> dict[str, Any]:
    full_name = normalize_repo_target(contract.get("target"))
    details = as_dict(contract.get("actionDetails"))
    branch = normalize_branch_name(details.get("branchName"))
    path = normalize_repo_path(details.get("filePath"))
    content = read_action_input(workspace, details)
    repo = github_repo_receipt(full_name)
    branch_receipt = github_branch_receipt(full_name, branch)
    if not content:
        return {"status": "blocked_missing_file_content", "summary": "Sandbox file content input is missing; file mutation is blocked.", "repo": repo, "branch": branch_receipt, "commandReceipts": [repo.get("commandReceipt"), branch_receipt.get("commandReceipt")]}
    if not repo.get("available"):
        return {"status": "blocked_missing_sandbox_repo", "summary": "Sandbox repository is missing; file mutation is blocked.", "repo": repo, "commandReceipts": [repo.get("commandReceipt")]}
    if not branch_receipt.get("available"):
        return {"status": "blocked_missing_sandbox_branch", "summary": f"Sandbox branch {branch} is missing; file mutation is blocked.", "repo": repo, "branch": branch_receipt, "commandReceipts": [branch_receipt.get("commandReceipt")]}
    existing = run_gh(["api", f"repos/{full_name}/contents/{path}?ref={branch}"], timeout_seconds=45)
    existing_parsed = as_dict(existing.get("parsedJson"))
    put_args = [
        "api",
        "--method",
        "PUT",
        f"repos/{full_name}/contents/{path}",
        "-f",
        f"message=P18-002f sandbox proof update {path}",
        "-f",
        f"content={base64.b64encode(content.encode('utf-8')).decode('ascii')}",
        "-f",
        f"branch={branch}",
    ]
    if existing.get("ok") and coerce_text(existing_parsed.get("sha")):
        put_args.extend(["-f", f"sha={existing_parsed.get('sha')}"])
    put = run_gh(put_args, timeout_seconds=120)
    parsed = as_dict(put.get("parsedJson"))
    commit = as_dict(parsed.get("commit"))
    file_info = as_dict(parsed.get("content"))
    file_receipt = {
        "available": bool(put.get("ok") and commit.get("sha")),
        "path": path,
        "branch": branch,
        "contentHash": content_hash(content),
        "contentChars": len(content),
        "commitSha": coerce_text(commit.get("sha")),
        "commitUrl": coerce_text(commit.get("html_url")),
        "url": coerce_text(file_info.get("html_url")),
        "operation": "updated" if existing.get("ok") and coerce_text(existing_parsed.get("sha")) else "created",
    }
    status = "executed" if file_receipt.get("available") else "failed"
    return {
        "status": status,
        "summary": f"Sandbox file {file_receipt.get('operation')} {status}: {path} commit={file_receipt.get('commitSha') or 'missing'}.",
        "repo": repo,
        "branch": branch_receipt,
        "file": file_receipt,
        "commandReceipts": [compact_command_receipt(existing), compact_command_receipt(put)],
    }


def execute_github_sandbox_open_pr(contract: dict[str, Any]) -> dict[str, Any]:
    full_name = normalize_repo_target(contract.get("target"))
    details = as_dict(contract.get("actionDetails"))
    branch = normalize_branch_name(details.get("branchName"))
    base = normalize_branch_name(details.get("baseBranch") or "main")
    repo = github_repo_receipt(full_name)
    branch_receipt = github_branch_receipt(full_name, branch)
    if not repo.get("available"):
        return {"status": "blocked_missing_sandbox_repo", "summary": "Sandbox repository is missing; PR creation is blocked.", "repo": repo, "commandReceipts": [repo.get("commandReceipt")]}
    if not branch_receipt.get("available"):
        return {"status": "blocked_missing_sandbox_branch", "summary": f"Sandbox branch {branch} is missing; PR creation is blocked.", "repo": repo, "branch": branch_receipt, "commandReceipts": [branch_receipt.get("commandReceipt")]}
    existing = existing_pr_for_branch(full_name, branch)
    if existing.get("available"):
        return {"status": "already_exists", "summary": f"Sandbox PR already exists: {existing.get('url')}.", "repo": repo, "branch": branch_receipt, "pr": existing, "commandReceipts": [existing.get("commandReceipt")]}
    create = run_gh(["api", "--method", "POST", f"repos/{full_name}/pulls", "-f", f"title={details.get('title')}", "-f", f"head={branch}", "-f", f"base={base}", "-f", f"body={details.get('body')}"], timeout_seconds=90)
    parsed = as_dict(create.get("parsedJson"))
    pr = {
        "available": bool(create.get("ok") and parsed.get("html_url")),
        "number": parsed.get("number"),
        "title": coerce_text(parsed.get("title")) or coerce_text(details.get("title")),
        "url": coerce_text(parsed.get("html_url")),
        "state": coerce_text(parsed.get("state")),
        "headRefName": branch,
        "baseRefName": base,
    }
    status = "executed" if pr.get("available") else "failed"
    return {"status": status, "summary": f"Sandbox PR creation {status}: {pr.get('url') or compact_text(create.get('stderrPreview'), 180)}.", "repo": repo, "branch": branch_receipt, "pr": pr, "commandReceipts": [compact_command_receipt(create)]}


def execute_github_sandbox_comment(contract: dict[str, Any]) -> dict[str, Any]:
    full_name = normalize_repo_target(contract.get("target"))
    details = as_dict(contract.get("actionDetails"))
    issue_number = coerce_text(details.get("issueNumber") or details.get("prNumber"))
    body = coerce_text(details.get("body"))
    repo = github_repo_receipt(full_name)
    if not repo.get("available"):
        return {"status": "blocked_missing_sandbox_repo", "summary": "Sandbox repository is missing; comment is blocked.", "repo": repo, "commandReceipts": [repo.get("commandReceipt")]}
    create = run_gh(["api", "--method", "POST", f"repos/{full_name}/issues/{issue_number}/comments", "-f", f"body={body}"], timeout_seconds=90)
    parsed = as_dict(create.get("parsedJson"))
    comment = {
        "available": bool(create.get("ok") and parsed.get("html_url")),
        "id": parsed.get("id"),
        "url": coerce_text(parsed.get("html_url")),
        "issueNumber": issue_number,
        "bodyHash": content_hash(body),
    }
    status = "executed" if comment.get("available") else "failed"
    return {"status": status, "summary": f"Sandbox comment creation {status}: {comment.get('url') or compact_text(create.get('stderrPreview'), 180)}.", "repo": repo, "comment": comment, "commandReceipts": [compact_command_receipt(create)]}


def execute_github_sandbox_close_pr(contract: dict[str, Any]) -> dict[str, Any]:
    full_name = normalize_repo_target(contract.get("target"))
    details = as_dict(contract.get("actionDetails"))
    pr_number = coerce_text(details.get("prNumber"))
    repo = github_repo_receipt(full_name)
    if not repo.get("available"):
        return {"status": "blocked_missing_sandbox_repo", "summary": "Sandbox repository is missing; PR close compensation is blocked.", "repo": repo, "commandReceipts": [repo.get("commandReceipt")]}
    close = run_gh(["api", "--method", "PATCH", f"repos/{full_name}/pulls/{pr_number}", "-f", "state=closed"], timeout_seconds=90)
    parsed = as_dict(close.get("parsedJson"))
    pr = {
        "available": bool(close.get("ok") and parsed.get("html_url")),
        "number": parsed.get("number") or pr_number,
        "title": coerce_text(parsed.get("title")),
        "url": coerce_text(parsed.get("html_url")),
        "state": coerce_text(parsed.get("state")),
    }
    status = "executed" if pr.get("available") and coerce_text(pr.get("state")).lower() == "closed" else "failed"
    return {"status": status, "summary": f"Sandbox PR close compensation {status}: {pr.get('url') or compact_text(close.get('stderrPreview'), 180)}.", "repo": repo, "pr": pr, "rollback": {"kind": "close_pr_compensation", "status": status, "prNumber": pr.get("number"), "url": pr.get("url")}, "commandReceipts": [compact_command_receipt(close)]}


def execute_create_private_repo(contract: dict[str, Any]) -> dict[str, Any]:
    full_name = normalize_repo_target(contract.get("target"))
    existing = github_repo_receipt(full_name)
    if existing.get("available"):
        return {
            "status": "already_exists",
            "summary": f"Sandbox repository already exists: {existing.get('url')}.",
            "repo": existing,
            "commandReceipts": [existing.get("commandReceipt")],
        }
    create = run_gh(
        [
            "repo",
            "create",
            SANDBOX_REPO_NAME,
            "--private",
            "--description",
            "ME-ANNA sandbox repository for approved P18-002 action proof.",
            "--disable-wiki",
            "--add-readme",
        ],
        timeout_seconds=120,
    )
    repo = github_repo_receipt(full_name)
    status = "executed" if repo.get("available") else "failed"
    return {
        "status": status,
        "summary": f"Sandbox repository creation {status}: {repo.get('url') or compact_text(create.get('stderrPreview'), 180)}.",
        "repo": repo,
        "commandReceipts": [compact_command_receipt(create), repo.get("commandReceipt")],
    }


def execute_create_issue(contract: dict[str, Any]) -> dict[str, Any]:
    full_name = normalize_repo_target(contract.get("target"))
    repo = github_repo_receipt(full_name)
    if not repo.get("available"):
        return {
            "status": "blocked_missing_sandbox_repo",
            "summary": "Sandbox repository is missing; issue creation is blocked.",
            "repo": repo,
            "commandReceipts": [repo.get("commandReceipt")],
        }
    title = "P18-002 sandbox proof"
    body = (
        "This issue was created by ME-ANNA's P18-002 external_action_surface proof.\n\n"
        "Scope: sandbox-only, approval-gated, receipt-recorded. No production repository was mutated."
    )
    existing = existing_issue_receipt(full_name, title)
    if existing.get("available"):
        return {
            "status": "already_exists",
            "summary": f"Sandbox proof issue already exists: {existing.get('url')}.",
            "repo": repo,
            "issue": existing,
            "commandReceipts": [existing.get("commandReceipt")],
        }
    create = run_gh(["issue", "create", "--repo", full_name, "--title", title, "--body", body], timeout_seconds=90)
    url = coerce_text(create.get("stdoutPreview")).splitlines()[0] if create.get("ok") and coerce_text(create.get("stdoutPreview")) else ""
    number = ""
    if url.rstrip("/").split("/")[-1].isdigit():
        number = url.rstrip("/").split("/")[-1]
    view: dict[str, Any] = {}
    if number:
        view_receipt = run_gh(["issue", "view", number, "--repo", full_name, "--json", "number,title,url,state"], timeout_seconds=45)
        view = as_dict(view_receipt.get("parsedJson"))
        command_receipts = [compact_command_receipt(create), compact_command_receipt(view_receipt)]
    else:
        command_receipts = [compact_command_receipt(create)]
    issue = {
        "available": bool(create.get("ok") and (url or view)),
        "number": view.get("number") or number,
        "title": coerce_text(view.get("title")) or title,
        "url": coerce_text(view.get("url")) or url,
        "state": coerce_text(view.get("state")),
    }
    status = "executed" if issue.get("available") else "failed"
    return {"status": status, "summary": f"Sandbox issue creation {status}: {issue.get('url') or compact_text(create.get('stderrPreview'), 180)}.", "repo": repo, "issue": issue, "commandReceipts": command_receipts}


def record_outcome(workspace: Path, contract: dict[str, Any]) -> None:
    receipt = as_dict(contract.get("executionReceipt"))
    result_status = coerce_text(contract.get("outcomeStatus"))
    summary = coerce_text(receipt.get("summary")) or coerce_text(contract.get("summary"))
    outcome = {
        "kind": "me_anna_outcome_awareness_record_v1",
        "outcomeId": "outcome_" + stable_hash({"actionId": contract.get("actionId"), "status": result_status})[:16],
        "createdAt": now_iso(),
        "turnId": "",
        "sessionKey": "",
        "sourceRef": f"external_action:{contract.get('actionId')}",
        "promptSummary": coerce_text(contract.get("intendedEffect")),
        "outcomeClass": "external_action_execution",
        "resultStatus": result_status,
        "awarenessStatus": "controller_recorded",
        "introspectionStatus": "known_to_controller_and_openable_as_evidence",
        "openedSurfaceIds": ["external_action_surface"],
        "validationStatus": "not_turn_validation",
        "externalVerificationStatus": "",
        "writeResults": [],
        "deliveryReceipt": {},
        "evidenceRefs": [
            ref
            for ref in [
                f"external_action:{contract.get('actionId')}",
                coerce_text(as_dict(receipt.get("repo")).get("url")),
                coerce_text(as_dict(receipt.get("issue")).get("url")),
                coerce_text(as_dict(receipt.get("branch")).get("ref")),
                coerce_text(as_dict(receipt.get("file")).get("commitUrl")),
                coerce_text(as_dict(receipt.get("pr")).get("url")),
                coerce_text(as_dict(receipt.get("comment")).get("url")),
            ]
            if ref
        ],
        "summary": summary,
        "authorityBoundary": "Outcome awareness records what happened after the external action; it does not widen future action authority.",
        "futureHooks": {
            "proposalCompilerSeed": True,
            "evaluationPlanSeed": True,
            "cfcFeatureSeed": True,
            "imaginariumInputEligible": True,
            "dreamerWorldModelTupleSeed": True,
            "activatedNow": False,
        },
    }
    me_anna_outcome_awareness.record_outcome(workspace, outcome)


def execute_contract(workspace: Path, action_id: str) -> dict[str, Any]:
    workspace = Path(workspace)
    state = load_state(workspace)
    contracts = as_dict(state.get("contractsById"))
    contract = normalize_contract(as_dict(contracts.get(action_id)))
    if not contract:
        return {"status": "blocked_missing_contract", "actionId": action_id}
    if contract.get("outcomeStatus", "").startswith("blocked_"):
        persist_contract(workspace, contract, event_type="external_action_blocked")
        return contract
    if coerce_text(contract.get("approvalState")) not in APPROVED_STATES:
        contract["outcomeStatus"] = "blocked_requires_operator_approval"
        contract["blockedReason"] = "External action lacks explicit operator approval for this exact mutation."
        return persist_contract(workspace, contract, event_type="external_action_blocked")
    if not coerce_text(contract.get("p18DecisionRef")):
        contract["outcomeStatus"] = "blocked_missing_p18_decision_ref"
        contract["blockedReason"] = "External action lacks a P18 decision/preflight reference."
        return persist_contract(workspace, contract, event_type="external_action_blocked")
    if coerce_text(contract.get("actionKind")) == "create_private_repo":
        receipt = execute_create_private_repo(contract)
    elif coerce_text(contract.get("actionKind")) == "create_issue":
        receipt = execute_create_issue(contract)
    elif coerce_text(contract.get("actionKind")) == "github_sandbox_create_branch":
        receipt = execute_github_sandbox_create_branch(contract)
    elif coerce_text(contract.get("actionKind")) == "github_sandbox_create_or_update_file":
        receipt = execute_github_sandbox_create_or_update_file(workspace, contract)
    elif coerce_text(contract.get("actionKind")) == "github_sandbox_open_pr":
        receipt = execute_github_sandbox_open_pr(contract)
    elif coerce_text(contract.get("actionKind")) == "github_sandbox_comment":
        receipt = execute_github_sandbox_comment(contract)
    elif coerce_text(contract.get("actionKind")) == "github_sandbox_close_pr":
        receipt = execute_github_sandbox_close_pr(contract)
    else:
        receipt = {"status": "blocked_not_allowlisted", "summary": "Action is not allowlisted."}
    contract["executionReceipt"] = receipt
    contract["outcomeStatus"] = coerce_text(receipt.get("status")) or "failed"
    contract["updatedAt"] = now_iso()
    contract["summary"] = compact_text(receipt.get("summary") or contract.get("summary"), 520)
    saved = persist_contract(workspace, contract, event_type="external_action_executed")
    record_outcome(workspace, saved)
    return saved


def latest_contract(state: dict[str, Any]) -> dict[str, Any]:
    latest_id = coerce_text(state.get("latestActionId"))
    if latest_id:
        return as_dict(as_dict(state.get("contractsById")).get(latest_id))
    recent = as_list(state.get("recentContracts"))
    return as_dict(recent[0]) if recent else {}


def fact(fact_id: str, fact_kind: str, text: str, contract: dict[str, Any], *, confidence: float = 0.9) -> dict[str, Any]:
    return {
        "factId": fact_id,
        "factKind": fact_kind,
        "sourceRole": "controller",
        "sourceSurface": "external_action_surface",
        "sourceRef": f"{ACTION_STATE_REL}#{coerce_text(contract.get('actionId'))}",
        "text": compact_text(text, 520),
        "freshnessClass": "fresh" if contract else "missing",
        "confidence": confidence,
        "answerAllowed": True,
    }


def primary_receipt_ref(contract: dict[str, Any]) -> str:
    receipt = as_dict(contract.get("executionReceipt"))
    for key, field in (
        ("pr", "url"),
        ("comment", "url"),
        ("file", "commitUrl"),
        ("file", "url"),
        ("issue", "url"),
        ("repo", "url"),
        ("branch", "ref"),
    ):
        value = coerce_text(as_dict(receipt.get(key)).get(field))
        if value:
            return value
    return coerce_text(contract.get("actionId"))


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    base = base_deck if isinstance(base_deck, dict) else {}
    workspace = resolve_workspace(as_dict(base.get("sourceCatalog")).get("workspace") or base.get("workspaceRoot") or base.get("workspace"))
    state = load_state(workspace)
    contract = latest_contract(state)
    facts: list[dict[str, Any]] = []
    if contract:
        recent = [
            item
            for item in as_list(state.get("recentContracts"))
            if isinstance(item, dict)
        ][:7]
        recent_summary = "; ".join(
            compact_text(
                f"{item.get('actionKind')} status={item.get('outcomeStatus')} ref={primary_receipt_ref(item)}",
                180,
            )
            for item in recent
        )
        facts.extend(
            [
                fact("external_action:latest_contract", "external_action_latest", coerce_text(contract.get("summary")), contract),
                fact("external_action:recent_actions", "external_action_recent_actions", recent_summary, contract),
                fact("external_action:approval_state", "external_action_approval", f"approvalState={contract.get('approvalState')} requiredAuthority={contract.get('requiredAuthority')}.", contract),
                fact("external_action:outcome_status", "external_action_outcome", f"outcomeStatus={contract.get('outcomeStatus')} blockedReason={contract.get('blockedReason') or 'none'}.", contract),
                fact("external_action:sandbox_policy", "external_action_sandbox_policy", f"Allowed repo={SANDBOX_REPO_NAME}; allowed actions={', '.join(sorted(ALLOWED_ACTION_KINDS))}. {FORBIDDEN_SCOPE_SUMMARY}", contract, confidence=1.0),
                fact("external_action:rollback_boundary", "external_action_rollback_boundary", coerce_text(contract.get("rollbackPlan")), contract, confidence=1.0),
            ]
        )
        receipt = as_dict(contract.get("executionReceipt"))
        repo = as_dict(receipt.get("repo"))
        issue = as_dict(receipt.get("issue"))
        branch = as_dict(receipt.get("branch"))
        file_info = as_dict(receipt.get("file"))
        pr = as_dict(receipt.get("pr"))
        comment = as_dict(receipt.get("comment"))
        rollback = as_dict(receipt.get("rollback"))
        if repo.get("url"):
            facts.append(fact("external_action:repo_receipt", "external_action_repo_receipt", f"Sandbox repo receipt: {repo.get('nameWithOwner') or repo.get('name')} url={repo.get('url')} private={repo.get('private')}.", contract))
        if issue.get("url"):
            facts.append(fact("external_action:issue_receipt", "external_action_issue_receipt", f"Sandbox issue receipt: #{issue.get('number')} {issue.get('title')} url={issue.get('url')} state={issue.get('state')}.", contract))
        if branch.get("ref") or branch.get("sha"):
            facts.append(fact("external_action:branch_receipt", "external_action_branch_receipt", f"Sandbox branch receipt: {branch.get('ref') or branch.get('name')} sha={branch.get('sha') or 'missing'}.", contract))
        if file_info.get("commitSha") or file_info.get("url"):
            facts.append(fact("external_action:file_receipt", "external_action_file_receipt", f"Sandbox file receipt: {file_info.get('operation')} {file_info.get('path')} on {file_info.get('branch')} commit={file_info.get('commitSha') or 'missing'} url={file_info.get('url') or file_info.get('commitUrl')}.", contract))
        if pr.get("url"):
            facts.append(fact("external_action:pr_receipt", "external_action_pr_receipt", f"Sandbox PR receipt: #{pr.get('number')} {pr.get('title')} url={pr.get('url')} state={pr.get('state')}.", contract))
        if comment.get("url"):
            facts.append(fact("external_action:comment_receipt", "external_action_comment_receipt", f"Sandbox comment receipt: issue/PR #{comment.get('issueNumber')} url={comment.get('url')} bodyHash={comment.get('bodyHash')}.", contract))
        if rollback.get("kind"):
            facts.append(fact("external_action:rollback_receipt", "external_action_rollback_receipt", f"Sandbox rollback/compensation receipt: {rollback.get('kind')} status={rollback.get('status')} url={rollback.get('url') or 'none'}.", contract))
    else:
        facts.append(
            {
                "factId": "external_action:limitation",
                "factKind": "surface_limitation",
                "sourceRole": "controller",
                "sourceSurface": "external_action_surface",
                "sourceRef": str(ACTION_STATE_REL),
                "text": "No external action contract is available yet.",
                "freshnessClass": "missing",
                "confidence": 1.0,
                "answerAllowed": True,
            }
        )
    payload = {
        "surfaceId": "external_action_surface",
        "available": bool(contract),
        "freshnessClass": "fresh" if contract else "missing",
        "sourceStateRefs": [str(ACTION_STATE_REL), str(ACTION_EVENTS_REL)],
        "summary": compact_text(state.get("summary") or (facts[0].get("text") if facts else ""), 620),
        "facts": facts,
        "omittedRefs": ["external_action:contractsById[*].commandReceipts", "external_action:events_jsonl"] if contract else [],
        "claimBoundary": "external_action_surface is approval-gated evidence; it cannot speak, approve itself, or widen action authority.",
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def add_action_detail_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--branch-name", default="")
    parser.add_argument("--base-branch", default="")
    parser.add_argument("--file-path", default="")
    parser.add_argument("--file-content", default="")
    parser.add_argument("--file-content-file", default="")
    parser.add_argument("--title", default="")
    parser.add_argument("--body", default="")
    parser.add_argument("--issue-number", default="")
    parser.add_argument("--pr-number", default="")
    parser.add_argument("--comment-target", default="")


def action_details_from_args(args: argparse.Namespace) -> dict[str, Any]:
    details: dict[str, Any] = {}
    for attr, key in (
        ("branch_name", "branchName"),
        ("base_branch", "baseBranch"),
        ("file_path", "filePath"),
        ("title", "title"),
        ("body", "body"),
        ("issue_number", "issueNumber"),
        ("pr_number", "prNumber"),
        ("comment_target", "commentTarget"),
    ):
        value = coerce_text(getattr(args, attr, ""))
        if value:
            details[key] = value
    content_file = coerce_text(getattr(args, "file_content_file", ""))
    if content_file:
        try:
            details["fileContent"] = Path(content_file).read_text(encoding="utf-8-sig")
        except Exception as exc:
            details["fileContent"] = ""
            details["fileContentReadError"] = compact_text(str(exc), 300)
    elif coerce_text(getattr(args, "file_content", "")):
        details["fileContent"] = coerce_text(getattr(args, "file_content", ""))
    return details


def main() -> int:
    parser = argparse.ArgumentParser(description="ME-ANNA P18 external action contract helper")
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create")
    create.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    create.add_argument("--action-kind", required=True, choices=sorted(ALLOWED_ACTION_KINDS))
    create.add_argument("--target", default=SANDBOX_REPO_NAME)
    create.add_argument("--intended-effect", default="")
    create.add_argument("--approval-state", default="approval_required")
    create.add_argument("--operator-approval-ref", default="")
    create.add_argument("--p18-decision-ref", default="")
    create.add_argument("--source-ref", default="")
    add_action_detail_args(create)
    execute = sub.add_parser("execute")
    execute.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    execute.add_argument("--action-id", required=True)
    both = sub.add_parser("create-and-execute")
    both.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    both.add_argument("--action-kind", required=True, choices=sorted(ALLOWED_ACTION_KINDS))
    both.add_argument("--target", default=SANDBOX_REPO_NAME)
    both.add_argument("--intended-effect", default="")
    both.add_argument("--approval-state", default="operator_approved")
    both.add_argument("--operator-approval-ref", default="")
    both.add_argument("--p18-decision-ref", default="p18-002:operator_approved_sandbox_action")
    both.add_argument("--source-ref", default="")
    add_action_detail_args(both)
    surface = sub.add_parser("surface")
    surface.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    args = parser.parse_args()
    workspace = resolve_workspace(getattr(args, "workspace", ""))
    if args.command == "create":
        result = create_contract(
            workspace,
            action_kind=args.action_kind,
            target=args.target,
            intended_effect=args.intended_effect,
            action_details=action_details_from_args(args),
            approval_state=args.approval_state,
            operator_approval_ref=args.operator_approval_ref,
            p18_decision_ref=args.p18_decision_ref,
            source_ref=args.source_ref,
        )
    elif args.command == "execute":
        result = execute_contract(workspace, args.action_id)
    elif args.command == "create-and-execute":
        contract = create_contract(
            workspace,
            action_kind=args.action_kind,
            target=args.target,
            intended_effect=args.intended_effect,
            action_details=action_details_from_args(args),
            approval_state=args.approval_state,
            operator_approval_ref=args.operator_approval_ref,
            p18_decision_ref=args.p18_decision_ref,
            source_ref=args.source_ref,
        )
        result = execute_contract(workspace, coerce_text(contract.get("actionId")))
    else:
        result = surface_payload({"sourceCatalog": {"workspace": str(workspace)}})
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if coerce_text(result.get("outcomeStatus") or result.get("status")) not in {"failed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
