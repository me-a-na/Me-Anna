#!/usr/bin/env python3
import argparse
import json
from pathlib import Path


def main() -> int:
    p = argparse.ArgumentParser(description="Filter JSONL rows by ISO timestamp field (string compare).")
    p.add_argument("path")
    p.add_argument("--field", default="at")
    p.add_argument("--start", default="")
    p.add_argument("--end", default="")
    p.add_argument("--limit", type=int, default=200)
    p.add_argument("--summary", action="store_true")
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
            ts = str(obj.get(args.field) or "")
            if args.start and ts < args.start:
                continue
            if args.end and ts > args.end:
                continue
            if args.summary:
                out = {
                    "at": obj.get("at"),
                    "sessionKey": obj.get("sessionKey"),
                    "provider": obj.get("provider"),
                    "promptPreview": obj.get("promptPreview"),
                    "errorSignatureEventsCount": (((obj.get("actions") or {}).get("errorSignatureEventsCount"))
                        if isinstance(obj.get("actions"), dict) else None),
                }
                print(json.dumps(out, ensure_ascii=True))
            else:
                print(json.dumps(obj, ensure_ascii=True))
            shown += 1
            if shown >= args.limit:
                break

    print(f"TOTAL_SHOWN={shown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
