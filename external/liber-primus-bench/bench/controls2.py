# -*- coding: utf-8 -*-
"""Contrôles de la campagne B : on cache une clé connue, le scan doit la retrouver (z, rang)."""
import numpy as np
import cupy as cp
import gp, lm, keys2, keyscan, campaign2

X = lm.training_indices()
rng = np.random.default_rng(7)
SIZES = {s: len(c) for s, (_, c) in gp.unsolved_corpus().items() if len(c) >= 729}
lp = {n: (k, cyc) for n, k, cyc in keys2.lp_keys('p0-2')}
num = {n: (k, cyc) for n, k, cyc in keys2.numeric_keys()}
TESTS = [('fibonacci_mod29', num), ('fibonacci_mod28', num), ('primes_mod29', num)]

for name, src in TESTS:
    k, cyc = src[name]
    for L in (min(SIZES.values()), max(SIZES.values())):
        for dbl in ('skip', 'consume'):
            p = X[rng.integers(0, len(X) - L):][:L].tolist()
            off = int(rng.integers(0, len(k) - (0 if cyc else 2 * L)))
            kk = np.tile(k, 4 * L // len(k) + 2)[off:off + 2 * L] if cyc else k[off:off + 2 * L]
            sigma = list(rng.permutation(28)) + [0]
            tau = list(rng.permutation(29) % 28)
            c = keyscan.chain_encrypt_perm(p, kk.tolist(), sigma, tau, int(rng.integers(29)), doublets=dbl)
            r = campaign2.run_task(cp, keyscan, name, k, cyc, c, dbl, rng)
            true = (off + 1) % len(k) if cyc else off + 1
            found = r['top'][0][0]
            # nul : flux aléatoire de même taille
            cn = [int(rng.integers(29))]
            for _ in range(L - 1):
                cn.append((cn[-1] + (0 if rng.random() < 86 / 12955 else int(rng.integers(1, 29)))) % 29)
            rn = campaign2.run_task(cp, keyscan, name, k, cyc, cn, dbl, rng)
            print('%-22s L=%4d %-7s vrai=%s z=%5.1f | nul z max=%4.1f'
                  % (name, L, dbl, 'OK ' if found == true else 'RATÉ', r['top'][0][1], rn['top'][0][1]), flush=True)
