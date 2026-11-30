# -*- coding: utf-8 -*-
"""Contrôles de la campagne 3 : clé cachée retrouvée (rang 1, z) et plafond du bruit, par piste."""
import numpy as np, cupy as cp
import gp, lm, keyscan

X = lm.training_indices(); half = len(X) // 2
KEY = X[half:].astype(np.uint8); KG = cp.asarray(KEY)
rng = np.random.default_rng(11)
secs = {s: len(c) for s, (_, c) in gp.unsolved_corpus().items()}

def flat(L):
    cn = [int(rng.integers(29))]
    for _ in range(L - 1):
        cn.append((cn[-1] + (0 if rng.random() < 86 / 12955 else int(rng.integers(1, 29)))) % 29)
    return cn

def test(label, L, form, dbl, step):
    p = X[rng.integers(0, half - L):][:L].tolist()
    off = int(rng.integers(0, len(KEY) - step * 2 * L - 10))
    k = KEY[off::step][:2 * L].tolist()
    if form == 'chain':
        sigma = list(rng.permutation(28)) + [0]; tau = list(rng.permutation(29) % 28)
        c = keyscan.chain_encrypt_perm(p, k, sigma, tau, int(rng.integers(29)), doublets=dbl)
        true = off + step
    else:
        pi1 = rng.permutation(29); pi2 = rng.permutation(29)
        c = [int((pi1[a] + pi2[b]) % 29) for a, b in zip(p, k)]
        true = off
    s = keyscan.summarize(keyscan.scan_multi(KG, keyscan.prepare_multi([(c, dbl, form, step), (flat(L), dbl, form, step)])))
    (_, _, _, top), (_, _, _, ntop) = s
    print('%-22s L=%5d  trouvé=%s  z=%6.1f | bruit z max=%4.1f' % (label, L, 'OUI' if top[0][0] == true else 'NON', top[0][1], ntop[0][1]), flush=True)

test('cont skip', 12956, 'chain', 'skip', 1)
test('cont consume', 12956, 'chain', 'consume', 1)
for L in (729, 3008):
    test('z29', L, 'z29', 'skip', 1)
for st in (2, 5, 10):
    for L in (729, 3008):
        test('dec%d skip' % st, L, 'chain', 'skip', st)
    test('dec%d consume' % st, 729, 'chain', 'consume', st)
