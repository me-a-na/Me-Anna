import json, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = r"C:\Users\Ceausexu\.openclaw-fastlane\agents\main\sessions\f41a15ac-b83c-4f45-9302-3a77b04167e5.jsonl"
rows=[]
with open(p, 'r', encoding='utf-8') as f:
    for line in f:
        line=line.strip()
        if not line:
            continue
        try:
            o=json.loads(line)
        except Exception:
            continue
        if o.get('type')!='message':
            continue
        ts=o.get('timestamp','')
        role=o.get('message',{}).get('role')
        txt=''
        for part in (o.get('message',{}).get('content') or []):
            if part.get('type')=='text' and part.get('text'):
                txt=part.get('text')
                break
        rows.append((ts, role, txt))
for ts, role, txt in rows[-35:]:
    t = txt.replace('\n','\\n')[:160]
    print(f"{ts} {role} {t}")
