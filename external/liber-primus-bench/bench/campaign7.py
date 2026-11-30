# -*- coding: utf-8 -*-
"""Campagne 7 : clés courantes AVEC interruptions tolérées (blockscan), alphabets quelconques.

  python campaign7.py --seq      suites de nombres (seqlib, 200 000 termes, mod 29 et mod 28)
  python campaign7.py --art      données de Cicada (bench/artifacts.py)
  python campaign7.py --artnum   complément : les listes de nombres de ces fichiers (variantes num29, num28)
  python campaign7.py            les livres des lots 1 à 4 (~77 000), reprise automatique, pause = fichier STOP
  python campaign7.py --report   rapport campaign/REPORT7.md

Par clé (2 translittérations × 2 sens pour un livre) : pour chaque forme (chaînée doublons sautés / consommés, z29)
  - « tout »   : z de la meilleure position si la clé est continue sur les 12 956 runes ;
  - « somme »  : somme, sur les 9 sections, du meilleur z de chaque section (la clé recommence à chaque section).
Une alerte n'est PAS une solution.
"""
import os, sys, re, json, time, signal, csv
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'campaign')
STOP = os.path.join(ROOT, 'STOP')
MODE = 'seq' if '--seq' in sys.argv else 'artnum' if '--artnum' in sys.argv else 'art2' if '--art2' in sys.argv else 'art' if '--art' in sys.argv else 'livres'
# --part k/n : n processus en parallèle, chacun prend les clés d'indice ≡ k (mod n) et écrit dans son propre fichier
PART = tuple(int(x) for x in sys.argv[sys.argv.index('--part') + 1].split('/')) if '--part' in sys.argv else (0, 1)
MODE = os.environ.get('LP_TAG', MODE)
RESULTS = os.path.join(OUT, 'results7_%s%s.jsonl' % (MODE, '_p%d' % PART[0] if PART[0] else ''))
LOG = os.path.join(OUT, 'campaign7_%s.log' % MODE)
BB = 300
Z_TOUT = 9.0          # seuils d'alerte (bruit mesuré : « tout » ≈ 4 à 5 ; voir controls7)
Z_SOMME = 8.0         # en écarts-types de la somme, par rapport aux autres clés déjà vues
FORMS = ('chain|skip', 'chain|consume', 'z29|skip')
_stop = False


def _sig(*a):
    global _stop
    _stop = True


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + ('[p%d] ' % PART[0] if PART[1] > 1 else '') + msg
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def summarize(res):
    """res de blockscan.scan -> {'tout': {forme: [décalage, z]}, 'somme': {forme: s}, 'sec': {forme: {section: [o, z]}}}"""
    tout, somme, sec = {}, {}, {}
    for f in FORMS:
        n, top = res.get('tout|' + f, (0, []))
        if top:
            tout[f] = top[0]
        d = {}
        for g, (n, top) in res.items():
            s, ff = g.split('|', 1)
            if ff == f and s != 'tout' and top:
                d[s] = top[0]
        if d:
            sec[f] = d; somme[f] = round(sum(v[1] for v in d.values()), 2)
    return dict(tout=tout, somme=somme, sec=sec)


def keys_seq():
    """Suites non périodiques seulement : une clé périodique (période ≤ 20 000) a un nombre fini de décalages, ce qui
    fausse le z ; elle est déjà exclue, interruptions rares comprises, par le test des diagonales (campagne 6, piste 1)."""
    import seqlib, keys2
    for name, v in seqlib.sequences(200_000).items():
        for m in (29, 28):
            k = (v.astype(np.int64) % m).astype(np.uint8)
            if keys2.period(k) is None and keys2.period(k[5000:]) is None:
                yield '%s_mod%d' % (name, m), {'num': k}
            else:
                log('%s_mod%d : périodique, sautée (couverte par la campagne 6)' % (name, m))


def keys_art():
    import artifacts
    for name, variants in artifacts.keys(artifacts.ROOTS2 if MODE.startswith('art2') else None):
        if MODE == 'artnum':                       # complément : seulement les listes de nombres
            variants = {k: v for k, v in variants.items() if k.startswith('num')}
        if variants:
            yield name, variants


def book_list():
    from campaign import list_books
    return [(c, p) for c, p in list_books() if c in ('lot1', 'lot2', 'lot3', 'lot4')]


def load_book(coll, path):
    import campaign4
    from campaign import to_runes
    text = open(path, 'rb').read().decode('utf-8', 'replace')
    if coll == 'lot4':
        text = campaign4.latinize(text)
    return {conv: to_runes(text, conv) for conv in ('gp', 'letters')}


def result_files():
    import glob
    base = os.path.join(OUT, 'results7_%s' % MODE)
    return [q for q in [base + '.jsonl'] + sorted(glob.glob(base + '_p[0-9]*.jsonl')) if os.path.exists(q)]


def done_set():
    d = set()
    for q in result_files():
        with open(q, 'rb') as f:
            for line in f:
                m = re.match(rb'\{"key": "([^"]+)"', line)
                if m:
                    d.add(m.group(1).decode())
    return d


def main():
    if '--report' in sys.argv:
        return report()
    import cupy as cp
    import gp, blockscan
    signal.signal(signal.SIGINT, _sig)
    if os.path.exists(STOP) and PART[0] == 0:
        os.remove(STOP)
    if PART[1] > 1:      # plusieurs processus sur la même carte : plafond de mémoire par processus (sinon les réserves de CuPy débordent)
        cp.get_default_memory_pool().set_limit(size=int(6.2e9 / PART[1]))
    corp = gp.unsolved_corpus()
    secs = {s: corp[s][1] for s in gp.UNSOLVED}
    prep, groups, span = blockscan.build(secs, BB)
    rs = np.random.default_rng(7)                       # chiffré mélangé : sert à trier les alertes (effet de la clé seule)
    prep0, groups0, _ = blockscan.build({s: [int(x) for x in rs.permutation(c)] for s, c in secs.items()}, BB)

    def triage(kk, kind, f, val):
        s0 = summarize(blockscan.scan(cp.asarray(kk), prep0, groups0, k=3))
        ref = s0['tout'].get(f, [0, 0.0])[1] if kind == 'tout' else s0['somme'].get(f, 0.0)
        return ref, bool((val - ref) >= (5.0 if kind == 'tout' else 25.0))

    done = done_set()
    if MODE == 'livres':
        items = [(os.path.relpath(p, ROOT).replace('\\', '/'), (c, p)) for c, p in book_list()]
    else:
        import itertools
        gen = keys_seq() if MODE == 'seq' else keys_art()
        items = itertools.islice(gen, PART[0], None, PART[1]) if MODE.startswith('art2') else [(n, v) for n, v in gen][PART[0]::PART[1]]
    if not MODE.startswith('art2'):
        pass
    log('campagne 7 (%s) : %s clés, %d déjà faites, blocs de %d, %d configurations' % (MODE, len(items) if hasattr(items, '__len__') else 'n', len(done), BB, prep[4]))
    t0 = time.time(); nd = 0
    run_sum = {}                                       # z de « somme » : par forme et par taille de clé
    out = open(RESULTS, 'a', encoding='utf-8')
    for name, payload in items:
        if name in done:
            continue
        if _stop or os.path.exists(STOP):
            log('pause demandée'); break
        variants = load_book(*payload) if MODE == 'livres' else payload
        rec = {'key': name, 'v': {}}
        for conv, k in variants.items():
            k = np.ascontiguousarray(k, dtype=np.uint8)
            if len(k) < 2500:
                continue
            for direction in (('fwd', 'rev') if MODE != 'seq' else ('fwd',)):
                kk = k if direction == 'fwd' else k[::-1].copy()
                s = summarize(blockscan.scan(cp.asarray(kk), prep, groups, k=3))
                s['n'] = len(kk)
                rec['v']['%s|%s' % (conv, direction)] = s
                for f, v in s['tout'].items():
                    if v[1] >= Z_TOUT:
                        ref, fort = triage(kk, 'tout', f, v[1])
                        s.setdefault('alertes', []).append(['tout', f, v[1], ref, fort])
                        log('*** ALERTE%s tout z=%.1f (chiffré mélangé : %.1f) %s %s|%s %s décalage %d : PAS une solution'
                            % (' FORTE' if fort else '', v[1], ref, name, conv, direction, f, v[0]))
                for f, v in s['somme'].items():
                    if len(s['sec'][f]) < 9:
                        continue
                    bk = (f, int(np.log2(len(kk))))            # le maximum du bruit croît avec la longueur de la clé
                    n, a, b = run_sum.setdefault(bk, [0, 0.0, 0.0])
                    if n >= 100:
                        mu = a / n; sd = max((b / n - mu * mu) ** 0.5, 1e-6)
                        if (v - mu) / sd >= Z_SOMME:
                            ref, fort = triage(kk, 'somme', f, v)
                            s.setdefault('alertes', []).append(['somme', f, v, ref, fort])
                            log('*** ALERTE%s somme=%.1f (z=%.1f ; chiffré mélangé : %.1f) %s %s|%s %s : PAS une solution'
                                % (' FORTE' if fort else '', v, (v - mu) / sd, ref, name, conv, direction, f))
                    run_sum[bk] = [n + 1, a + v, b + v * v]
        out.write(json.dumps(rec) + '\n'); out.flush()
        nd += 1
        if nd % 200 == 0:
            os.fsync(out.fileno())
            log('%d clés faites (%d au total) | %.0f s, %.2f s par clé' % (nd, nd + len(done), time.time() - t0, (time.time() - t0) / nd))
    out.close()
    if not (_stop or os.path.exists(STOP)):
        log('campagne 7 (%s) terminée : %d clés' % (MODE, nd + len(done)))
        report()


def report():
    rows = []
    for q in result_files():
        with open(q, encoding='utf-8') as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    tout, somme = [], {f: [] for f in FORMS}
    for r in rows:
        for vk, s in r['v'].items():
            for f, v in s['tout'].items():
                tout.append((v[1], r['key'], vk, f, v[0]))
            for f, v in s['somme'].items():
                if len(s['sec'][f]) == 9:
                    somme[f].append((v, r['key'], vk))
    L = ['# Campagne 7 (%s) : rapport' % MODE, '', 'Généré le %s.' % time.strftime('%Y-%m-%d %H:%M'), '',
         'Clés testées : %d. Balayage tolérant aux interruptions (blocs de %d symboles, glissement de ±1 cran entre blocs), '
         'alphabets quelconques, formes chaînée (doublons sautés ou consommés) et z29.' % (len(rows), BB), '']
    tout.sort(reverse=True)
    L += ['## Clé continue sur tout le texte', '- tests : %d ; z max %.2f ; à z ≥ %.0f : %d' % (
        len(tout), tout[0][0] if tout else 0, Z_TOUT, sum(t[0] >= Z_TOUT for t in tout)), '',
        '| z | clé | variante | forme | décalage |', '|---|---|---|---|---|']
    L += ['| %.2f | %s | %s | %s | %d |' % t for t in tout[:15]]
    L += ['', '## Clé qui recommence à chaque section (somme des 9 meilleurs z)']
    for f in FORMS:
        v = sorted(somme[f], reverse=True)
        if len(v) < 10:
            continue
        a = np.array([x[0] for x in v]); mu, sd = a.mean(), a.std() + 1e-9
        L += ['- %s : %d tests, moyenne %.1f, écart-type %.2f, max %.1f (z = %.1f)' % (f, len(v), mu, sd, a[0], (a[0] - mu) / sd)]
        L += ['  - %.1f (z = %.1f) %s %s' % (x[0], (x[0] - mu) / sd, x[1], x[2]) for x in v[:5]]
    L += ['', "Une alerte n'est PAS une solution : retrouver l'alphabet, lire un clair propre, ré-encoder jusqu'au chiffré exact, "
          'puis faire vérifier par la communauté.']
    p = os.path.join(OUT, 'REPORT7_%s.md' % MODE)
    open(p, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('écrit', p)


if __name__ == '__main__':
    main()
