# -*- coding: utf-8 -*-
"""Page 56 : télécharge des captures (Common Crawl ou Wayback) et compare leurs hachages au hachage de la page 56.
Usage : python p56_fetch.py cc|wb fichier.jsonl [fils]   (reprend grâce à <fichier>.done)"""
import sys, os, json, gzip, zlib, time, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
import p56_hash as H
UA = {'User-Agent': 'research-bench/1.0'}
SRC, INP = sys.argv[1], sys.argv[2]; NT = int(sys.argv[3]) if len(sys.argv) > 3 else 8
SH = tuple(map(int, sys.argv[4].split('/'))) if len(sys.argv) > 4 else (0, 1)
lock = threading.Lock()
import glob
done = set()
for f in glob.glob(INP + '.done*'): done |= set(open(f, encoding='utf-8').read().splitlines())
sfx = '' if SH == (0, 1) else '.%d' % SH[0]
donef = INP + '.done' + sfx; logf = open(INP + '.log' + sfx, 'a', encoding='utf-8')
dout = open(donef, 'a', encoding='utf-8')
stats = dict(ok=0, err=0, digests=0, bytes=0)

def fetch(url, rng=None, tries=8):
    h = dict(UA)
    if rng: h['Range'] = 'bytes=%d-%d' % rng
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 403 and SRC == 'cc' and t < tries - 1: time.sleep(900); continue   # blocage CloudFront : on attend
            if e.code in (403, 404, 410): return None
            if e.code == 429: time.sleep(90)
            time.sleep(3 * (t + 1))
        except Exception:
            time.sleep(3 * (t + 1))
    return None

def dechunk(b):
    out = b''; i = 0
    try:
        while True:
            j = b.index(b'\r\n', i); n = int(b[i:j].split(b';')[0], 16)
            if n == 0: return out
            out += b[j + 2:j + 2 + n]; i = j + 4 + n
    except Exception:
        return None

def bodies(resp):
    """Corps bruts et décodés d'une réponse HTTP complète."""
    out = [resp]
    if b'\r\n\r\n' in resp:
        hd, body = resp.split(b'\r\n\r\n', 1); low = hd.lower(); out.append(body)
        if b'transfer-encoding: chunked' in low:
            d = dechunk(body)
            if d is not None: out.append(d); body = d
        if b'content-encoding: gzip' in low or b'content-encoding: deflate' in low:
            for w in (31, -15, 15):
                try: out.append(zlib.decompress(body, w)); break
                except Exception: pass
    return out

def one(rec):
    key = rec.get('filename', '') + '|' + str(rec.get('offset', '')) if SRC == 'cc' else rec['timestamp'] + '|' + rec['url']
    if key in done: return
    if SRC == 'cc':
        o, l = int(rec['offset']), int(rec['length'])
        raw = fetch('https://data.commoncrawl.org/' + rec['filename'], (o, o + l - 1))
        if raw is None: stats['err'] += 1; return
        try: w = gzip.decompress(raw)
        except Exception: stats['err'] += 1; return
        resp = w.split(b'\r\n\r\n', 1)[1] if b'\r\n\r\n' in w else w
        docs = bodies(resp)
    else:
        b = fetch('https://web.archive.org/web/%sid_/%s' % (rec['timestamp'], rec['url']))
        if b is None: stats['err'] += 1; return
        docs = [b]
    docs.append(rec['url'].encode())
    for d in docs:
        hits, n = H.check(d)
        with lock:
            stats['digests'] += n; stats['bytes'] += len(d)
            if hits:
                msg = '!!! CORRESPONDANCE %s %s %s' % (rec['url'], key, hits)
                print(msg, flush=True); logf.write(msg + '\n'); logf.flush()
    with lock:
        stats['ok'] += 1; dout.write(key + '\n'); dout.flush()

def main():
    recs = []
    for l in open(INP, encoding='utf-8', errors='replace'):
        try: recs.append(json.loads(l, strict=False))
        except Exception: pass
    seen = set(); uniq = []
    for r in recs:      # une seule fois par contenu identique (empreinte SHA-1 de l'archive)
        k = r.get('digest') or r.get('url')
        if k in seen: continue
        seen.add(k); uniq.append(r)
    uniq = uniq[SH[0]::SH[1]]
    print('%d captures, %d contenus distincts' % (len(recs), len(uniq)), flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(NT) as ex:
        for i, _ in enumerate(ex.map(one, uniq)):
            if i % 500 == 0:
                msg = '%s %d/%d ok=%d err=%d hachages=%d Mo=%.0f (%.0f s)' % (time.strftime('%H:%M:%S'), i, len(uniq), stats['ok'], stats['err'], stats['digests'], stats['bytes'] / 1e6, time.time() - t0)
                print(msg, flush=True); logf.write(msg + '\n'); logf.flush()
    msg = 'FIN ok=%d err=%d hachages=%d Mo=%.0f' % (stats['ok'], stats['err'], stats['digests'], stats['bytes'] / 1e6)
    print(msg, flush=True); logf.write(msg + '\n')

if __name__ == '__main__':
    main()
