import pathlib

targets = [
    (pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\docs\ANIMATION_CHECKLIST.md"), [
        "Safe persistent \u201cforever evolution\u201d loop",
        "Run mandatory `post_soak_digest` and gate pack; only then declare closeout.",
    ]),
    (pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\docs\BODY_V1_KICKOFF.md"), [
        "## Not in v1",
        "- Autonomous feature promotion.",
        "- Autonomous code changes.",
    ]),
    (pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\TASKLIST.md"), [
        "- [x] Controlled mutations (no direct risky promotions without evidence + rollback handle).",
        "- [ ] Optional council layer (`jarvis` <-> `me-anna`) over neutral transcript bus.",
        "- [ ] MCP enablement after v1 stability and safety verification.",
    ]),
]

for path, needles in targets:
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    print(f"== {path} ==")
    for needle in needles:
        for i, line in enumerate(lines, 1):
            if needle in line:
                print(f"{i}: {line}")
                break
