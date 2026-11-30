# -*- coding: utf-8 -*-
"""Campagne 4 : TOUTE la bibliothèque anglaise de Gutenberg (lot 3, ~56 700 livres non encore testés),
avec toutes les hypothèses validées des campagnes A et 3. Noyau GPU v3.

    python campaign4.py            lance ou reprend (fichier STOP à la racine = pause propre)
    python campaign4.py --report   écrit campaign/REPORT4.md

Phase « rapide » (au fil du téléchargement, livres par popularité décroissante) :
  A    : forme chaînée, section par section (8 sections >= 729 runes), skip/consume       16 configs
  cont : forme chaînée, clé continue sur les 12 956 runes (p0 à p55), skip/consume         2 configs
  z29  : forme non chaînée c = π1(p) + π2(k) mod 29, section par section                   8 configs
Phase « décimée » (quand la phase rapide a fini tous les livres) :
  dec s: clé lue une lettre sur s (s = 2..10), forme chaînée, section par section        144 configs
Chaque config : translittération gp/letters x clé à l'endroit/à l'envers.

Tri automatique des alertes (z >= 9) : on recalcule le score de chaque moitié de la section. Une vraie clé
donne un signal net dans les DEUX moitiés (rang 1 ou presque). On signale aussi les « livres » qui ne sont
pas du texte (listes de nombres, tables) : IoC des runes > 2,2 ou passages répétés > 30 %.
Une alerte n'est JAMAIS une solution : il faut retrouver l'alphabet, lire un anglais propre, ré-encoder
jusqu'au chiffré exact, puis faire vérifier par la communauté.
"""
import os, sys, re, json, time, signal, hashlib, csv
import numpy as np
import gp
from campaign import to_runes, CONVENTIONS, DIRECTIONS

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CORP = os.path.join(ROOT, 'corpora')
C5 = '--c5' in sys.argv          # campagne 5 : livres Gutenberg NON anglais (lot 4), même moteur
N = '5' if C5 else '4'
LOTN = 'lot4' if C5 else 'lot3'
LOT = os.path.join(CORP, LOTN)
DONE_FLAG = os.path.join(CORP, '_meta', 'DOWNLOAD4_DONE' if C5 else 'DOWNLOAD3_DONE')
MANIFEST = 'manifest4.csv' if C5 else 'manifest3.csv'
OUT = os.path.join(ROOT, 'campaign')
RESULTS = os.path.join(OUT, 'results%s.jsonl' % N)
LOG = os.path.join(OUT, 'campaign%s.log' % N)
STOP = os.path.join(ROOT, 'STOP')
FLAG_Z = 9.0
MIN_SECTION = 729
STEPS = range(2, 11)
CHUNK = 48

_stop = False


def _on_sigint(sig, frm):
    global _stop
    _stop = True


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


_DONE = None
_TASK = re.compile(rb'^\{"task": "([^"]+)"')
_BOOK = re.compile(rb'"book": "corpora\\\\lot\d\\\\(\d+)\.txt"')


def scan_done():
    """Une seule lecture de results4.jsonl (plusieurs Go) : sans json.loads.
    Retourne ({phase: {id livre terminé}}, {tâches des livres non terminés}, nb total de tâches)."""
    global _DONE
    if _DONE is not None:
        return _DONE
    need = {p: 4 * len(c) for p, c in configs()}
    per = {}
    if os.path.exists(RESULTS):
        with open(RESULTS, 'rb') as f:
            for line in f:
                m = _TASK.match(line); b = _BOOK.search(line, len(line) - 120 if len(line) > 120 else 0)
                if not (m and b and line.rstrip().endswith(b'}')):
                    continue
                t = m.group(1)
                ph = 'decimee' if t.split(b'|', 4)[3].startswith(b'dec') else 'rapide'
                per.setdefault((ph, int(b.group(1))), []).append(t)
    full = {p: set() for p in need}
    partial, total = set(), 0
    for (ph, bid), ts in per.items():
        total += len(ts)
        if len(set(ts)) >= need[ph]:
            full[ph].add(bid)
        else:
            partial.update(x.decode() for x in ts)
    _DONE = (full, partial, total)
    return _DONE


def done_keys():
    return scan_done()[1]


def configs():
    """{phase: [(nom, (chiffré, doublon, forme, pas))]} ; noms identiques aux campagnes A et 3."""
    secs = {s: list(c) for s, (_, c) in gp.unsolved_corpus().items()}
    big = {s: c for s, c in secs.items() if len(c) >= MIN_SECTION}
    allc = [x for c in secs.values() for x in c]
    rapide = [('%s|%s' % (d, s), (c, d, 'chain', 1)) for d in ('skip', 'consume') for s, c in big.items()]
    rapide += [('cont|chain|%s|ALL' % d, (allc, d, 'chain', 1)) for d in ('skip', 'consume')]
    rapide += [('z29|-|%s' % s, (c, 'skip', 'z29', 1)) for s, c in big.items()]
    dec = [('dec%d|chain|%s|%s' % (st, d, s), (c, d, 'chain', st))
           for st in STEPS for d in ('skip', 'consume') for s, c in big.items()]
    return [('rapide', rapide), ('decimee', dec)]


# ------------------------------------------------------------------ livres
def manifest_rank():
    p = os.path.join(CORP, '_meta', MANIFEST)
    return {int(r['id']): i for i, r in enumerate(csv.DictReader(open(p, encoding='utf-8')))}


def ready_books(rank):
    """Livres du lot 3 déjà téléchargés, par popularité décroissante."""
    fs = [f for f in os.listdir(LOT) if f.endswith('.txt')] if os.path.isdir(LOT) else []
    return sorted((os.path.join(LOT, f) for f in fs), key=lambda p: rank.get(int(os.path.basename(p)[:-4]), 1 << 30))


def key_quality(k):
    if len(k) < 2000:
        return 'court'
    f = np.bincount(k, minlength=29).astype(float); n = f.sum()
    ioc = 29 * (f * (f - 1)).sum() / (n * (n - 1))
    s = k.tobytes(); seen = set(); r = 0
    for i in range(0, len(s) - 12, 12):
        x = s[i:i + 12]; r += x in seen; seen.add(x)
    rep = r / max(1, len(s) // 12)
    return 'anormal' if (ioc > 2.2 or rep > 0.3) else 'texte'


def load(path):
    """Runes du livre (pas de cache disque pour le lot 3 : ~55 Go économisés)."""
    raw = open(path, 'rb').read()
    h = hashlib.sha256(raw).hexdigest()[:16]
    text = raw.decode('utf-8', 'replace')
    if C5:
        text = latinize(text)
    return {conv: (h, to_runes(text, conv)) for conv in CONVENTIONS}


_SPECIAL = str.maketrans({'ß': 'ss', 'æ': 'ae', 'Æ': 'AE', 'œ': 'oe', 'Œ': 'OE', 'ø': 'o', 'Ø': 'O', 'ð': 'd', 'Ð': 'D',
                          'þ': 'th', 'Þ': 'TH', 'ł': 'l', 'Ł': 'L', 'ı': 'i', 'ĳ': 'ij', 'Ĳ': 'IJ'})


def latinize(text):
    """Lot 4 : accents retirés (é -> e, ü -> u), ß -> ss, æ -> ae... Un livre dont moins de 80 % des lettres sont
    latines (chinois, grec, cyrillique...) est vidé : il sera sauté comme « livre trop court »."""
    import unicodedata
    t = unicodedata.normalize('NFKD', text.translate(_SPECIAL))
    t = ''.join(ch for ch in t if not unicodedata.combining(ch))
    letters = sum(ch.isalpha() for ch in t)
    latin = len(re.findall(r'[A-Za-z]', t))
    return t if letters and latin >= 0.8 * letters else ''


# ------------------------------------------------------------------ tri des alertes
def halves(cp, keyscan, kg, item, off):
    """(z, rang) de chaque moitié de la section au décalage trouvé."""
    c, dbl, form, step = item
    kidx, sym, ns = keyscan.prepare(c, form, dbl)
    kidx = kidx.astype(np.int64) * step
    H = len(kidx) // 2
    out = []
    for a, b in ((0, H), (H, len(kidx))):
        ki = kidx[a:b] - kidx[a]
        pk = ((ki << 8) | sym[a:b]).astype(np.uint32)
        prep = (None, None, cp.asarray(np.array([0], np.int32)), cp.asarray(np.array([len(ki)], np.int32)),
                cp.asarray(np.array([ns], np.int32)), 1, cp.asarray(pk))
        s = keyscan.scan_multi(kg, prep)[0].get()
        v = s[s > 0]
        z = (s - v.mean()) / v.std()
        o = off + int(kidx[a])
        out.append((round(float(z[o]), 2), int((z >= z[o]).sum())))
    return out


# ------------------------------------------------------------------ calcul
def process_book(cp, keyscan, cfgs, preps, done, path, runes):
    n = 0
    for conv in CONVENTIONS:
        h, key = runes[conv]
        for direction in DIRECTIONS:
            todo = [i for i, (name, _) in enumerate(cfgs)
                    if '%s|%s|%s|%s' % (h, conv, direction, name) not in done]
            if not todo:
                continue
            if _stop or os.path.exists(STOP):
                return None
            kk = key if direction == 'fwd' else key[::-1].copy()
            kg = cp.asarray(kk)
            lines = []
            for c0, prep in preps:
                idx = [i for i in todo if c0 <= i < c0 + CHUNK]
                if not idx:
                    continue
                t0 = time.time()
                try:
                    summ = keyscan.scan_summarize(kg, prep) if len(kk) else None
                except ValueError:      # clé plus courte que toutes les sections du lot : aucun décalage
                    summ = None
                if summ is None:
                    summ = [(0, 0.0, 0.0, [])] * CHUNK
                dt = (time.time() - t0) / CHUNK
                for i in idx:
                    task = '%s|%s|%s|%s' % (h, conv, direction, cfgs[i][0])
                    cnt, mu, sd, top = summ[i - c0]
                    if cnt < 1000:
                        rec = {'task': task, 'skipped': 'livre trop court'}
                    else:
                        rec = {'task': task, 'n_offsets': cnt, 'mu': mu, 'sd': sd, 'top': top}
                        if top[0][1] >= FLAG_Z:
                            hv = halves(cp, keyscan, kg, cfgs[i][1], top[0][0])
                            q = key_quality(kk)
                            fort = q == 'texte' and hv[0][1] <= 3 and hv[1][1] <= 3
                            rec.update(halves=hv, key_quality=q, fort=fort)
                            log("*** ALERTE%s z=%.1f %s (%s) décalage %d | moitiés %s | clé %s : ce n'est PAS une solution"
                                % (' FORTE' if fort else '', top[0][1], task, os.path.basename(path), top[0][0], hv, q))
                    rec.update(book=os.path.relpath(path, ROOT), seconds=round(dt, 4))
                    lines.append(json.dumps(rec) + '\n')
            with open(RESULTS, 'a', encoding='utf-8') as f:
                f.writelines(lines); f.flush(); os.fsync(f.fileno())
            n += len(todo)
    return n


def run_phase(cp, keyscan, pool, pname, cfgs, rank, follow_download):
    preps = [(c0, keyscan.prepare_multi([x for _, x in cfgs[c0:c0 + CHUNK]])) for c0 in range(0, len(cfgs), CHUNK)]
    done = done_keys()
    full = scan_done()[0][pname]
    seen = {p for p in ready_books(rank) if int(os.path.basename(p)[:-4]) in full}
    log('%s : %d livres déjà terminés, sautés sans relecture' % (pname, len(seen)))
    total, nb, t0 = 0, 0, time.time()
    while True:
        books = [p for p in ready_books(rank) if p not in seen]
        if not books:
            if not follow_download or os.path.exists(DONE_FLAG):
                books = [p for p in ready_books(rank) if p not in seen]
                if not books:
                    break
            else:
                if _stop or os.path.exists(STOP):
                    return False
                time.sleep(20)
                continue
        nxt = pool.submit(load, books[0])
        for i, path in enumerate(books):
            try:
                runes = nxt.result()
            except Exception as e:
                log('livre illisible %s : %s' % (path, e)); runes = None
            if i + 1 < len(books):
                nxt = pool.submit(load, books[i + 1])
            seen.add(path)
            if runes is None:
                continue
            n = process_book(cp, keyscan, cfgs, preps, done, path, runes)
            if n is None:
                return False
            total += n; nb += 1
            if nb % 200 == 0:
                log('%s : %d livres (%d prêts au total) | %d tâches, %.0f s'
                    % (pname, nb, len(seen), total, time.time() - t0))
            if nb % 50 == 0:
                cp.get_default_memory_pool().free_all_blocks()
    log('%s terminée : %d livres, %d tâches' % (pname, nb, total))
    return True


def main():
    import cupy as cp
    import keyscan
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(OUT, exist_ok=True)
    signal.signal(signal.SIGINT, _on_sigint)
    if os.path.exists(STOP):
        os.remove(STOP)
    log('démarrage / reprise (noyau v3) : %d tâches déjà faites' % len(done_keys()))
    rank = manifest_rank()
    pool = ThreadPoolExecutor(1)
    for pname, cfgs in configs():
        if not run_phase(cp, keyscan, pool, pname, cfgs, rank, follow_download=True):
            log('en pause'); return
    log('campagne 4 terminée')
    report()


def report():
    # lecture en flux, en binaire (results4.jsonl fait plusieurs Go) ; lignes abîmées par un arrêt du PC ignorées
    ztop = re.compile(rb'"top": \[\[\d+, (-?[\d.]+)')
    books, skipped, n_ok, bad = set(), 0, 0, 0
    by = {}      # piste -> [nb, z max, nb z >= 8]
    al = []
    with open(RESULTS, 'rb') as f:
        for l in f:
            m, b = _TASK.match(l), _BOOK.search(l)
            if not (m and b and l.rstrip().endswith(b'}')):
                bad += 1; continue
            zt = ztop.search(l)
            if not zt:
                skipped += 1; continue
            z = float(zt.group(1)); n_ok += 1; books.add(int(b.group(1)))
            p = m.group(1).split(b'|')[3].decode()
            p = 'dec' if p.startswith('dec') else ('A' if p in ('skip', 'consume') else p)
            s = by.setdefault(p, [0, -99.0, 0])
            s[0] += 1; s[1] = max(s[1], z); s[2] += z >= 8
            if z >= FLAG_Z:
                al.append(json.loads(l))
    ok = range(n_ok)
    L = ['# Campagne %s : rapport' % N, '', 'Généré le %s.' % time.strftime('%Y-%m-%d %H:%M'), '',
         ('Clé : un livre non anglais du Project Gutenberg en alphabet latin (lot 4, accents retirés), ' if C5 else
          'Clé : un livre anglais du Project Gutenberg (lot 3, tous ceux qui n\'étaient pas dans les lots 1 et 2), ') +
         'lu à partir de n\'importe quel décalage, à l\'endroit ou à l\'envers, avec deux translittérations. '
         'Alphabets quelconques (σ, τ ou π1, π2).', '',
         '## Bilan', '- %d livres, %d tâches (%d sautées : livre trop court).' % (len(books), len(ok), skipped)]
    names = {'A': 'chaînée, section par section', 'cont': 'chaînée, clé continue sur toutes les pages',
             'z29': 'non chaînée (z29)', 'dec': 'chaînée, clé décimée s = 2..10'}
    for p, (nz, zmax, n8) in sorted(by.items()):
        L.append('- %s (%s) : %d tâches, z max %.2f, %d à z ≥ 8' % (p, names.get(p, p), nz, zmax, n8))
    if bad:
        L.append('- %d lignes abîmées (arrêts du PC) ignorées ; les tâches correspondantes ont été refaites à la reprise.' % bad)
    L += ['- Alertes (z ≥ %.0f) : %d, dont FORTES (deux moitiés au rang ≤ 3, clé = vrai texte) : %d.'
          % (FLAG_Z, len(al), sum(1 for r in al if r.get('fort'))), '']
    if al:
        L += ['| z | livre | tâche | décalage | moitiés (z, rang) | clé | forte |', '|---|---|---|---|---|---|---|']
        for r in sorted(al, key=lambda r: -r['top'][0][1]):
            L.append('| %.1f | %s | %s | %d | %s | %s | %s |' % (r['top'][0][1], r['book'], r['task'], r['top'][0][0],
                                                              r.get('halves'), r.get('key_quality'), 'OUI' if r.get('fort') else 'non'))
    L += ['', 'Une alerte n\'est PAS une solution : retrouver l\'alphabet, lire un anglais propre, ré-encoder jusqu\'au '
          'chiffré exact, puis faire vérifier par la communauté.']
    open(os.path.join(OUT, 'REPORT%s.md' % N), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('écrit', os.path.join(OUT, 'REPORT%s.md' % N))


if __name__ == '__main__':
    report() if '--report' in sys.argv else main()
