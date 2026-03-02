import json, pathlib
p = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\_state\lifecycle\gateway-resume-request.json")
obj = {
  "requestId": "manual-guardian-dispatch-probe-20260301-2332",
  "createdAt": "2026-03-01T23:32:00+02:00",
  "source": "manual-probe",
  "reason": "validate guardian sync-dispatch with lock wait",
  "profile": "fastlane",
  "port": 18790,
  "bind": "loopback",
  "sessionKey": "agent:main:main",
  "sessionId": "f41a15ac-b83c-4f45-9302-3a77b04167e5",
  "mainSessionLockPath": r"C:\Users\Ceausexu\.openclaw-fastlane\agents\main\sessions\f41a15ac-b83c-4f45-9302-3a77b04167e5.jsonl.lock",
  "resumeText": "GUARDIAN_DISPATCH_TEST_4: reply with exactly 'guardian-dispatch-ok-4'.",
  "status": "pending",
  "attemptCount": 0,
  "maxAttempts": 3,
  "retryDelaySeconds": 8,
  "agentTimeoutSeconds": 30,
  "hardTimeoutSeconds": 120,
}
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(json.dumps(obj, indent=2), encoding="utf-8")
print(str(p))
