#!/bin/bash
# Pakai: ./push-feed.sh "TAG" "teks aktivitas" [done|doing|skip]
cd "$(dirname "$0")" || exit 1
python3 - "$1" "$2" "${3:-done}" <<'PY'
import json,sys,datetime
tz=datetime.timezone(datetime.timedelta(hours=7))
now=datetime.datetime.now(tz).strftime('%H:%M')
feed=json.load(open('feed.json'))
feed=[x for x in feed if not (x.get('tag')==sys.argv[1] and x.get('text')==sys.argv[2])]
feed.insert(0,{"time":now,"tag":sys.argv[1],"text":sys.argv[2],"status":sys.argv[3]})
json.dump(feed[:200],open('feed.json','w'),ensure_ascii=False)
g=json.load(open('garapan.json'));g['updated']=datetime.datetime.now(tz).strftime('%d %b %Y %H:%M WIB');json.dump(g,open('garapan.json','w'),ensure_ascii=False)
PY
python3 ./sync-garapan.py >/dev/null 2>&1 || true
python3 ./sync-evaluasi.py >/dev/null 2>&1 || true
./check-safe.sh || exit 1
git add feed.json data.json garapan.json evaluasi.json 2>/dev/null
git -c user.email=limkarmin22@gmail.com -c user.name=Karmin commit -qm "feed update" >/dev/null 2>&1
git push -q && echo "feed terkirim $(date +%H:%M:%S)"
