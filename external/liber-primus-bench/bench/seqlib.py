# -*- coding: utf-8 -*-
"""Bibliothèque de suites de nombres (clés « mathématiques » dans le style de Cicada : nombres premiers, totient…).
Chaque suite est rendue modulo 812 (= 29 × 28), ce qui donne aussi bien la valeur mod 29 que mod 28.
sequences(n) -> dict nom -> np.int16 (n termes). Mise en cache dans cache/seqlib_<n>.npz.
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
MOD = 812


def _sieve(limit):
    s = np.ones(limit + 1, bool); s[:2] = False
    for i in range(2, int(limit ** 0.5) + 1):
        if s[i]:
            s[i * i::i] = False
    return s


def _phi_sigma_tau(n):
    phi = np.arange(n + 1, dtype=np.int64)
    sig = np.zeros(n + 1, np.int64); tau = np.zeros(n + 1, np.int64)
    for p in range(2, n + 1):
        if phi[p] == p:
            phi[p::p] -= phi[p::p] // p
    for d in range(1, n + 1):
        sig[d::d] += d; tau[d::d] += 1
    return phi, sig, tau


def _rec(n, a, b, f):
    out = np.zeros(n, np.int64); x, y = a, b
    for i in range(n):
        out[i] = x; x, y = y, f(x, y) % MOD
    return out


def sequences(n=200_000):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, 'seqlib_%d.npz' % n)
    if os.path.exists(path):
        z = np.load(path)
        return {k: z[k] for k in z.files}
    limit = max(3_000_000, n * 30)
    sv = _sieve(limit)
    pr = np.nonzero(sv)[0].astype(np.int64)
    assert len(pr) > n + 5
    idx = np.arange(1, n + 1, dtype=np.int64)
    phi, sig, tau = _phi_sigma_tau(n + 1)
    S = {}
    p = pr[:n]
    S['premiers'] = p
    S['premiers-1'] = p - 1
    S['premiers+1'] = p + 1
    S['premiers^2'] = (p % MOD) ** 2
    S['p(p-1)'] = (p % MOD) * ((p - 1) % MOD)
    S['ecarts_premiers'] = np.diff(pr[:n + 1])
    S['somme_premiers'] = np.cumsum(p % MOD)
    S['n*premier'] = (idx % MOD) * (p % MOD)
    S['premier-n'] = p - idx
    pi_n = np.cumsum(sv[:n + 1])[1:]
    S['pi(n)'] = pi_n.astype(np.int64)
    # p_{p_n} : il faut les premiers jusqu'à l'indice p_n (crible plus grand, à part)
    need = int(pr[n - 1])
    lim2 = int(need * (np.log(need) + np.log(np.log(need))) * 1.05) + 1000
    pr2 = np.nonzero(_sieve(lim2))[0].astype(np.int64)
    assert len(pr2) >= need
    S['premiers_d_indice_premier'] = pr2[pr[:n] - 1]
    del pr2
    rev = np.array([int(str(x)[::-1]) for x in pr[:n * 12].tolist()], dtype=np.int64)
    em = pr[:n * 12][(rev != pr[:n * 12]) & (rev <= limit) & sv[np.minimum(rev, limit)]]
    S['emirps'] = np.resize(em, n) if len(em) < n else em[:n]
    tw = pr[:-1][np.diff(pr) == 2]
    S['premiers_jumeaux'] = tw[:n] if len(tw) >= n else np.resize(tw, n)
    comp = np.nonzero(~sv)[0][2:]
    S['composes'] = comp[:n].astype(np.int64)
    S['totient(n)'] = phi[1:n + 1]
    S['sigma(n)'] = sig[1:n + 1]
    S['nb_diviseurs(n)'] = tau[1:n + 1]
    S['n-totient(n)'] = idx - phi[1:n + 1]
    S['somme_totient'] = np.cumsum(phi[1:n + 1] % MOD)
    S['n'] = idx
    S['n^2'] = (idx % MOD) ** 2
    S['n^3'] = (idx % MOD) ** 3
    S['triangulaires'] = np.cumsum(idx % MOD)
    S['3301n'] = 3301 * idx
    S['1033n'] = 1033 * idx
    S['fibonacci'] = _rec(n, 1, 1, lambda x, y: x + y)
    S['lucas'] = _rec(n, 2, 1, lambda x, y: x + y)
    S['2^n'] = _rec(n, 2, 4, lambda x, y: 2 * y)
    S['3^n'] = _rec(n, 3, 9, lambda x, y: 3 * y)
    f = np.zeros(n, np.int64); x = 1
    for i in range(n):
        x = (x * (i + 1)) % MOD; f[i] = x
    S['factorielle'] = f
    try:
        import keys2
        for c in ('pi', 'e', 'sqrt2', 'phi'):
            for b in (10, 29):
                d = keys2.constant_digits(c, b, n)
                S['%s_base%d' % (c, b)] = np.asarray(d, np.int64)
    except Exception as ex:                          # pas bloquant
        print('constantes ignorées :', ex)
    out = {k: (np.asarray(v, np.int64) % MOD).astype(np.int16)[:n] for k, v in S.items()}
    np.savez_compressed(path, **out)
    return out


if __name__ == '__main__':
    import time
    t = time.time(); s = sequences()
    for k, v in s.items():
        print('%-28s %7d %s' % (k, len(v), v[:10].tolist()))
    print(len(s), 'suites', round(time.time() - t), 's')
