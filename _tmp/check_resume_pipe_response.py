import json, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = r"C:\Users\Ceausexu\.openclaw-fastlane\agents\main\sessions\f41a15ac-b83c-4f45-9302-3a77b04167e5.jsonl"
needle = "RESUME_PIPE_TEST_20260302_0041"
seen=False
count=0
with open(p,'r',encoding='utf-8') as f:
    for line in f:
        try:
            o=json.loads(line)
        except:
            continue
        if o.get('type')!='message':
            continue
        ts=o.get('timestamp','')
        role=o.get('message',{}).get('role')
        if role == 'toolResult':
            continue
        text=''
        for part in o.get('message',{}).get('content',[]) or []:
            if part.get('type')=='text' and part.get('text'):
                text=part.get('text')
                break
        if needle in text:
            seen=True
            print('FOUND_EVENT', ts, role, text[:200].replace('\n','\\n'))
            continue
        if seen and role=='assistant' and text:
            count += 1
            print('ASSISTANT_AFTER', ts, text[:200].replace('\n','\\n'))
            if count>=5:
                break
if not seen:
    print('EVENT_NOT_FOUND')
