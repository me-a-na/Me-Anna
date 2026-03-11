# Is the red gate posture a real regression or a session-routing split?

Artifacts dated March 10-11, 2026 point to a likely bookkeeping split: `gate_snapshot` is blocked, idle reflection is blocked by `idle_deliberation_stale_lock`, and `agent:main:main` is mapped to a synthetic `me-anna-idle-main-review-*` session even after the latest gateway recovery at March 11, 2026 01:27 Europe/Bucharest. The highest-value missing question is whether the current red posture is live runtime degradation or contamination from idle-review/session routing.

## Questions
- After the March 11, 2026 01:27 Europe/Bucharest restart, does `agent:main:main` still resolve to `me-anna-idle-main-review-524e5d78-d07`?
- Are the blocked `gate_snapshot` metrics and `idle_deliberation_stale_lock` coming from the same synthetic-session contamination path?
- Why does `control-post-soak-closeout-20260310-232327.json` stay PASS while `handoff_note_latest.json` reports `fallbackRate=0.7750`, `mismatchRate=0.7750`, and `checkpoint=BLOCKED`?

## Insights
- The strongest anomaly is that the canonical main session key is bound to an idle-review session, which fits the controller's own 'real regression vs bookkeeping split' framing.
- This reflection is inferred from controller artifacts rather than a fresh controller run, so post-restart freshness matters.
