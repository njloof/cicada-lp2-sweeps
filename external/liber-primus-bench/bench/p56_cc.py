# -*- coding: utf-8 -*-
"""Page 56 : liste, dans l'index de Common Crawl, toutes les pages servies par des passerelles tor2web (2013-2019).
Sortie : campaign/p56/cc_index.jsonl (une ligne par capture). Reprend là où il s'est arrêté (fichier cc_done.txt)."""
import json, os, sys, time, urllib.request, urllib.parse
OUT = r'campaign\p56'
GW = ['onion.to', 'onion.cab', 'onion.city', 'onion.link', 'onion.direct', 'onion.nu', 'onion.sh', 'onion.ws',
      'onion.lu', 'onion.rip', 'onion.casa', 'onion.pet', 'onion.ly', 'onion.gq', 'onion.top', 'onion.guide',
      'tor2web.org', 'tor2web.fi', 'tor2web.io', 'tor2web.blutmagie.de', 'onion.lt', 'onion.si', 'onion.plus', 'onion.dog']
UA = {'User-Agent': 'research-bench/1.0'}

def get(url, tries=6):
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code == 404: return ''
            time.sleep(5 * (t + 1))
        except Exception:
            time.sleep(5 * (t + 1))
    raise RuntimeError('échec ' + url)

def main():
    cols = [c['id'] for c in json.loads(get('https://index.commoncrawl.org/collinfo.json'))
            if any(y in c['id'] for y in ('2013', '2014', '2015', '2016', '2017', '2018', '2019'))]
    rev = 'rev' in sys.argv
    if rev: cols = cols[::-1]
    sfx = '_rev' if rev else ''
    donef = os.path.join(OUT, 'cc_done.txt')
    done = set(open(donef).read().split()) if os.path.exists(donef) else set()
    if rev and os.path.exists(donef.replace('.txt', '_rev.txt')): done |= set(open(donef.replace('.txt', '_rev.txt')).read().split())
    if rev: donef = donef.replace('.txt', '_rev.txt')
    out = open(os.path.join(OUT, 'cc_index%s.jsonl' % sfx), 'a', encoding='utf-8')
    for col in cols:
        for gw in GW:
            tag = col + '|' + gw
            if tag in done: continue
            if not rev and os.path.exists(os.path.join(OUT, 'cc_done_rev.txt')) and tag in open(os.path.join(OUT, 'cc_done_rev.txt')).read(): return
            if rev and os.path.exists(os.path.join(OUT, 'cc_done.txt')) and tag in open(os.path.join(OUT, 'cc_done.txt')).read(): return
            base = 'https://index.commoncrawl.org/%s-index?url=%s&matchType=domain&output=json' % (col, urllib.parse.quote(gw))
            np_ = get(base + '&showNumPages=true'); time.sleep(1)
            try: pages = json.loads(np_)['pages'] if np_ else 0
            except Exception: pages = 0
            n = 0
            for p in range(pages):
                txt = get(base + '&page=%d' % p); time.sleep(1)
                for line in txt.splitlines():
                    if line.strip():
                        out.write(line + '\n'); n += 1
            out.flush()
            open(donef, 'a').write(tag + '\n')
            print(time.strftime('%H:%M:%S'), tag, 'pages', pages, 'captures', n, flush=True)

if __name__ == '__main__':
    main()
