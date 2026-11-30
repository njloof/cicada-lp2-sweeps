# -*- coding: utf-8 -*-
"""Campagne B : même chiffrement chaîné que la campagne A, avec d'autres clés (voir keys2.py).

    python campaign2.py            lance ou reprend (fichier STOP à la racine = pause propre)
    python campaign2.py --report   écrit campaign/REPORT2.md

Ordre : option 1 (Liber Primus comme clé), puis option 3 (suites de nombres).
Tâche = 1 clé x 1 convention de doublon x 1 section ; résultats dans campaign/results2.jsonl.
Clés courtes et cycliques (option 1) : le nul vient de 30 mélanges aléatoires de la même clé.
"""
import os, sys, json, time
import numpy as np
import gp, keys2

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'campaign')
RESULTS = os.path.join(OUT, 'results2.jsonl')
LOG = os.path.join(OUT, 'campaign2.log')
STOP = os.path.join(ROOT, 'STOP')
FLAG_Z = 9.0
MIN_SECTION = 729
DOUBLETS = ('skip', 'consume')
N_SHUFFLE = 30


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


def cyclic_scores(cp, keyscan, k, c, dbl):
    """Scores des len(k) décalages d'une clé lue en boucle."""
    need = len(k) + 2 * len(c) + 10
    rep = np.tile(k, need // len(k) + 1)
    return keyscan.scan(cp.asarray(rep), c, 'chain', dbl).get()[:len(k)]


def is_candidate(r):
    """z >= 9 ; clé courte en boucle : z >= max(5, plafond du nul + 2)."""
    if 'top' not in r:
        return False
    z = r['top'][0][1]
    return z >= FLAG_Z or ('null_max_z' in r and z >= max(5.0, r['null_max_z'] + 2))


def run_task(cp, keyscan, name, k, cyclic, c, dbl, rng):
    if cyclic:
        s = cyclic_scores(cp, keyscan, k, c, dbl)
        null = np.concatenate([cyclic_scores(cp, keyscan, rng.permutation(k), c, dbl) for _ in range(N_SHUFFLE)])
        mu, sd = float(null.mean()), float(null.std())
        nmax = float((null.max() - mu) / sd)
    else:
        s = keyscan.scan(cp.asarray(k), c, 'chain', dbl).get()
        v = s[s > 0]
        if v.size < 1000:
            return {'skipped': 'clé trop courte'}
        mu, sd = float(v.mean()), float(v.std()); nmax = None
    top = np.argsort(s)[-5:][::-1]
    rec = {'n_offsets': int((s > 0).sum()), 'mu': mu, 'sd': sd,
           'top': [[int(o), round((float(s[o]) - mu) / sd, 2)] for o in top]}
    if nmax is not None:
        rec['null_max_z'] = round(nmax, 2)
    return rec


def main():
    import cupy as cp
    import keyscan
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(STOP):
        os.remove(STOP)
    sections = {s: c for s, (_, c) in gp.unsolved_corpus().items() if len(c) >= MIN_SECTION}
    done = done_keys()
    log('démarrage / reprise : %d tâches déjà faites' % len(done))
    rng = np.random.default_rng(3301)
    numeric = None
    for option in ('lp', 'num'):
        for sec, c in sections.items():
            if option == 'lp':
                keys = keys2.lp_keys(sec)
            else:
                numeric = numeric or keys2.numeric_keys()
                keys = numeric
            for name, k, cyclic in keys:
                for dbl in DOUBLETS:
                    task = '%s|%s|%s' % (name, dbl, sec)
                    if task in done:
                        continue
                    if os.path.exists(STOP):
                        log('en pause'); return
                    t0 = time.time()
                    rec = {'task': task, 'option': option}
                    rec.update(run_task(cp, keyscan, name, k, cyclic, c, dbl, rng))
                    rec['seconds'] = round(time.time() - t0, 2)
                    if is_candidate(rec):
                        log("*** CANDIDAT z=%.1f %s décalage %d : à vérifier, ce n'est PAS une solution"
                            % (rec['top'][0][1], task, rec['top'][0][0]))
                    with open(RESULTS, 'a', encoding='utf-8') as f:
                        f.write(json.dumps(rec) + '\n'); f.flush(); os.fsync(f.fileno())
            log('section finie : option %s, %s' % (option, sec))
    log('campagne B terminée')
    report()


def report():
    rows = [json.loads(l) for l in open(RESULTS, encoding='utf-8') if l.strip()]
    ok = [r for r in rows if 'top' in r]
    cands = [r for r in ok if is_candidate(r)]
    L = ['# Campagne B : rapport', '', 'Généré le %s.' % time.strftime('%Y-%m-%d %H:%M'), '',
         '## Hypothèse testée',
         'Même chiffrement chaîné que la campagne A, avec σ et τ quelconques. La clé est :',
         '- option 1 : le texte clair des pages résolues, le chiffré des pages résolues, ou le chiffré des autres '
         'sections non résolues. Lue à l\'endroit et à l\'envers, en boucle, à partir de n\'importe quel point ;',
         '- option 3 : une suite de nombres réduite mod 29 ou mod 28 (premiers, premiers − 1, écarts de premiers, '
         'totient, Fibonacci), ou les décimales de π, e, √2 ou φ en base 10 ou 29, à partir de n\'importe quel rang. '
         'Toute table fixe nombre → rune est couverte.', '',
         '## Hors de portée',
         '- Section p54-55 (308 runes) : puissance insuffisante.',
         '- F-interruptions, clé qui saute des positions, suites non listées.', '',
         '## Bilan',
         '- %d tâches, candidats (z ≥ %.0f, ou clé courte : z ≥ plafond du nul + 2) : %d.' % (len(ok), FLAG_Z, len(cands)), '',
         '| tâche | z max | décalage | plafond du nul |', '|---|---|---|---|']
    for r in sorted(ok, key=lambda r: -r['top'][0][1]):
        L.append('| %s | %.1f | %d | %s |' % (r['task'], r['top'][0][1], r['top'][0][0], r.get('null_max_z', '—')))
    open(os.path.join(OUT, 'REPORT2.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('écrit', os.path.join(OUT, 'REPORT2.md'))


if __name__ == '__main__':
    report() if '--report' in sys.argv else main()
