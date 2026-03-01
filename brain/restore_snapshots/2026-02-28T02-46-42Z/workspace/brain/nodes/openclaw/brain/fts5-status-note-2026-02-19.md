---
id: openclaw/brain/fts5-status-note-2026-02-19
title: FTS5 status note: docs now state runtime availability (verify against host reality)
kind: Scratch
status: active
scope: openclaw
tags: [openclaw, brain, recall, windows, fts5]
created_at: 2026-02-19T21:16:00Z
updated_at: 2026-02-21T23:16:16.235Z
confidence: 0.62
sources: [workspace]
---

# FTS5 status note

`brain/nodes/openclaw/brain-autorecall.md` currently states: "SQLite FTS5 is available in runtime".

This differs from earlier Windows-path constraints where recall used vector + lightweight lexical fallback due unavailable FTS5.

Action for future run: validate actual runtime capability directly before treating this as a durable decision.
