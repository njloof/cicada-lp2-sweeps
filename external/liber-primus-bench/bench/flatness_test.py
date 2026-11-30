# -*- coding: utf-8 -*-
"""Ciphertext-only flatness test for natural-language running keys (independent of the key corpus).

If plaintext p and key k are both natural-language rune streams, the cipher output
(c = p + k, c = k - p, or chain increments u = sigma(p) + tau(k) mod 28) has the distribution
conv(P, K), which is NOT uniform. The unsolved corpus is uniform to within sampling noise.
This script measures:
  * the observed normalised IoC of c (Z29) and of chain increments u (Z28), with the null sd
    from Monte Carlo on uniform streams of the same size;
  * the expected IoC under each running-key variant, by direct simulation on held-out English
    (War and Peace runes, plaintext and key taken from disjoint parts), including the
    skip-on-repeat rule (key letter skipped when it would make c_i == c_{i-1}) and F pass-through;
  * for the chain form, the MINIMUM excess over all letter bijections sigma (plaintext -> Z28)
    and tau (key rune -> Z28), found by hill climbing on the exact convolution formula.
"""
import random
import numpy as np
import gp, lm

rng = np.random.default_rng(3301)
X = lm.training_indices()
L = 12956


def nioc(v, n):
    c = np.bincount(v, minlength=n).astype(np.float64)
    m = c.sum()
    return n * (c * (c - 1)).sum() / (m * (m - 1))


def null_sd(n, size, trials=2000):
    vals = [nioc(rng.integers(0, n, size), n) for _ in range(trials)]
    return float(np.mean(vals)), float(np.std(vals))


def segment(start, size):
    return X[start:start + size]


def enc_additive(p, k, sign=+1, skip_repeat=False, beaufort=False):
    out, j, prev = [], 0, -1
    for x in p:
        while True:
            kk = k[j]; j += 1
            c = (kk - x) % 29 if beaufort else (x + sign * kk) % 29
            if not (skip_repeat and c == prev):
                break
        out.append(c); prev = c
    return np.array(out)


def main():
    # observed
    allc = np.concatenate([np.array(c) for _, c in gp.unsolved_corpus().values()])
    u_obs = []
    for _, c in gp.unsolved_corpus().values():
        u = gp.chain_increments(c)
        u_obs += [x for x in u if x >= 0]
    u_obs = np.array(u_obs)
    m29, s29 = null_sd(29, len(allc))
    m28, s28 = null_sd(28, len(u_obs))
    o29, o28 = nioc(allc, 29), nioc(u_obs, 28)
    print('OBSERVED   IoC(c, Z29) = %.4f  (uniform null %.4f +- %.4f)  z = %+.1f' % (o29, m29, s29, (o29 - m29) / s29))
    print('OBSERVED   IoC(u, Z28) = %.4f  (uniform null %.4f +- %.4f)  z = %+.1f   [%d increments]' % (o28, m28, s28, (o28 - m28) / s28, len(u_obs)))
    print()

    # simulations of additive / Beaufort running keys on disjoint English
    print('SIMULATED running key, English plaintext + English key (10 trials, %d runes each):' % L)
    variants = [
        ('Vigenere c=p+k', dict()),
        ('Vigenere c=p-k', dict(sign=-1)),
        ('Beaufort c=k-p', dict(beaufort=True)),
        ('Vigenere + skip-on-repeat', dict(skip_repeat=True)),
        ('Beaufort + skip-on-repeat', dict(beaufort=True, skip_repeat=True)),
    ]
    for name, kw in variants:
        iocs, dbl = [], []
        for t in range(10):
            a = int(rng.integers(0, len(X) // 2 - 3 * L))
            b = int(rng.integers(len(X) // 2, len(X) - 3 * L))
            c = enc_additive(segment(a, L), segment(b, 3 * L), **kw)
            iocs.append(nioc(c, 29)); dbl.append(gp.doublet_rate(list(c)))
        mi = np.mean(iocs)
        print('  %-28s IoC %.4f  -> %5.1f sd above observed-null; doublets %.2f%%' % (
            name, mi, (mi - m29) / s29, 100 * np.mean(dbl)))
    print()

    # chain form: minimum excess over sigma, tau
    P = np.bincount(X, minlength=29).astype(np.float64); P /= P.sum()
    Pn = P[:28] / P[:28].sum()                      # non-EA plaintext letters (EA -> doublet)
    K = P.copy()                                     # key unigram = English runes (29 symbols)

    def excess(sig, tau):
        a = np.zeros(28); b = np.zeros(28)
        np.add.at(a, sig, Pn); np.add.at(b, tau, K)
        q = np.real(np.fft.ifft(np.fft.fft(a) * np.fft.fft(b)))
        return 28 * (q ** 2).sum() - 1.0             # = expected normalised IoC - 1

    best = None
    for restart in range(30):
        sig = np.array(random.Random(restart).sample(range(28), 28))
        tau = np.array(random.Random(1000 + restart).sample(range(28), 28) + [random.Random(restart).randrange(28)])
        cur = excess(sig, tau)
        improved = True
        while improved:
            improved = False
            for arr in (sig, tau):
                for i in range(len(arr)):
                    for j in range(i + 1, len(arr)):
                        arr[i], arr[j] = arr[j], arr[i]
                        e = excess(sig, tau)
                        if e < cur - 1e-12:
                            cur = e; improved = True
                        else:
                            arr[i], arr[j] = arr[j], arr[i]
            # also try moving the 29th key rune (the collision) to every class
            for v in range(28):
                old = tau[28]; tau[28] = v
                e = excess(sig, tau)
                if e < cur - 1e-12:
                    cur = e; improved = True
                else:
                    tau[28] = old
        if best is None or cur < best:
            best = cur
    exp_ioc = 1.0 + best * (1 - 1.0 / len(u_obs))
    print('CHAIN u = sigma(p) + tau(k) mod 28, English p and English key:')
    print('  minimum expected IoC(u) over all sigma, tau found = %.4f  -> %.1f sd above uniform null'
          % (1 + best, best / s28))
    print('  (identity sigma/tau for reference: %.4f)' % (1 + excess(np.arange(28), np.r_[np.arange(28), 0])))


if __name__ == '__main__':
    main()
