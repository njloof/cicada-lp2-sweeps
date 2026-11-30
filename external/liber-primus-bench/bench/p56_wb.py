# -*- coding: utf-8 -*-
"""Page 56 : liste des captures Wayback de pages servies par passerelles tor2web.
python p56_wb.py cicada  -> les 8 adresses .onion de Cicada, toutes passerelles, toutes années -> wb_cicada.jsonl
python p56_wb.py all     -> toutes les captures 2013-2017 des passerelles (statut 200, contenus distincts) -> wb_all.jsonl"""
import sys, json, time, urllib.request, urllib.parse
sys.path.insert(0, __import__('os').path.dirname(__file__))
from p56_cc import GW, get
OUT = r'campaign\p56'
ONI = 'auqgnxjtvdbll3pv avowyfgl5lkzfj3n cu343l33nqaekrnw fv7lyucmeozzd5j4 ky2khlqdf7qdznac p7amjopgric7dfdi q4utgdi2n4m4uim5 ut3qtzbrvs7dtvzp'.split()

def cdx(params, out, tag):
    rk = None; n = 0
    while True:
        q = dict(params, output='json', fl='timestamp,original,digest,statuscode,mimetype', showResumeKey='true', limit='20000')
        if rk: q['resumeKey'] = rk
        txt = get('https://web.archive.org/cdx/search/cdx?' + urllib.parse.urlencode(q)); time.sleep(2)
        try: rows = json.loads(txt) if txt.strip() else []
        except Exception: print('réponse illisible', tag, txt[:200], flush=True); return n
        rk = None
        if rows and rows[0] and rows[0][0] == 'timestamp': rows = rows[1:]
        if len(rows) >= 2 and rows[-2] == []: rk = rows[-1][0]; rows = rows[:-2]
        for r in rows:
            if len(r) == 5:
                out.write(json.dumps(dict(timestamp=r[0], url=r[1], digest=r[2], status=r[3], mime=r[4])) + '\n'); n += 1
        out.flush()
        if not rk: return n

if __name__ == '__main__':
    mode = sys.argv[1]
    out = open('%s\wb_%s.jsonl' % (OUT, mode), 'a', encoding='utf-8')
    if mode == 'cicada':
        for o in ONI:
            for g in GW:
                n = cdx(dict(url='%s.%s' % (o, g), matchType='prefix'), out, o + g)
                if n: print(time.strftime('%H:%M:%S'), o, g, n, flush=True)
    else:
        import os
        df = os.path.join(OUT, 'wb_all_done.txt'); dd = set(open(df).read().split()) if os.path.exists(df) else set()
        for g in GW:
            if g in dd: continue
            n = cdx({'url': g, 'matchType': 'domain', 'from': '2013', 'to': '2017', 'filter': 'statuscode:200', 'collapse': 'digest'}, out, g)
            print(time.strftime('%H:%M:%S'), g, n, flush=True); open(df, 'a').write(g + chr(10))
    print('FIN', flush=True)
