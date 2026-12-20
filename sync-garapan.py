#!/usr/bin/env python3
"""Sinkron garapan.json dari loop-state + label-index (real-time tiap push-feed)."""
import json, re, os, datetime
BASE=os.path.dirname(os.path.abspath(__file__))
tz=datetime.timezone(datetime.timedelta(hours=7))
g=json.load(open(os.path.join(BASE,'garapan.json')))
# loop
try:
    ls=json.load(open(os.path.expanduser('~/workspace/garapan/loop-state.json')))
    g['loop']={'cycle':ls.get('cycle'),'next':ls.get('next'),
               'note':f"Loop berjalan 24/7 A-B-C-D-E-F-G-K-L. Berikutnya {ls.get('next')}{ls.get('cycle')}.",
               'updated':datetime.datetime.now(tz).isoformat()}
except Exception as e:
    print('loop sync gagal',e)
# items dari label-index, dedupe code ambil terakhir
items={}
try:
    txt=open(os.path.expanduser('~/workspace/garapan/label-index-2026-12-14.md')).read()
    for m in re.finditer(r'^- \*\*(\d+)([A-L])\*\* \[([^\]]+)\]\s*(.+)$', txt, re.M):
        num,cat,status_raw,rest=m.groups()
        code=f"{num}{cat}"
        status=status_raw.strip().split()[0].split('/')[0].upper()
        if status not in ('ONGOING','PENDING','DONE','DEAD','SKIP'):
            status='PENDING' if 'PENDING' in status_raw.upper() else 'ONGOING'
        name=re.split(r'\s+[—–-]\s+', rest)[0].strip()
        name=re.sub(r'\s*\([^)]*\)\s*$','',name)[:70]
        items[code]={'code':code,'cat':cat,'status':status,'name':name}
    if len(items)>200:
        order={'A':0,'B':1,'C':2,'D':3,'E':4,'F':5,'G':6,'K':7,'L':8}
        # DEAD dikeluarkan dari list aktif (perintah tuan: hapus garapan mati)
        g['items']=[i for i in sorted(items.values(), key=lambda i:(order.get(i['cat'],9), int(re.match(r'\d+',i['code']).group()))) if i['status']!='DEAD']
        counts={}
        for i in g['items']:
            counts.setdefault(i['cat'],{}).setdefault(i['status'],0)
            counts[i['cat']][i['status']]+=1
        g['counts']=counts
except Exception as e:
    print('items sync gagal',e)
g['updated']=datetime.datetime.now(tz).strftime('%d %b %Y %H:%M WIB')
json.dump(g,open(os.path.join(BASE,'garapan.json'),'w'),ensure_ascii=False)
print('sync ok items',len(g.get('items',[])),'loop',g.get('loop'))
