# -*- coding: utf-8 -*-
"""Campagne 3 : mêmes 5 260 livres, nouvelles hypothèses (aucune testée dans les dépôts lus).

    python campaign3.py            lance ou reprend (fichier STOP à la racine = pause propre)
    python campaign3.py --report   écrit campaign/REPORT3.md

Passe 1 (rapide)
  cont : clé CONTINUE sur toutes les pages non résolues mises bout à bout (12 956 runes, p54-55 compris),
         un seul décalage, forme chaînée, doublon skip/consume.
  z29  : forme NON chaînée c = π1(p) + π2(k) mod 29, alphabets quelconques, section par section.
Passe 2 (longue)
  dec s: clé DÉCIMÉE, une lettre du livre sur s (s = 2..10), forme chaînée, section par section, skip/consume.

Piste « interruptions F » : pas de calcul GPU, voir REPORT3.md (pas d'excès de F dans le chiffré).
"""
import os, sys, json, time, signal
import numpy as np
import gp
from campaign import book_runes, list_books, CONVENTIONS, DIRECTIONS, CORPORA

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'campaign')
RESULTS = os.path.join(OUT, 'results3.jsonl')
LOG = os.path.join(OUT, 'campaign3.log')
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


def done_keys():
    keys = set()
    if os.path.exists(RESULTS):
        for line in open(RESULTS, encoding='utf-8'):
            try:
                keys.add(json.loads(line)['task'])
            except Exception:
                pass
    return keys


def passes():
    secs = {s: c for s, (_, c) in gp.unsolved_corpus().items()}
    big = {s: c for s, c in secs.items() if len(c) >= MIN_SECTION}
    allc = [x for c in secs.values() for x in c]          # pages dans l'ordre
    p1 = [('cont|chain|%s|ALL' % d, (allc, d, 'chain', 1)) for d in ('skip', 'consume')]
    p1 += [('z29|-|%s' % s, (c, 'skip', 'z29', 1)) for s, c in big.items()]
    p2 = [('dec%d|chain|%s|%s' % (st, d, s), (c, d, 'chain', st))
          for st in STEPS for d in ('skip', 'consume') for s, c in big.items()]
    return [('passe1', p1), ('passe2', p2)]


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
            k = cp.asarray(key if direction == 'fwd' else key[::-1].copy())
            lines = []
            for c0, prep in preps:
                idx = [i for i in todo if c0 <= i < c0 + CHUNK]
                if not idx:
                    continue
                t0 = time.time()
                summ = keyscan.summarize(keyscan.scan_multi(k, prep))
                dt = (time.time() - t0) / CHUNK
                for i in idx:
                    task = '%s|%s|%s|%s' % (h, conv, direction, cfgs[i][0])
                    cnt, mu, sd, top = summ[i - c0]
                    if cnt < 1000:
                        rec = {'task': task, 'skipped': 'livre trop court'}
                    else:
                        rec = {'task': task, 'n_offsets': cnt, 'mu': mu, 'sd': sd, 'top': top}
                        if top[0][1] >= FLAG_Z:
                            log("*** CANDIDAT z=%.1f %s (%s) décalage %d : à vérifier, ce n'est PAS une solution"
                                % (top[0][1], task, os.path.basename(path), top[0][0]))
                    rec.update(book=os.path.relpath(path, ROOT), seconds=round(dt, 3))
                    lines.append(json.dumps(rec) + '\n')
            with open(RESULTS, 'a', encoding='utf-8') as f:
                f.writelines(lines); f.flush(); os.fsync(f.fileno())
            n += len(todo)
    return n


def _load(path):
    return {conv: book_runes(path, conv) for conv in CONVENTIONS}


def main():
    import cupy as cp
    import keyscan
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(OUT, exist_ok=True)
    signal.signal(signal.SIGINT, _on_sigint)
    if os.path.exists(STOP):
        os.remove(STOP)
    done = done_keys()
    log('démarrage / reprise : %d tâches déjà faites' % len(done))
    books = list_books()
    pool = ThreadPoolExecutor(1)
    t0 = time.time()
    for pname, cfgs in passes():
        preps = [(c0, keyscan.prepare_multi([x for _, x in cfgs[c0:c0 + CHUNK]]))
                 for c0 in range(0, len(cfgs), CHUNK)]
        total = 0
        nxt = pool.submit(_load, books[0][1])
        for i, (coll, path) in enumerate(books):
            runes = nxt.result()
            if i + 1 < len(books):
                nxt = pool.submit(_load, books[i + 1][1])
            n = process_book(cp, keyscan, cfgs, preps, done, path, runes)
            if n is None:
                log('en pause'); return
            total += n
            if n and (i % 100 == 0 or i == len(books) - 1):
                log('%s : livre %d/%d (%s) | %d tâches, %.0f s' % (pname, i + 1, len(books), os.path.basename(path), total, time.time() - t0))
        log('%s terminée' % pname)
    log('campagne 3 terminée')
    report()


def report():
    rows = [json.loads(l) for l in open(RESULTS, encoding='utf-8') if l.strip()]
    ok = [r for r in rows if 'top' in r]
    by = {}
    for r in ok:
        piste = r['task'].split('|')[3]
        piste = 'dec' if piste.startswith('dec') else piste
        by.setdefault(piste, []).append(r)
    cands = [r for r in ok if r['top'][0][1] >= FLAG_Z]
    L = ['# Campagne 3 : rapport', '', 'Généré le %s.' % time.strftime('%Y-%m-%d %H:%M'), '',
         '## Hypothèses testées (toutes avec σ, τ ou π1, π2 quelconques, clé = un des livres)',
         '- **cont** : forme chaînée, clé continue sur les 12 956 runes non résolues (p0 à p55 bout à bout), un seul décalage.',
         '- **z29** : forme non chaînée c = π1(p) + π2(k) mod 29, section par section.',
         '- **dec** : forme chaînée, clé décimée (une lettre sur s, s = 2..10), section par section.',
         '- Clé lue à l\'endroit et à l\'envers, translittérations gp et letters, doublon skip/consume (chaîné).', '',
         '## Interruptions F (sans calcul)',
         'Dans les pages résolues, des F du clair passent en clair. Si c\'était le cas ici, le chiffré aurait un excès de F. '
         'Observé : 458 F sur 12 956 runes, pour 447 attendus au hasard (z = +0,5). Le mécanisme « F du clair recopiés tels quels » '
         'est donc absent à grande échelle. Quelques interruptions isolées restent possibles.', '',
         '## Bilan']
    for p, rs in sorted(by.items()):
        z = max(r['top'][0][1] for r in rs)
        L.append('- %s : %d tâches, %d livres, z max %.2f' % (p, len(rs), len({r['book'] for r in rs}), z))
    L += ['- Candidats (z ≥ %.0f) : %d.' % (FLAG_Z, len(cands)), '']
    for r in sorted(cands, key=lambda r: -r['top'][0][1]):
        L.append('- z %.1f %s %s décalage %d' % (r['top'][0][1], r['book'], r['task'], r['top'][0][0]))
    open(os.path.join(OUT, 'REPORT3.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('écrit', os.path.join(OUT, 'REPORT3.md'))


if __name__ == '__main__':
    report() if '--report' in sys.argv else main()
