# -*- coding: utf-8 -*-
"""Contrôle campagne 5 : comme controls4.py, mais la clé est un livre NON anglais du lot 4 (accents retirés).
doit déclencher une ALERTE FORTE au bon décalage ; un chiffré aléatoire ne doit rien déclencher."""
import os, sys; sys.argv.append("--c5")
import numpy as np, cupy as cp
import gp, lm, keyscan, campaign4
from campaign import list_books

campaign4.RESULTS = os.path.join(campaign4.OUT, 'controls5.jsonl')
campaign4.LOG = os.path.join(campaign4.OUT, 'controls5.log')
for f in (campaign4.RESULTS, campaign4.LOG):
    if os.path.exists(f): os.remove(f)
rng = np.random.default_rng(44)
X = lm.training_indices()
path = max((os.path.join(campaign4.LOT, f) for f in os.listdir(campaign4.LOT) if f.endswith('.txt')), key=os.path.getsize)
print('clé :', path, open(path, encoding='utf-8').read(400).replace(chr(10), ' ')[:300])
runes = campaign4.load(path)
key = runes['gp'][1]

def flat(L):
    cn = [int(rng.integers(29))]
    for _ in range(L - 1):
        cn.append((cn[-1] + (0 if rng.random() < 86 / 12955 else int(rng.integers(1, 29)))) % 29)
    return cn

cfgs, truth = [], {}
for name, L, form, dbl, step in [('ctl_A', 729, 'chain', 'skip', 1), ('ctl_cont', 12956, 'chain', 'consume', 1),
                                  ('ctl_z29', 1000, 'z29', 'skip', 1), ('ctl_dec4', 729, 'chain', 'skip', 4),
                                  ('ctl_dec9', 1500, 'chain', 'consume', 9)]:
    p = X[rng.integers(0, len(X) - L):][:L].tolist()
    off = int(rng.integers(0, len(key) - step * 2 * L - 10))
    k = key[off::step][:2 * L].tolist()
    if form == 'chain':
        c = keyscan.chain_encrypt_perm(p, k, list(rng.permutation(28)) + [0], list(rng.permutation(29) % 28), int(rng.integers(29)), doublets=dbl)
        truth[name] = off + step
    else:
        pi1, pi2 = rng.permutation(29), rng.permutation(29)
        c = [int((pi1[a] + pi2[b]) % 29) for a, b in zip(p, k)]; truth[name] = off
    cfgs.append((name, (c, dbl, form, step)))
    cfgs.append((name + '_bruit', (flat(L), dbl, form, step)))
preps = [(0, keyscan.prepare_multi([x for _, x in cfgs]))]
campaign4.process_book(cp, keyscan, cfgs, preps, set(), path, {'gp': runes['gp'], 'letters': runes['letters']})
import json
for l in open(campaign4.RESULTS, encoding='utf-8'):
    r = json.loads(l)
    t = r['task'].split('|')
    if t[1] != 'gp' or t[2] != 'fwd':
        continue
    name = t[3]
    ok = (r['top'][0][0] == truth[name]) if name in truth else None
    print('%-15s z=%6.1f trouvé=%s alerte=%s forte=%s moitiés=%s' % (name, r['top'][0][1], ok, r['top'][0][1] >= 9, r.get('fort'), r.get('halves')))
