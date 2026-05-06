#!/usr/bin/env python3
"""PF-0 procedural schema registry selftest."""

from __future__ import annotations

import argparse
import io
import pathlib
import shutil
import sqlite3
import sys
import tempfile

import codex_semantic_consult
import me_anna_ctl_core
import me_anna_due_tasks
import me_anna_outbound_actions
import me_anna_procedural_schema_registry


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def with_stdin_text(text: str):
    class _StdinSwap:
        def __enter__(self):
            self._original = sys.stdin
            sys.stdin = io.StringIO(text)

        def __exit__(self, exc_type, exc, tb):
            sys.stdin = self._original

    return _StdinSwap()


def main() -> int:
    parser = argparse.ArgumentParser(description="PF-0 procedural schema registry selftest")
    parser.parse_args()
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="pf0-procedural-schema-"))
    conn = me_anna_ctl_core.connect_db(workspace)
    conn.row_factory = sqlite3.Row
    try:
        consult_registry = codex_semantic_consult.load_consult_taxonomy_registry(workspace)
        top_level_classes = [
            str(item.get("classKey") or "")
            for item in (consult_registry.get("topLevelClasses") if isinstance(consult_registry.get("topLevelClasses"), list) else [])
            if isinstance(item, dict) and str(item.get("classKey") or "") and str(item.get("classKey") or "") != "routine"
        ]
        refreshed = me_anna_procedural_schema_registry.refresh_registry_state(
            workspace,
            action_kinds=list(me_anna_outbound_actions.ACTION_KINDS),
            due_task_classes=list(me_anna_due_tasks.TASK_CLASSES),
            consult_registry=consult_registry,
        )
        expected_count = len(me_anna_outbound_actions.ACTION_KINDS) + len(me_anna_due_tasks.TASK_CLASSES) + len(top_level_classes) + 2 + len(me_anna_procedural_schema_registry.DEFAULT_WORKBENCH_TASK_KINDS)
        expect(int(refreshed.get("schemaCount") or 0) == expected_count, "registry refresh should produce all PF-0 schema entries in scope", failures)
        expect(
            str(((refreshed.get("classCounts") or {}) if isinstance(refreshed.get("classCounts"), dict) else {}).get("outbound_action_kind") or "") == str(len(me_anna_outbound_actions.ACTION_KINDS)),
            "registry refresh should count outbound action schemas",
            failures,
        )
        expect(
            str(((refreshed.get("classCounts") or {}) if isinstance(refreshed.get("classCounts"), dict) else {}).get("due_task_class") or "") == str(len(me_anna_due_tasks.TASK_CLASSES)),
            "registry refresh should count due-task schemas",
            failures,
        )
        expect(
            int(((refreshed.get("classCounts") or {}) if isinstance(refreshed.get("classCounts"), dict) else {}).get("fastpath_case") or 0) == len(top_level_classes) + 2,
            "registry refresh should count fastpath schemas",
            failures,
        )
        expect(
            int(((refreshed.get("classCounts") or {}) if isinstance(refreshed.get("classCounts"), dict) else {}).get("workbench_task_kind") or 0) == len(me_anna_procedural_schema_registry.DEFAULT_WORKBENCH_TASK_KINDS),
            "registry refresh should count WB-002 workbench task schemas",
            failures,
        )

        action = me_anna_outbound_actions.normalize_action_record(
            {
                "actionKind": "timed_commitment",
                "summary": "Timed commitment test",
                "sourceTurnId": "turn-pf0-001",
            }
        )
        expect(
            str(action.get("proceduralSchemaId") or "") == me_anna_procedural_schema_registry.action_kind_schema_id("timed_commitment"),
            "outbound action record should carry deterministic procedural schema id",
            failures,
        )

        due_task = me_anna_due_tasks.normalize_due_task_entry(
            {
                "taskClass": "directive_state_write_due_task",
                "summary": "Directive due task test",
                "sourceTurnId": "turn-pf0-002",
            }
        )
        expect(
            str(due_task.get("proceduralSchemaId") or "") == me_anna_procedural_schema_registry.due_task_class_schema_id("directive_state_write_due_task"),
            "due-task entry should carry deterministic procedural schema id",
            failures,
        )

        with with_stdin_text("{}"):
            refresh_result = me_anna_ctl_core.cmd_procedural_schema_registry_refresh(argparse.Namespace(workspace=str(workspace)))
        expect(
            bool(str(refresh_result.get("proceduralSchemaRegistrySummary") or "")),
            "procedural-schema-registry-refresh should expose a registry summary",
            failures,
        )
        expect(
            me_anna_procedural_schema_registry.fastpath_case_schema_id("obvious_timed_outbound") == "pf0:fastpath_case:obvious_timed_outbound",
            "fastpath schema ids should stay deterministic",
            failures,
        )
        expect(
            me_anna_procedural_schema_registry.workbench_task_schema_id("openclaw_workbench_task_prepare") == "pf0:workbench_task_kind:openclaw_workbench_task_prepare",
            "workbench task schema ids should stay deterministic",
            failures,
        )
        runtime = me_anna_ctl_core.apply_procedural_schema_registry_runtime_state(
            me_anna_ctl_core.default_runtime_state(),
            refreshed,
        )
        expect(
            bool(str(runtime.get("proceduralSchemaRegistrySummary") or "")),
            "runtime apply helper should surface the procedural schema registry summary",
            failures,
        )
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: procedural_schema_registry_pf0_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
