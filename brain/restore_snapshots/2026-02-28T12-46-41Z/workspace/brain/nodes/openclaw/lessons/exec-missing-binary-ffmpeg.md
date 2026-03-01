---
id: openclaw/lessons/exec-missing-binary-ffmpeg
title: "Dependency guardrail for ffmpeg"
kind: Decision
status: active
scope: openclaw
tags: [openclaw, lesson, operational, exec, missing, binary, ffmpeg]
updated_at: 2026-02-19T20:42:52.232Z
confidence: 0.93
generated_by: brain-autorecall
sources: [brain/_state/episodes-reduce.jsonl]
---

# Dependency guardrail for ffmpeg

- Signature: `exec.missing-binary.ffmpeg`
- Confidence: 0.93
- Evidence count: 18
- First seen: 2026-02-18T19:56:18.130Z
- Last seen: 2026-02-19T20:20:06.577Z

Before commands that rely on ffmpeg, preflight availability with Get-Command ffmpeg (Windows) or which ffmpeg (POSIX). If missing, install/add to PATH or choose a fallback before retrying.
