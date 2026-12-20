#!/usr/bin/env python3
"""Matriks evaluasi harian per proyek -> evaluasi.json (dashboard live).

Baris = proyek aktif (ONGOING + PENDING) dari label-index.
Kolom = tanggal 14-21 Des 2026.
Sel diturunkan dari bukti tercatat:
  kerja   = kode proyek disebut di daily log tanggal itu, atau tanggal progres
            (DDDes) tercatat di baris label-index
  tidak   = ONGOING tapi tanpa bukti digarap hari itu
  pending = status PENDING tanpa bukti hari itu / hari ini belum digarap
  gate    = ONGOING tanpa bukti, alasan gate tuan tercatat di label-index
  belum   = sebelum proyek masuk daftar / 14 Des (index baru dibuat 23:37 WIB)
Tanpa data sensitif: nama dibersihkan dari handle/email/wallet/catatan.
"""
import json, re, os, datetime, collections

BASE = os.path.dirname(os.path.abspath(__file__))
tz = datetime.timezone(datetime.timedelta(hours=7))
DAYS = list(range(14, 22))
# Rentang kode saat index dibuat 14 Des 2026 (proyek lama vs lead baru)
INITIAL = {'A': 22, 'B': 132, 'C': 51, 'D': 16, 'E': 22, 'F': 17, 'G': 33, 'K': 18, 'L': 13}
GATE_RE = re.compile(r'gate tuan|GATE-TUAN|keputusan tuan|gate-tuan', re.I)
REASON_KEYS = ['gate tuan', 'antre', '403', 'berbayar', 'deposit', 'KYC', 'install',
               'password', 'seed', 'manual', 'waitlist', 'TBA', 'belum', 'skip',
               'cooldown', 'suspended', 'verifikasi', 'login', 'tunggu', 'menunggu']


def clean_name(rest):
    name = re.split(r'\s+[—–-]\s+', rest)[0]
    name = re.sub(r'\(`[^`]*`\)', '', name)
    name = re.sub(r'\[[^\]]*\]', '', name)
    name = re.sub(r'\([^)]*\)\s*$', '', name)
    name = re.sub(r'@\w+', '', name)
    name = re.sub(r'[\w.+-]+@[\w-]+\.[\w.]+', '', name)
    name = re.sub(r'0x[a-fA-F0-9]{8,}', '', name)
    name = re.sub(r'\s+', ' ', name).strip(' -—·')
    return name[:64] or 'Tanpa nama'


def reason_of(rest):
    low = rest.lower()
    for k in REASON_KEYS:
        i = low.find(k.lower())
        if i >= 0:
            snip = rest[max(0, i - 28):i + 62]
            snip = re.sub(r'@\w+', '', snip)
            snip = re.sub(r'[\w.+-]+@[\w-]+\.[\w.]+', '', snip)
            snip = re.sub(r'0x[a-fA-F0-9]{8,}', '', snip)
            snip = re.sub(r'limkarmin\w*|redshibaaa|sandiamaman\w*|agenticminer', 'akun tuan', snip, flags=re.I)
            snip = re.sub(r'[`\[\]]', '', snip)
            snip = re.sub(r'\s+', ' ', snip).strip(' -—·,;')
            if len(snip) > 12:
                return snip[:96]
    return 'tidak ada alasan tercatat di index'


def main():
    txt = open(os.path.expanduser('~/workspace/garapan/label-index-2026-12-14.md')).read()
    logs = {}
    for d in DAYS:
        p = os.path.expanduser(f'~/memory/2026-12-{d}.md')
        logs[d] = open(p).read() if os.path.exists(p) else ''

    items = {}
    for m in re.finditer(r'^- \*\*(\d+)([A-L])\*\* \[([^\]]+)\]\s*(.+)$', txt, re.M):
        num, cat, sraw, rest = m.groups()
        code = f'{num}{cat}'
        status = sraw.strip().split()[0].split('/')[0].upper()
        items[code] = {'num': int(num), 'cat': cat, 'status': status,
                       'sraw': sraw, 'rest': rest}

    rows = []
    for code, it in items.items():
        if it['status'] not in ('ONGOING', 'PENDING'):
            continue
        pat = re.compile(r'(?<![0-9A-Za-z])' + code + r'(?![0-9A-Za-z])')
        ev = {d for d in DAYS if pat.search(logs[d])}
        ev |= {int(x) for x in re.findall(r'(?<!\d)(1[4-9]|2[01])\s?Des', it['rest'])}
        old = it['num'] <= INITIAL.get(it['cat'], 0)
        first_seen = 14 if old else (min(ev) if ev else 21)
        gate = bool(GATE_RE.search(it['rest'] + ' ' + it['sraw']))
        cells = {}
        for d in DAYS:
            if d < first_seen or (d == 14 and d not in ev):
                cells[d] = 'belum'
            elif d in ev:
                cells[d] = 'kerja'
            elif d == 21:
                cells[d] = 'pending'
            elif it['status'] == 'PENDING':
                cells[d] = 'pending'
            elif gate:
                cells[d] = 'gate'
            else:
                cells[d] = 'tidak'
        # streak tidak-digarap berturut sampai hari penuh terakhir (20 Des)
        streak = 0
        for d in range(20, 13, -1):
            if cells[d] == 'tidak':
                streak += 1
            else:
                break
        touched = [d for d in DAYS if cells[d] == 'kerja']
        last = max(touched) if touched else None
        rows.append({
            'code': code, 'cat': it['cat'], 'status': it['status'],
            'name': clean_name(it['rest']),
            'cells': [cells[d] for d in DAYS],
            'kerja': len(touched),
            'tidak': sum(1 for d in DAYS if cells[d] == 'tidak'),
            'streak': streak,
            'last': last,
            'days_since': (21 - last) if last else 8,
            'reason': reason_of(it['rest']),
            'masalah_kita': '[MASALAH-KITA]' in it['rest'],
        })

    order = {'A': 0, 'B': 1, 'C': 2, 'D': 3, 'E': 4, 'F': 5, 'G': 6, 'K': 7, 'L': 8}
    rows.sort(key=lambda r: (-r['streak'], -r['days_since'], order[r['cat']],
                             int(re.match(r'\d+', r['code']).group())))
    per_day = {str(d): dict(collections.Counter(r['cells'][d - 14] for r in rows))
               for d in DAYS}
    summary = {
        'active': len(rows),
        'ongoing': sum(1 for r in rows if r['status'] == 'ONGOING'),
        'pending': sum(1 for r in rows if r['status'] == 'PENDING'),
        'pending_masalah_kita': sum(1 for r in rows if r['status'] == 'PENDING' and r['masalah_kita']),
        'pending_antre': sum(1 for r in rows if r['status'] == 'PENDING' and not r['masalah_kita']),
        'kerja_20': per_day['20'].get('kerja', 0),
        'tidak_20': per_day['20'].get('tidak', 0),
        'streak2': sum(1 for r in rows if r['streak'] >= 2),
        'streak3': sum(1 for r in rows if r['streak'] >= 3),
        'never': sum(1 for r in rows if r['last'] is None),
        'per_day': per_day,
        'worst': [{'code': r['code'], 'name': r['name'], 'streak': r['streak'],
                   'last': r['last'], 'reason': r['reason'], 'masalah_kita': r['masalah_kita']} for r in rows[:10]],
    }
    out = {'updated': datetime.datetime.now(tz).strftime('%d %b %Y %H:%M WIB'),
           'days': DAYS, 'summary': summary, 'rows': rows}
    json.dump(out, open(os.path.join(BASE, 'evaluasi.json'), 'w'), ensure_ascii=False)
    print('evaluasi ok rows', len(rows), 'ongoing', summary['ongoing'],
          'pending', summary['pending'], 'kerja20', summary['kerja_20'],
          'tidak20', summary['tidak_20'], 'streak>=2', summary['streak2'],
          'never', summary['never'])
    for r in rows[:5]:
        print(r['code'], r['name'], r['cells'], 'streak', r['streak'], '|', r['reason'])


if __name__ == '__main__':
    main()
