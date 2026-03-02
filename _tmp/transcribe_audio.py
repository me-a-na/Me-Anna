from faster_whisper import WhisperModel
from pathlib import Path
import json

audio = Path(r"C:\Users\Ceausexu\.openclaw-fastlane\media\inbound\file_9---0f531a5c-543d-4839-8717-15bee047ad7f.ogg")
if not audio.exists():
    raise SystemExit(f"missing file: {audio}")

model = WhisperModel("small", device="cpu", compute_type="int8")
segments, info = model.transcribe(str(audio), vad_filter=True, beam_size=5)
text_parts = []
segments_list = []
for seg in segments:
    txt = seg.text.strip()
    if txt:
        text_parts.append(txt)
    segments_list.append({"start": seg.start, "end": seg.end, "text": txt})

payload = {
    "language": info.language,
    "language_probability": info.language_probability,
    "duration": info.duration,
    "text": " ".join(text_parts).strip(),
    "segments": segments_list,
}
print(json.dumps(payload, ensure_ascii=False))
