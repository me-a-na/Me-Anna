import json, datetime
path = r"C:\OpenClaw Brain FastLane\workspace\brain\_state\lifecycle\gateway-resume-request.json"
obj = {
  "requestId": "manual-guardian-lock-parse-test-20260302-0038",
  "createdAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
  "source": "manual-test",
  "reason": "validate lock/failover detection",
  "profile": "fastlane",
  "port": 18790,
  "bind": "loopback",
  "sessionKey": "agent:main:main",
  "sessionId": "f41a15ac-b83c-4f45-9302-3a77b04167e5",
  "mainSessionFilePath": r"C:\Users\Ceausexu\.openclaw-fastlane\agents\main\sessions\f41a15ac-b83c-4f45-9302-3a77b04167e5.jsonl",
  "mainSessionLockPath": r"C:\Users\Ceausexu\.openclaw-fastlane\agents\main\sessions\f41a15ac-b83c-4f45-9302-3a77b04167e5.jsonl.lock",
  "baselineAssistantEpochMs": 0,
  "resumeText": "GUARDIAN_LOCK_PARSE_TEST",
  "status": "pending",
  "attemptCount": 0,
  "maxAttempts": 2,
  "retryDelaySeconds": 5,
  "agentTimeoutSeconds": 20,
  "hardTimeoutSeconds": 30
}
with open(path, 'w', encoding='utf-8') as f:
    json.dump(obj, f, indent=2)
print(path)
