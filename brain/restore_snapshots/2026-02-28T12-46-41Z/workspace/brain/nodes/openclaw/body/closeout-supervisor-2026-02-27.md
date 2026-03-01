## RETRY_NEEDED
- failing command: `python brain/tools/continuity_stage_gate_report.py --workspace C:\OpenClaw Brain FastLane\workspace --stage active --min-runs 40`
- reason: overlap min 0.0000 < 1.0; run drift max 3 > 0; missing critical max 2 > 0
- action: sleep 20 min then rerun strict gate pack

