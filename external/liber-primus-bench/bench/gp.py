# -*- coding: utf-8 -*-
"""Gematria Primus: alphabet, parsing, conversions and the cipher families used by the bench.

Everything works on rune indices 0..28 (Gematria Primus order).
Data files under ../untrusted are READ as text only; no code from there is imported.
"""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNTRUSTED = os.path.join(ROOT, 'untrusted')
PAGES = os.path.join(UNTRUSTED, 'relikd_LiberPrayground', 'pages')
RELIKD_DATA = os.path.join(UNTRUSTED, 'relikd_LiberPrayground', 'data')

RUNES = 'ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ'
LETTERS = ['F', 'U', 'TH', 'O', 'R', 'C', 'G', 'W', 'H', 'N', 'I', 'J', 'EO', 'P', 'X',
           'S', 'T', 'B', 'E', 'M', 'L', 'NG', 'OE', 'D', 'A', 'AE', 'Y', 'IO', 'EA']
PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73,
          79, 83, 89, 97, 101, 103, 107, 109]
N = 29
F = 0
R2I = {r: i for i, r in enumerate(RUNES)}
ALIASES = {'V': 'U', 'K': 'C', 'Z': 'S', 'Q': 'C', 'IA': 'IO', 'ING': 'NG'}
MULTI = sorted(set([l for l in LETTERS if len(l) > 1] + ['IA', 'ING']), key=len, reverse=True)
SEPS = {'•': ' ', '⁘': '.', '⁚': ',', '⁖': ';', '⁜': '#'}

UNSOLVED = ['p0-2', 'p3-7', 'p8-14', 'p15-22', 'p23-26', 'p27-32', 'p33-39', 'p40-53', 'p54-55']


# ---------------------------------------------------------------- conversions
def runes_to_idx(s):
    return [R2I[c] for c in s if c in R2I]


def idx_to_runes(ix):
    return ''.join(RUNES[i] for i in ix)


def idx_to_latin(ix):
    return ''.join(LETTERS[i] for i in ix)


def latin_to_idx(text, ing_as_ng=False):
    """English/Runeglish -> indices, greedy longest match. 'QU'->'CW'.
    ing_as_ng=False keeps 'ING' as I+NG (as the solved pages print 'THNGS' for I-NG? no: they
    print NG for the NG rune); the default treats ING as I,NG."""
    out = []
    multi = MULTI if ing_as_ng else [m for m in MULTI if m != 'ING']
    for t in re.findall(r'[A-Z]+', text.upper().replace('QU', 'CW')):
        i = 0
        while i < len(t):
            hit = next((m for m in multi if t.startswith(m, i)), t[i])
            i += len(hit)
            hit = ALIASES.get(hit, hit)
            if hit not in LETTERS:
                raise ValueError('cannot map %r' % hit)
            out.append(LETTERS.index(hit))
    return out


# ---------------------------------------------------------------- pages
def parse(raw):
    """Tokens: ('r', idx) rune, ('w', ch) separator, ('o', ch) other. Newlines are line wraps."""
    toks = []
    for c in raw:
        if c in R2I:
            toks.append(('r', R2I[c]))
        elif c in SEPS:
            toks.append(('w', SEPS[c]))
        elif c in '\r\n':
            continue
        else:
            toks.append(('o', c))
    return toks


def load_page(name):
    with open(os.path.join(PAGES, name + '.txt'), encoding='utf-8') as f:
        toks = parse(f.read())
    return toks, [v for k, v in toks if k == 'r']


def words(toks):
    out, cur = [], []
    for k, v in toks:
        if k == 'r':
            cur.append(v)
        elif cur:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def render(toks, ix):
    out, j = [], 0
    for k, v in toks:
        if k == 'r':
            out.append(LETTERS[ix[j]]); j += 1
        else:
            out.append(v)
    return ''.join(out)


def unsolved_corpus():
    """dict section -> (toks, idx) for the 9 unsolved sections."""
    return {s: load_page(s) for s in UNSOLVED}


# ---------------------------------------------------------------- ciphers (decrypt unless noted)
def interrupt_positions(ix, rune, occurrences):
    """Positions of the given 1-based occurrences of `rune` in ix (pass-throughs)."""
    occ, n, pos = set(occurrences), 0, set()
    for p, v in enumerate(ix):
        if v == rune:
            n += 1
            if n in occ:
                pos.add(p)
    return pos


def keystream_decrypt(ix, keyfn, skip=()):
    """p_i = c_i - k_j, where j only advances on non-skipped positions."""
    out, j = [], 0
    for p, c in enumerate(ix):
        if p in skip:
            out.append(c)
        else:
            out.append((c - keyfn(j)) % N); j += 1
    return out


def vigenere_decrypt(ix, key, skip=()):
    return keystream_decrypt(ix, lambda j: key[j % len(key)], skip)


def atbash(ix):
    return [N - 1 - c for c in ix]


def shift(ix, s):
    return [(c + s) % N for c in ix]


def totient_decrypt(ix, skip=()):
    """Page 56: p_i = c_i - (prime_j - 1) mod 29, primes 2,3,5,..."""
    primes = _primes(len(ix) + 10)
    return keystream_decrypt(ix, lambda j: primes[j] - 1, skip)


def _primes(n):
    out, k = [], 2
    while len(out) < n:
        if all(k % p for p in out if p * p <= k):
            out.append(k)
        k += 1
    return out


# ---------------------------------------------------------------- chain family (the bench's target)
def chain_encrypt(p, k, sigma, c0=0, ea_repeat=True):
    """Chain cipher matching the doublet fingerprint (Leo-Y-Zhang FINDINGS model):
       c_i = c_{i-1} + s_i (mod 29), s_i = 1 + ((sigma[p_i] + k_i) mod 28) for p_i != EA,
       s_i = 0 for p_i == EA if ea_repeat (rare doublet), else EA is encoded like the others.
    sigma: list of 29 ints, sigma[letter] in 0..27 (EA ignored when ea_repeat)."""
    out, prev = [], c0
    for pi, ki in zip(p, k):
        if ea_repeat and pi == 28:
            s = 0
        else:
            s = 1 + ((sigma[pi] + ki) % 28)
        prev = (prev + s) % N
        out.append(prev)
    return out


def chain_increments(c, c0=None):
    """u_i = (c_i - c_{i-1} - 1) mod 29 in 0..27, or -1 for a doublet (s=0)."""
    out = []
    prev = c[0] if c0 is None else c0
    for x in (c[1:] if c0 is None else c):
        d = (x - prev) % N
        out.append(-1 if d == 0 else d - 1)
        prev = x
    return out


def doublet_rate(ix):
    return sum(a == b for a, b in zip(ix, ix[1:])) / max(1, len(ix) - 1)


def ioc(ix, n=N):
    from collections import Counter
    c = Counter(ix); L = len(ix)
    return n * sum(v * (v - 1) for v in c.values()) / (L * (L - 1)) if L > 1 else 0.0
