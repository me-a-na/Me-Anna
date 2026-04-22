#!/usr/bin/env python3
"""Focused selftest for lifecycle JSONL retention rotation and pruning."""

from __future__ import annotations

import gzip
import json
import os
import pathlib
import tempfile
from datetime import datetime, timedelta, timezone

import me_anna_jsonl_retention


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def policy_document(*, default_bytes: int, override_bytes: int) -> dict[str, object]:
    return {
        "kind": "me_anna_jsonl_retention_policy_v1",
        "defaultPolicy": {
            "rotateMaxBytes": default_bytes,
            "rotateMaxAgeHours": 24,
            "retentionDays": 30,
            "maxArchiveFiles": 40,
            "gzipArchives": True,
        },
        "overrides": {
            "temporal-awareness-events.jsonl": {
                "rotateMaxBytes": override_bytes,
                "rotateMaxAgeHours": 12,
                "retentionDays": 21,
                "maxArchiveFiles": 64,
                "gzipArchives": True,
            }
        },
    }


def read_jsonl(path: pathlib.Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    rows: list[dict[str, object]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        rows.append(json.loads(raw))
    return rows


def archive_files_for(path: pathlib.Path) -> list[pathlib.Path]:
    archive_root = me_anna_jsonl_retention.archive_root_for_hot_path(path)
    if archive_root is None or not archive_root.exists():
        return []
    return sorted(item for item in archive_root.rglob("*.jsonl.gz") if item.is_file())


def write_gzip_archive(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        handle.write(text)


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="lifecycle-jsonl-retention-") as temp_dir:
        workspace = pathlib.Path(temp_dir)
        lifecycle_root = workspace / "brain" / "_state" / "lifecycle"
        lifecycle_root.mkdir(parents=True, exist_ok=True)

        policy = policy_document(default_bytes=220, override_bytes=420)

        no_op_path = lifecycle_root / "controller-daemon-events.jsonl"
        me_anna_jsonl_retention.append_jsonl_with_retention(
            no_op_path,
            {"eventType": "small", "summary": "still below threshold"},
            policy,
        )
        expect(no_op_path.exists(), "hot path should exist after first append", failures)
        expect(not archive_files_for(no_op_path), "below-threshold append should not rotate", failures)

        standard_path = lifecycle_root / "semantic-control-events.jsonl"
        payload_a = {"eventType": "alpha", "summary": "A" * 180}
        payload_b = {"eventType": "beta", "summary": "B" * 180}
        payload_c = {"eventType": "gamma", "summary": "tiny follow-up"}
        me_anna_jsonl_retention.append_jsonl_with_retention(standard_path, payload_a, policy)
        me_anna_jsonl_retention.append_jsonl_with_retention(standard_path, payload_b, policy)
        standard_archives = archive_files_for(standard_path)
        expect(len(standard_archives) >= 1, "standard policy should rotate once threshold is exceeded", failures)
        expect(standard_path.exists(), "hot path should remain present after rotation", failures)
        me_anna_jsonl_retention.append_jsonl_with_retention(standard_path, payload_c, policy)
        standard_rows = read_jsonl(standard_path)
        expect(any(str(row.get("eventType")) == "gamma" for row in standard_rows), "appending after rotation should keep writing to the hot file", failures)

        noisy_path = lifecycle_root / "temporal-awareness-events.jsonl"
        noisy_payload_a = {"eventType": "n1", "summary": "N" * 140}
        noisy_payload_b = {"eventType": "n2", "summary": "M" * 140}
        noisy_payload_c = {"eventType": "n3", "summary": "Q" * 140}
        me_anna_jsonl_retention.append_jsonl_with_retention(noisy_path, noisy_payload_a, policy)
        me_anna_jsonl_retention.append_jsonl_with_retention(noisy_path, noisy_payload_b, policy)
        expect(not archive_files_for(noisy_path), "noisy override should prevent premature default-policy rotation", failures)
        me_anna_jsonl_retention.append_jsonl_with_retention(noisy_path, noisy_payload_c, policy)
        expect(len(archive_files_for(noisy_path)) == 1, "noisy override should still rotate once its own threshold is exceeded", failures)

        prune_count_root = lifecycle_root / "_archive" / "count-prune"
        count_now = datetime.now(timezone.utc)
        count_files: list[pathlib.Path] = []
        for index in range(4):
            target = prune_count_root / "2026-04-20" / f"count-prune_{index}.jsonl.gz"
            write_gzip_archive(target, f"count-{index}\n")
            ts = (count_now - timedelta(minutes=index)).timestamp()
            os.utime(target, (ts, ts))
            count_files.append(target)
        prune_count = me_anna_jsonl_retention.prune_archives(prune_count_root, retention_days=365, max_archives=2, now=count_now)
        remaining_count_files = sorted(item for item in prune_count_root.rglob("*.jsonl.gz") if item.is_file())
        expect(int(prune_count.get("removedCount") or 0) == 2, "count pruning should remove oldest extras beyond maxArchiveFiles", failures)
        expect(len(remaining_count_files) == 2, "count pruning should keep only the newest archive files", failures)

        prune_age_root = lifecycle_root / "_archive" / "age-prune"
        old_target = prune_age_root / "2026-04-18" / "age-prune_old.jsonl.gz"
        new_target = prune_age_root / "2026-04-20" / "age-prune_new.jsonl.gz"
        write_gzip_archive(old_target, "old\n")
        write_gzip_archive(new_target, "new\n")
        old_ts = (count_now - timedelta(days=5)).timestamp()
        new_ts = count_now.timestamp()
        os.utime(old_target, (old_ts, old_ts))
        os.utime(new_target, (new_ts, new_ts))
        prune_age = me_anna_jsonl_retention.prune_archives(prune_age_root, retention_days=1, max_archives=10, now=count_now)
        remaining_age_files = sorted(item for item in prune_age_root.rglob("*.jsonl.gz") if item.is_file())
        expect(int(prune_age.get("removedCount") or 0) == 1, "age pruning should remove archives older than retentionDays", failures)
        expect(len(remaining_age_files) == 1 and remaining_age_files[0].name == "age-prune_new.jsonl.gz", "age pruning should keep only recent archives", failures)

    if failures:
        for item in failures:
            print(f"FAIL: {item}")
        return 1
    print("PASS: lifecycle_jsonl_retention_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
