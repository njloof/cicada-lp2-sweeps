# -*- coding: utf-8 -*-
"""Positive and null controls for keyscan.py, at the real section sizes.

Key corpus for the controls: second half of War and Peace (runes). Plaintext: first half
(disjoint text) - never the LP ciphertext. For each real section length L:
  positive: English plaintext of length L, chain-encrypted with key at a random offset and random
            sigma/tau -> the scan over ALL offsets must rank the true offset first;
  null:     a uniform random chain stream of length L with 86/12956 doublet rate -> max score
            over all offsets gives the family-wise noise ceiling.
"""
import time, random
import numpy as np
import cupy as cp
import gp, lm, keyscan

X = lm.training_indices()
half = len(X) // 2
KEY = cp.asarray(X[half:].astype(np.uint8))
SIZES = {s: len(c) for s, (_, c) in gp.unsolved_corpus().items()}


def run(form='chain', doublets='skip', seed=1):
    rng = random.Random(seed)
    print('form=%s doublets=%s  key corpus %d runes (= offsets scanned per test)' % (form, doublets, KEY.size))
    for name, L in sorted(SIZES.items(), key=lambda t: t[1]):
        a = rng.randrange(0, half - 2 * L)
        p = X[a:a + L].tolist()
        off = rng.randrange(0, KEY.size - 2 * L)
        sigma = rng.sample(range(28), 28) + [0]
        tau = rng.sample(range(28), 28) + [rng.randrange(28)]
        k = X[half + off: half + off + 2 * L].tolist()
        if form == 'chain':
            c = keyscan.chain_encrypt_perm(p, k, sigma, tau, rng.randrange(29), doublets=doublets)
            c = c  # c[0] is used as anchor: drop first increment by prepending c0? keep simple:
        else:
            pi1 = rng.sample(range(29), 29); pi2 = rng.sample(range(29), 29)
            c = [(pi1[x] + pi2[kk]) % 29 for x, kk in zip(p, k)]
        t0 = time.time()
        s = keyscan.scan(KEY, c, form, doublets)
        cp.cuda.Stream.null.synchronize()
        dt = time.time() - t0
        # the chain prepare() drops the first rune (no predecessor) -> true offset shifts by 1
        true_off = off + (1 if form == 'chain' else 0)
        sc = s.get()
        valid = sc[sc > 0]
        mu, sd = valid.mean(), valid.std()
        rank = int((sc > sc[true_off]).sum()) + 1
        second = np.partition(sc, -2)[-2] if rank == 1 else sc.max()
        # null: random flat stream with the observed doublet rate
        nrng = np.random.default_rng(seed)
        cn = [int(nrng.integers(29))]
        for _ in range(L - 1):
            cn.append((cn[-1] + (0 if nrng.random() < 86 / 12955 else int(nrng.integers(1, 29)))) % 29)
        sn = keyscan.scan(KEY, cn, form, doublets).get()
        sn = sn[sn > 0]
        print('  L=%5d (%-7s) true z=%7.1f rank=%d  best wrong z=%5.1f | null max z=%5.1f | %.2fs for %.1fM offsets'
              % (L, name, (sc[true_off] - mu) / sd, rank, (second - mu) / sd,
                 (sn.max() - sn.mean()) / sn.std(), dt, KEY.size / 1e6))


if __name__ == '__main__':
    for form, dbl in [('chain', 'skip'), ('chain', 'consume'), ('z29', 'skip')]:
        run(form, dbl)
        print()
