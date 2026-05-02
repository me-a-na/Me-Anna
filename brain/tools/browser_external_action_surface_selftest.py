#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import tempfile
from typing import Any

import me_anna_browser_surface as browser
import me_anna_external_action_contract as actions
import me_anna_organ_surface_catalog as catalog
import me_anna_surface_opening as surfaces


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def build_workspace() -> pathlib.Path:
    tmp_root = pathlib.Path(os.environ.get("OPENCLAW_TEST_TMPDIR", r"C:\tmp"))
    tmp_root.mkdir(parents=True, exist_ok=True)
    return pathlib.Path(tempfile.mkdtemp(prefix="p18-browser-action-", dir=str(tmp_root)))


def fake_browser_command(args: list[str], *, profile: str = "me-anna", timeout_seconds: int = 45) -> dict[str, Any]:
    command_name = args[0] if args else ""
    if profile == "user":
        return {"ok": False, "blocked": True, "commandName": command_name, "exitCode": None, "stdoutPreview": "", "stderrPreview": "forbidden user profile", "parsedJson": {}}
    if command_name == "status":
        return {"ok": True, "blocked": False, "commandName": "status", "exitCode": 0, "stdoutPreview": "{}", "stderrPreview": "", "parsedJson": {"driver": "openclaw", "transport": "cdp", "running": True, "cdpReady": True, "cdpPort": 18802}}
    if command_name == "tabs":
        return {"ok": True, "blocked": False, "commandName": "tabs", "exitCode": 0, "stdoutPreview": "[]", "stderrPreview": "", "parsedJson": [{"id": "tab-1", "title": "Example Domain", "url": "https://example.com/", "active": True}]}
    if command_name == "snapshot":
        return {"ok": True, "blocked": False, "commandName": "snapshot", "exitCode": 0, "stdoutPreview": "Example Domain snapshot raw text that must stay in an artifact ref.", "stderrPreview": "", "parsedJson": {}}
    if command_name == "screenshot":
        return {"ok": True, "blocked": False, "commandName": "screenshot", "exitCode": 0, "stdoutPreview": "browser-artifacts/screenshot.png", "stderrPreview": "", "parsedJson": {}}
    return {"ok": True, "blocked": False, "commandName": command_name, "exitCode": 0, "stdoutPreview": "", "stderrPreview": "", "parsedJson": {}}


def exercise_browser_surface(workspace: pathlib.Path, failures: list[str]) -> None:
    original = browser.openclaw_browser_command
    browser.openclaw_browser_command = fake_browser_command
    try:
        base = {
            "turnId": "turn-p18-browser",
            "threadId": "agent:main:telegram:direct:test",
            "prompt": "inspect https://example.com/ with browser",
            "sourceCatalog": {"workspace": str(workspace)},
        }
        plan = {
            "requestId": "p18-browser-request",
            "surfaceOpenRequestExplicit": True,
            "surfaceOpenRequest": {"surfaceIds": ["browser_surface"]},
        }
        request = surfaces.build_surface_open_request(plan, base_deck=base)
        selected = surfaces.open_selected_surfaces(base, request)
        payload = (selected.get("openedSurfaces", {}).get("browser_surface") or {}).get("browserSurface", {})
        require(selected.get("openedSurfaceIds") == ["browser_surface"], "browser_surface must open through surface_opening", failures)
        require(payload.get("surfaceId") == "browser_surface", "browser payload must carry surfaceId", failures)
        fact_ids = {fact.get("factId") for fact in payload.get("facts", []) if isinstance(fact, dict)}
        require({"browser:profile", "browser:status", "browser:active_page", "browser:snapshot"}.issubset(fact_ids), f"browser facts missing: {fact_ids}", failures)
        text = json.dumps(payload, ensure_ascii=True, sort_keys=True)
        require("Example Domain snapshot raw text" not in text, "raw snapshot text must not enter browser_surface payload", failures)
        require("browser-artifacts" in text, "snapshot artifact ref must be exposed compactly", failures)
        require("user" not in request.get("browserOpenRequest", {}).get("profile", "me-anna"), "browser request must not default to built-in user profile", failures)

        required = surfaces.required_surface_ids_for_decision({"requiredSurfaceClass": "browser_state"})
        require("browser_surface" in required, "browser_state requiredSurfaceClass must require browser_surface", failures)
    finally:
        browser.openclaw_browser_command = original


def fake_gh_factory() -> tuple[dict[str, Any], Any]:
    state = {"repo_created": False, "issue_created": False, "branches": {"main": "base-sha"}, "files": {}, "prs": {}, "comments": []}

    def fake_run_gh(args: list[str], *, timeout_seconds: int = 90) -> dict[str, Any]:
        if args[:2] == ["api", "user"]:
            return {"ok": True, "command": ["gh", *args], "exitCode": 0, "stdoutPreview": "ceausexu\n", "stderrPreview": "", "parsedJson": {}}
        if args[:2] == ["repo", "view"]:
            if not state["repo_created"]:
                return {"ok": False, "command": ["gh", *args], "exitCode": 1, "stdoutPreview": "", "stderrPreview": "not found", "parsedJson": {}}
            return {
                "ok": True,
                "command": ["gh", *args],
                "exitCode": 0,
                "stdoutPreview": '{"id":"repo-id","name":"me-anna-sandbox","nameWithOwner":"ceausexu/me-anna-sandbox","url":"https://github.com/ceausexu/me-anna-sandbox","isPrivate":true}',
                "stderrPreview": "",
                "parsedJson": {"id": "repo-id", "name": "me-anna-sandbox", "nameWithOwner": "ceausexu/me-anna-sandbox", "url": "https://github.com/ceausexu/me-anna-sandbox", "isPrivate": True},
            }
        if args[:2] == ["repo", "create"]:
            state["repo_created"] = True
            return {"ok": True, "command": ["gh", *args], "exitCode": 0, "stdoutPreview": "https://github.com/ceausexu/me-anna-sandbox\n", "stderrPreview": "", "parsedJson": {}}
        if args[:2] == ["issue", "list"]:
            payload = [{"number": 1, "title": "P18-002 sandbox proof", "url": "https://github.com/ceausexu/me-anna-sandbox/issues/1", "state": "OPEN"}] if state["issue_created"] else []
            return {"ok": True, "command": ["gh", *args], "exitCode": 0, "stdoutPreview": json.dumps(payload), "stderrPreview": "", "parsedJson": payload}
        if args[:2] == ["issue", "create"]:
            state["issue_created"] = True
            return {"ok": True, "command": ["gh", *args], "exitCode": 0, "stdoutPreview": "https://github.com/ceausexu/me-anna-sandbox/issues/1\n", "stderrPreview": "", "parsedJson": {}}
        if args[:2] == ["issue", "view"]:
            return {
                "ok": True,
                "command": ["gh", *args],
                "exitCode": 0,
                "stdoutPreview": '{"number":1,"title":"P18-002 sandbox proof","url":"https://github.com/ceausexu/me-anna-sandbox/issues/1","state":"OPEN"}',
                "stderrPreview": "",
                "parsedJson": {"number": 1, "title": "P18-002 sandbox proof", "url": "https://github.com/ceausexu/me-anna-sandbox/issues/1", "state": "OPEN"},
            }
        if args and args[0] == "api":
            endpoint = args[1] if len(args) > 1 and not args[1].startswith("-") else ""
            method = "GET"
            if "--method" in args:
                method = args[args.index("--method") + 1]
                endpoint = args[args.index("--method") + 2]
            if endpoint.startswith("repos/ceausexu/me-anna-sandbox/git/ref/heads/"):
                branch = endpoint.split("/git/ref/heads/", 1)[1]
                sha = state["branches"].get(branch)
                if not sha:
                    return {"ok": False, "command": ["gh", *args], "exitCode": 1, "stdoutPreview": "", "stderrPreview": "not found", "parsedJson": {}}
                payload = {"ref": f"refs/heads/{branch}", "url": f"https://api.github.com/repos/ceausexu/me-anna-sandbox/git/refs/heads/{branch}", "object": {"sha": sha}}
                return {"ok": True, "command": ["gh", *args], "exitCode": 0, "stdoutPreview": json.dumps(payload), "stderrPreview": "", "parsedJson": payload}
            if method == "POST" and endpoint == "repos/ceausexu/me-anna-sandbox/git/refs":
                ref_arg = next((part[4:] for part in args if isinstance(part, str) and part.startswith("ref=")), "refs/heads/p18-002f/proof")
                sha_arg = next((part[4:] for part in args if isinstance(part, str) and part.startswith("sha=")), "base-sha")
                branch = ref_arg.replace("refs/heads/", "")
                state["branches"][branch] = f"{sha_arg}-branch"
                payload = {"ref": ref_arg, "url": f"https://api.github.com/repos/ceausexu/me-anna-sandbox/git/refs/heads/{branch}", "object": {"sha": state["branches"][branch]}}
                return {"ok": True, "command": ["gh", *args], "exitCode": 0, "stdoutPreview": json.dumps(payload), "stderrPreview": "", "parsedJson": payload}
            if endpoint.startswith("repos/ceausexu/me-anna-sandbox/contents/") and method == "GET":
                raw_path = endpoint.split("/contents/", 1)[1].split("?ref=", 1)[0]
                entry = state["files"].get(raw_path)
                if not entry:
                    return {"ok": False, "command": ["gh", *args], "exitCode": 1, "stdoutPreview": "", "stderrPreview": "not found", "parsedJson": {}}
                payload = {"sha": entry["sha"], "html_url": entry["url"]}
                return {"ok": True, "command": ["gh", *args], "exitCode": 0, "stdoutPreview": json.dumps(payload), "stderrPreview": "", "parsedJson": payload}
            if endpoint.startswith("repos/ceausexu/me-anna-sandbox/contents/") and method == "PUT":
                raw_path = endpoint.split("/contents/", 1)[1]
                sha = f"commit-{len(state['files']) + 1}"
                state["files"][raw_path] = {"sha": f"blob-{len(state['files']) + 1}", "url": f"https://github.com/ceausexu/me-anna-sandbox/blob/p18-002f/proof/{raw_path}", "commit": sha}
                payload = {"content": {"html_url": state["files"][raw_path]["url"]}, "commit": {"sha": sha, "html_url": f"https://github.com/ceausexu/me-anna-sandbox/commit/{sha}"}}
                return {"ok": True, "command": ["gh", *args], "exitCode": 0, "stdoutPreview": json.dumps(payload), "stderrPreview": "", "parsedJson": payload}
            if method == "POST" and endpoint == "repos/ceausexu/me-anna-sandbox/pulls":
                number = len(state["prs"]) + 1
                state["prs"][number] = {"number": number, "title": "P18-002f sandbox code action proof", "url": f"https://github.com/ceausexu/me-anna-sandbox/pull/{number}", "state": "open", "headRefName": "p18-002f/proof"}
                payload = {"number": number, "title": state["prs"][number]["title"], "html_url": state["prs"][number]["url"], "state": "open"}
                return {"ok": True, "command": ["gh", *args], "exitCode": 0, "stdoutPreview": json.dumps(payload), "stderrPreview": "", "parsedJson": payload}
            if method == "POST" and endpoint.startswith("repos/ceausexu/me-anna-sandbox/issues/") and endpoint.endswith("/comments"):
                issue_number = endpoint.split("/issues/", 1)[1].split("/comments", 1)[0]
                comment_id = len(state["comments"]) + 1
                payload = {"id": comment_id, "html_url": f"https://github.com/ceausexu/me-anna-sandbox/issues/{issue_number}#issuecomment-{comment_id}"}
                state["comments"].append(payload)
                return {"ok": True, "command": ["gh", *args], "exitCode": 0, "stdoutPreview": json.dumps(payload), "stderrPreview": "", "parsedJson": payload}
            if method == "PATCH" and endpoint.startswith("repos/ceausexu/me-anna-sandbox/pulls/"):
                pr_number = int(endpoint.rsplit("/", 1)[1])
                pr = state["prs"].setdefault(pr_number, {"number": pr_number, "title": "P18-002f sandbox code action proof", "url": f"https://github.com/ceausexu/me-anna-sandbox/pull/{pr_number}", "state": "open"})
                pr["state"] = "closed"
                payload = {"number": pr_number, "title": pr["title"], "html_url": pr["url"], "state": "closed"}
                return {"ok": True, "command": ["gh", *args], "exitCode": 0, "stdoutPreview": json.dumps(payload), "stderrPreview": "", "parsedJson": payload}
        if args[:2] == ["pr", "list"]:
            branch = args[args.index("--head") + 1] if "--head" in args else ""
            payload = [pr for pr in state["prs"].values() if pr.get("headRefName") == branch]
            return {"ok": True, "command": ["gh", *args], "exitCode": 0, "stdoutPreview": json.dumps(payload), "stderrPreview": "", "parsedJson": payload}
        return {"ok": False, "command": ["gh", *args], "exitCode": 1, "stdoutPreview": "", "stderrPreview": "unexpected command", "parsedJson": {}}

    return state, fake_run_gh


def exercise_external_action_surface(workspace: pathlib.Path, failures: list[str]) -> None:
    original = actions.run_gh
    _, fake_run_gh = fake_gh_factory()
    actions.run_gh = fake_run_gh
    try:
        unapproved = actions.create_contract(
            workspace,
            action_kind="create_private_repo",
            target="me-anna-sandbox",
            intended_effect="blocked unapproved proof",
            approval_state="approval_required",
            p18_decision_ref="p18-test",
            source_ref="selftest",
        )
        blocked = actions.execute_contract(workspace, unapproved["actionId"])
        require(blocked.get("outcomeStatus") == "blocked_requires_operator_approval", f"unapproved action must block, got {blocked.get('outcomeStatus')}", failures)

        non_sandbox = actions.create_contract(
            workspace,
            action_kind="create_private_repo",
            target="production-repo",
            intended_effect="must block non-sandbox target",
            approval_state="operator_approved",
            p18_decision_ref="p18-test",
            source_ref="selftest",
        )
        require(non_sandbox.get("outcomeStatus") == "blocked_sandbox_policy", "non-sandbox target must be blocked at contract creation", failures)

        forbidden_path = actions.create_contract(
            workspace,
            action_kind="github_sandbox_create_or_update_file",
            target="ceausexu/me-anna-sandbox",
            intended_effect="must block forbidden file path",
            action_details={"branchName": "p18-002f/proof", "filePath": ".github/workflows/bad.yml", "fileContent": "name: bad\n"},
            approval_state="operator_approved",
            p18_decision_ref="p18-test",
            source_ref="selftest",
        )
        require(forbidden_path.get("outcomeStatus") == "blocked_sandbox_policy", "forbidden sandbox path must be blocked", failures)

        repo_contract = actions.create_contract(
            workspace,
            action_kind="create_private_repo",
            target="me-anna-sandbox",
            intended_effect="create sandbox repo",
            approval_state="operator_approved",
            p18_decision_ref="p18-test",
            source_ref="selftest",
        )
        repo_result = actions.execute_contract(workspace, repo_contract["actionId"])
        require(repo_result.get("outcomeStatus") == "executed", f"approved repo creation should execute, got {repo_result.get('outcomeStatus')}", failures)
        require(actions.as_dict(actions.as_dict(repo_result.get("executionReceipt")).get("repo")).get("url"), "repo receipt URL missing", failures)

        issue_contract = actions.create_contract(
            workspace,
            action_kind="create_issue",
            target="me-anna-sandbox",
            intended_effect="create sandbox issue",
            approval_state="operator_approved",
            p18_decision_ref="p18-test",
            source_ref="selftest",
        )
        issue_result = actions.execute_contract(workspace, issue_contract["actionId"])
        require(issue_result.get("outcomeStatus") == "executed", f"approved issue creation should execute, got {issue_result.get('outcomeStatus')}", failures)
        require(actions.as_dict(actions.as_dict(issue_result.get("executionReceipt")).get("issue")).get("url"), "issue receipt URL missing", failures)

        branch_contract = actions.create_contract(
            workspace,
            action_kind="github_sandbox_create_branch",
            target="ceausexu/me-anna-sandbox",
            intended_effect="create sandbox branch",
            action_details={"branchName": "p18-002f/proof", "baseBranch": "main"},
            approval_state="operator_approved",
            p18_decision_ref="p18-test",
            source_ref="selftest",
        )
        branch_result = actions.execute_contract(workspace, branch_contract["actionId"])
        require(branch_result.get("outcomeStatus") == "executed", f"approved branch creation should execute, got {branch_result.get('outcomeStatus')}", failures)
        require(actions.as_dict(actions.as_dict(branch_result.get("executionReceipt")).get("branch")).get("sha"), "branch receipt SHA missing", failures)

        file_contract = actions.create_contract(
            workspace,
            action_kind="github_sandbox_create_or_update_file",
            target="ceausexu/me-anna-sandbox",
            intended_effect="create sandbox proof file",
            action_details={"branchName": "p18-002f/proof", "filePath": "proofs/p18-002f-proof.md", "fileContent": "# P18-002f proof\n\nSandbox-only file mutation proof.\n"},
            approval_state="operator_approved",
            p18_decision_ref="p18-test",
            source_ref="selftest",
        )
        file_result = actions.execute_contract(workspace, file_contract["actionId"])
        file_receipt = actions.as_dict(actions.as_dict(file_result.get("executionReceipt")).get("file"))
        require(file_result.get("outcomeStatus") == "executed", f"approved file mutation should execute, got {file_result.get('outcomeStatus')}", failures)
        require(file_receipt.get("commitSha") and file_receipt.get("contentHash"), "file receipt commit/hash missing", failures)

        pr_contract = actions.create_contract(
            workspace,
            action_kind="github_sandbox_open_pr",
            target="ceausexu/me-anna-sandbox",
            intended_effect="open sandbox proof PR",
            action_details={"branchName": "p18-002f/proof", "baseBranch": "main", "title": "P18-002f sandbox code action proof", "body": "Selftest PR body."},
            approval_state="operator_approved",
            p18_decision_ref="p18-test",
            source_ref="selftest",
        )
        pr_result = actions.execute_contract(workspace, pr_contract["actionId"])
        pr_receipt = actions.as_dict(actions.as_dict(pr_result.get("executionReceipt")).get("pr"))
        require(pr_result.get("outcomeStatus") == "executed", f"approved PR creation should execute, got {pr_result.get('outcomeStatus')}", failures)
        require(pr_receipt.get("url") and pr_receipt.get("number"), "PR receipt missing", failures)

        comment_contract = actions.create_contract(
            workspace,
            action_kind="github_sandbox_comment",
            target="ceausexu/me-anna-sandbox",
            intended_effect="comment on sandbox proof PR",
            action_details={"issueNumber": str(pr_receipt.get("number")), "body": "P18-002f selftest comment."},
            approval_state="operator_approved",
            p18_decision_ref="p18-test",
            source_ref="selftest",
        )
        comment_result = actions.execute_contract(workspace, comment_contract["actionId"])
        require(comment_result.get("outcomeStatus") == "executed", f"approved comment should execute, got {comment_result.get('outcomeStatus')}", failures)
        require(actions.as_dict(actions.as_dict(comment_result.get("executionReceipt")).get("comment")).get("url"), "comment receipt URL missing", failures)

        close_contract = actions.create_contract(
            workspace,
            action_kind="github_sandbox_close_pr",
            target="ceausexu/me-anna-sandbox",
            intended_effect="close sandbox proof PR as compensation",
            action_details={"prNumber": str(pr_receipt.get("number"))},
            approval_state="operator_approved",
            p18_decision_ref="p18-test",
            source_ref="selftest",
        )
        close_result = actions.execute_contract(workspace, close_contract["actionId"])
        require(close_result.get("outcomeStatus") == "executed", f"approved close PR should execute, got {close_result.get('outcomeStatus')}", failures)
        require(actions.as_dict(actions.as_dict(close_result.get("executionReceipt")).get("rollback")).get("status") == "executed", "close-PR rollback receipt missing", failures)

        payload = actions.surface_payload({"sourceCatalog": {"workspace": str(workspace)}})
        fact_ids = {fact.get("factId") for fact in payload.get("facts", []) if isinstance(fact, dict)}
        require("external_action:pr_receipt" in fact_ids, f"external action surface must expose PR receipt, got {fact_ids}", failures)
        require("external_action:rollback_receipt" in fact_ids, f"external action surface must expose rollback receipt, got {fact_ids}", failures)
        require("external_action:rollback_boundary" in fact_ids, "external action surface must expose rollback boundary", failures)
        require(payload.get("claimBoundary", "").startswith("external_action_surface is approval-gated"), "external action boundary missing", failures)

        required = surfaces.required_surface_ids_for_decision({"requiredSurfaceClass": "action_receipt"})
        require("external_action_surface" in required, "action_receipt requiredSurfaceClass must require external_action_surface", failures)
    finally:
        actions.run_gh = original


def main() -> int:
    failures: list[str] = []
    workspace = build_workspace()
    definitions = catalog.surface_definitions()
    require(definitions.get("browser_surface", {}).get("status") == "openable_compact", "browser_surface must be catalogued openable", failures)
    require(definitions.get("external_action_surface", {}).get("status") == "openable_compact", "external_action_surface must be catalogued openable", failures)
    exercise_browser_surface(workspace, failures)
    exercise_external_action_surface(workspace, failures)
    if failures:
        for failure in failures:
            print(f"FAIL {failure}")
        return 1
    print("PASS browser_external_action_surface_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
