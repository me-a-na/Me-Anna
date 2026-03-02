import os, time, json
p = r"C:\Users\Ceausexu\.openclaw-fastlane\agents\main\sessions\f41a15ac-b83c-4f45-9302-3a77b04167e5.jsonl.lock"
out = {"exists": os.path.exists(p)}
if out["exists"]:
    st = os.stat(p)
    out["size"] = st.st_size
    out["mtime"] = st.st_mtime
    try:
        with open(p, "r", encoding="utf-8") as f:
            out["raw"] = f.read()
    except Exception as e:
        out["read_error"] = repr(e)
print(json.dumps(out, ensure_ascii=False))
