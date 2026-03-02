import json, pathlib
p=pathlib.Path(r"C:\Users\Ceausexu\.openclaw-fastlane\agents\main\sessions\f41a15ac-b83c-4f45-9302-3a77b04167e5.jsonl")
rows=[]
for ln in p.read_text(encoding='utf-8',errors='replace').splitlines():
    try:o=json.loads(ln)
    except:continue
    if o.get('type')!='message':
        continue
    m=o.get('message') or {}
    role=m.get('role') or ''
    text=''
    for part in m.get('content') or []:
        if isinstance(part,dict) and part.get('type')=='text' and part.get('text'):
            text=part.get('text')
            break
    rows.append((o.get('timestamp'),role,text.replace('\n','\\n')[:180]))
for ts,role,text in rows[-60:]:
    safe=(text.encode('ascii','backslashreplace').decode('ascii'))
    print(f"{ts} | {role} | {safe}")
