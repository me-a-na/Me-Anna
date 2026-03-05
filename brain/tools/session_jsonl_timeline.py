#!/usr/bin/env python3
import argparse
import json
from pathlib import Path


def extract_text(msg: dict) -> str:
    content = msg.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                t = item.get("text")
                if isinstance(t, str) and t:
                    parts.append(t)
        return " ".join(parts)
    return ""


def main() -> int:
    p = argparse.ArgumentParser(description="Print timeline summary from session jsonl.")
    p.add_argument("path")
    p.add_argument("--start", default="")
    p.add_argument("--end", default="")
    p.add_argument("--limit", type=int, default=200)
    args = p.parse_args()

    path = Path(args.path)
    if not path.exists():
        print(f"MISSING: {path}")
        return 1

    shown = 0
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            ts = str(obj.get("timestamp") or "")
            if args.start and ts < args.start:
                continue
            if args.end and ts > args.end:
                continue

            row = {"timestamp": ts, "type": obj.get("type")}
            if obj.get("type") == "message":
                msg = obj.get("message") or {}
                row["role"] = msg.get("role")
                row["id"] = obj.get("id")
                row["parentId"] = obj.get("parentId")
                txt = extract_text(msg)
                if txt:
                    row["text"] = txt[:280]
            print(json.dumps(row, ensure_ascii=True))
            shown += 1
            if shown >= args.limit:
                break

    print(f"TOTAL_SHOWN={shown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
