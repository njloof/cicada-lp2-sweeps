# -*- coding: utf-8 -*-
"""Clés de la campagne B (après la campagne A).

Option 1 : le Liber Primus comme clé (texte clair des pages résolues, chiffré des pages résolues,
           chiffré des autres sections non résolues), lu à l'endroit et à l'envers, en boucle.
Option 3 : suites de nombres (premiers, totient, écarts de premiers, Fibonacci, décimales de pi, e,
           racine de 2, nombre d'or, en base 10 et en base 29), réduites mod 29 et mod 28.

Chaque clé = (nom, tableau uint8 de symboles 0..28, cyclique?). Le détecteur keyscan est invariant
à toute bijection des symboles de clé : une clé « nombre mod 29 » couvre donc toute façon de
transformer ce nombre en rune par une table fixe.
"""
import math
import numpy as np
import gp

SOLVED = ['0_warning', '0_welcome', '0_wisdom', '0_koan_1', '0_loss_of_divinity',
          'jpg107-167', 'jpg229', 'p56_an_end', 'p57_parable']
SOLVED_KEYS = {'0_warning': ('atbash', {}), '0_welcome': ('vig', {'key': 'DIVINITY', 'F': [4, 5, 6, 7, 10, 11, 14, 18, 20, 21, 25]}),
               '0_wisdom': ('plain', {}), '0_koan_1': ('atbash_shift', {'shift': 3}),
               '0_loss_of_divinity': ('plain', {}), 'jpg107-167': ('vig', {'key': 'FIRFUMFERENFE', 'F': [2, 3]}),
               'jpg229': ('plain', {}), 'p56_an_end': ('totient', {'F': [4]}), 'p57_parable': ('plain', {})}
NDIG = 200_000


# ------------------------------------------------------------------ option 1
def lp_keys(section):
    import verify_solved as vs
    plain, ciph = [], []
    for n in SOLVED:
        _, c = gp.load_page(n)
        m, spec = SOLVED_KEYS[n]
        plain += vs.decrypt(m, spec, c); ciph += list(c)
    others = []
    for s, (_, c) in gp.unsolved_corpus().items():
        if s != section:
            others += list(c)
    out = []
    for name, k in (('lp_solved_plain', plain), ('lp_solved_cipher', ciph), ('lp_other_unsolved', others)):
        k = np.array(k, np.uint8)
        out.append((name + '_fwd', k, True))
        out.append((name + '_rev', k[::-1].copy(), True))
    return out


# ------------------------------------------------------------------ option 3
def primes(n_count):
    lim = int(n_count * (math.log(n_count) + math.log(math.log(n_count)))) + 100
    sieve = np.ones(lim, bool); sieve[:2] = False
    for i in range(2, int(lim ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = False
    return np.nonzero(sieve)[0][:n_count].astype(np.int64)


def totients(n):
    phi = np.arange(n + 1, dtype=np.int64)
    for p in range(2, n + 1):
        if phi[p] == p:
            phi[p::p] -= phi[p::p] // p
    return phi[1:]


def _pi_scaled(d):
    """floor(pi * 10^d), Chudnovsky en entiers Python."""
    C3 = 640320 ** 3 // 24

    def bs(a, b):
        if b - a == 1:
            if a == 0:
                P = Q = 1
            else:
                P = (6 * a - 5) * (2 * a - 1) * (6 * a - 1); Q = a * a * a * C3
            T = P * (13591409 + 545140134 * a)
            return P, Q, -T if a & 1 else T
        m = (a + b) // 2
        P1, Q1, T1 = bs(a, m); P2, Q2, T2 = bs(m, b)
        return P1 * P2, Q1 * Q2, T1 * Q2 + P1 * T2
    n = d // 14 + 2
    P, Q, T = bs(0, n)
    one = 10 ** (d + 10)
    return (Q * 426880 * math.isqrt(10005 * one * one)) // T // 10 ** 10


def _e_scaled(d):
    one = 10 ** (d + 10); s, t, k = 0, one, 0
    while t:
        s += t; k += 1; t //= k
    return s // 10 ** 10


def _digits(x, base, count):
    """Les `count` derniers chiffres de x en base `base` (diviser pour régner)."""
    out = []

    def rec(v, n):
        if n <= 2000:
            ds = []
            for _ in range(n):
                v, r = divmod(v, base); ds.append(r)
            out.extend(reversed(ds)); return
        h = n // 2
        hi, lo = divmod(v, base ** h)
        rec(hi, n - h); rec(lo, h)
    rec(x % base ** count, count)
    return np.array(out, np.int64)


def constant_digits(name, base, count=NDIG):
    """Chiffres après la virgule de la constante, en base 10 ou 29."""
    d = int(count * math.log10(base)) + 30
    one = 10 ** d
    if name == 'pi':
        x = _pi_scaled(d)
    elif name == 'e':
        x = _e_scaled(d)
    elif name == 'sqrt2':
        x = math.isqrt(2 * one * one)
    elif name == 'phi':
        x = (one + math.isqrt(5 * one * one)) // 2
    frac = x % one
    return _digits(frac * base ** count // one, base, count)


def period(k, max_p=20000):
    """Plus petite période de k (à partir du début), ou None."""
    for p in range(1, max_p):
        if np.array_equal(k[p:p + 3 * max_p], k[:min(3 * max_p, len(k) - p)]):
            return p
    return None


def numeric_keys():
    n = 2_000_000
    pr = primes(n)
    phi = totients(n)
    fib = [0, 1]
    for _ in range(n):
        fib.append((fib[-1] + fib[-2]) % (29 * 28 * 2))
    fib = np.array(fib[1:n + 1], np.int64)
    seqs = {'primes': pr, 'primes_minus_1': pr - 1, 'prime_gaps': np.diff(pr),
            'totient_n': phi, 'fibonacci': fib}
    out = []
    for name, v in seqs.items():
        for m in (29, 28):
            k = (v % m).astype(np.uint8)
            per = period(k)
            if per:   # suite périodique (ex. Fibonacci) : une période, lue en boucle
                out.append(('%s_mod%d' % (name, m), k[:per].copy(), True))
            else:
                out.append(('%s_mod%d' % (name, m), k, False))
    for c in ('pi', 'e', 'sqrt2', 'phi'):
        out.append(('%s_base10' % c, constant_digits(c, 10).astype(np.uint8), False))
        out.append(('%s_base29' % c, constant_digits(c, 29).astype(np.uint8), False))
    return out


if __name__ == '__main__':
    import time
    t = time.time()
    for name, k, cyc in numeric_keys():
        print('%-22s %8d  %s' % (name, len(k), k[:12].tolist()))
    print('%.0f s' % (time.time() - t))
    print('pi base10 attendu 1415926535897932384 ->', ''.join(map(str, constant_digits('pi', 10, 30)[:19])))
