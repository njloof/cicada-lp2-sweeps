# -*- coding: utf-8 -*-
"""Rune n-gram language model ("looks like English"), trained on English transliterated into
Gematria Primus. Training text: relikd's baseline-rune-stream.txt (War and Peace in runes, ~2.3M runes),
read as data only. The LP solved plaintext is NOT used for training, so it serves as held-out English.

score(ix) = mean log10 P(x_i | x_{i-n+1..i-1}) with additive smoothing; table cached as .npy.
"""
import os
import numpy as np
import gp

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
TRAIN = os.path.join(gp.RELIKD_DATA, 'baseline-rune-stream.txt')


def training_indices():
    with open(TRAIN, encoding='utf-8') as f:
        return np.array(gp.runes_to_idx(f.read()), dtype=np.int64)


def build(n=4, alpha=0.5):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, 'logp%d.npy' % n)
    if os.path.exists(path):
        return np.load(path)
    x = training_indices()
    code = np.zeros(len(x) - n + 1, dtype=np.int64)
    for j in range(n):
        code = code * gp.N + x[j:len(x) - n + 1 + j]
    counts = np.bincount(code, minlength=gp.N ** n).reshape(-1, gp.N).astype(np.float64)
    probs = (counts + alpha) / (counts.sum(1, keepdims=True) + alpha * gp.N)
    logp = np.log10(probs).astype(np.float32).reshape(-1)
    np.save(path, logp)
    return logp


class Scorer:
    def __init__(self, n=4):
        self.n = n
        self.logp = build(n)

    def score(self, ix):
        x = np.asarray(ix, dtype=np.int64)
        n = self.n
        if len(x) < n:
            return float('nan')
        code = np.zeros(len(x) - n + 1, dtype=np.int64)
        for j in range(n):
            code = code * gp.N + x[j:len(x) - n + 1 + j]
        return float(self.logp[code].mean())


if __name__ == '__main__':
    import random
    sc = Scorer()
    print('quadgram table entries:', sc.logp.size)
    rng = random.Random(1)
    for name in ['0_koan_1', '0_loss_of_divinity', '0_welcome']:
        from verify_solved import SOLUTIONS, decrypt
        spec = next(s for s in SOLUTIONS if s[0] == name)
        _, c = gp.load_page(name)
        p = decrypt(spec[1], spec[2], c)
        print('%-20s plaintext %.3f  ciphertext %.3f' % (name, sc.score(p), sc.score(c)))
    rnd = [rng.randrange(29) for _ in range(5000)]
    print('uniform random     %.3f' % sc.score(rnd))
    for s, (_, c) in gp.unsolved_corpus().items():
        print('unsolved %-10s %.3f' % (s, sc.score(c)))
