# Jarvis Implementation Tasklist

## Voice (Android APK)
- [x] Choose approach: **official OpenClaw Android app source**.
- [x] Confirm **free-only** path (no paid APIs); use Android SpeechRecognizer + TextToSpeech if needed.
- [x] Confirm Android version compatibility (Android 14 OK with minSdk 31).
- [x] Acquire source (download repo/zip).
- [x] Add **"jarvis"** to default wake words (Android app).
- [x] Provide **Android Studio build steps** + APK generation notes.
- [ ] Connect Android app to gateway (manual host/port, TLS off) + approve pairing.

## Network access (Phone → PC)
- [x] Gateway bind set to **lan**.
- [x] Firewall rule added for port **18789** (Public).
- [ ] Verify phone reaches `http://192.168.1.4:18789/`.
- [ ] Disable **AP / Client Isolation** or Guest Wi‑Fi on router.

## Voice features
- [ ] Implement/verify **Gateway WS connection** (auth token + device identity).
- [ ] Implement **Wake word: “jarvis”** detection loop (SpeechRecognizer partials) + restart logic.
- [ ] Implement **Talk mode** (continuous listen → transcript → send → resume).
- [ ] Send transcripts to gateway via **chat.send** (session key `main`).
- [ ] Add **Foreground service** so listening survives app focus changes.

## Desktop control verification
- [x] Install AutoHotkey v2 (per‑user).
- [x] Create `jarvis-desktop` skill + scripts (screenshot/control).
- [ ] For each desktop action: **act → screenshot → verify → fix** loop.

## Post‑voice debugging (Gateway window)
- [ ] Stay on the **Gateway PowerShell window**, read logs, and discuss fixes while keeping that window visible.
- [ ] Review the **brain upgrade/compaction** notes vs current plugin behavior.
