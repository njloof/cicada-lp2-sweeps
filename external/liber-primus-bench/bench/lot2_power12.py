# -*- coding: utf-8 -*-
"""Lot 2, raccourci tiré du lot 1 : les 12 alphabets cachés compatibles avec la torsion T.

Si, dans un domaine caché h = σ⁻¹(rune), chaque mot subit une transformation affine libre (a_w, b_w) et si la torsion
toutes les 6 positions est elle aussi affine dans ce domaine, alors σ·τ·σ⁻¹ = T force (à une affine près, absorbée
par a_w, b_w) :    σ_d(h) = 8 + h^d    avec d premier à 28   →  12 candidats (d = 1 : ordre naturel).
Test sans clé ni modèle de langue : sous la bonne σ, deux occurrences du même mot du clair donnent la même FORME
CANONIQUE (le mot ramené à « premier symbole 0, premier symbole différent 1 »), quels que soient (a, b). On compte les
paires de mots de même forme (longueur ≥ 3 ; 6 premières runes ; puis mot entier, torsion défaite), contre :
  - nul : mêmes comptes sur des chiffrés au hasard (doublons rares) de même mise en page ;
  - contrôle : faux texte anglais chiffré par ce modèle (σ_d, clé par position, a et b libres par mot, torsion).
Usage : python lot2_power12.py
"""
import os, sys, json
import numpy as np
import layout, randomness, spell

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'campaign')
DS = [d for d in range(1, 28) if np.gcd(d, 28) == 1]
INV = np.array([0] + [pow(a, -1, 29) for a in range(1, 29)])
G = 27                                                            # -2 : multiplicateur de T autour de 8


def hidden(c, d):
    """h = σ_d⁻¹(c) : (c - 8)^(1/d), 0 pour la rune 8."""
    e = pow(d, -1, 28)
    return np.array([pow(int((x - 8) % 29), e, 29) for x in range(29)])[c]


def canon(h, twist_d=None):
    """Forme canonique affine d'un mot (tuple). twist_d : défaire la torsion (h -> h / g^tour, g = (-2)^(1/d))."""
    h = np.array(h, dtype=np.int64)
    if twist_d is not None and len(h) > 6:
        g = pow(G, pow(twist_d, -1, 28), 29); gi = pow(g, -1, 29)
        for j in range(6, len(h)):
            h[j] = (h[j] * pow(gi, j // 6, 29)) % 29
    d = (h - h[0]) % 29
    nz = np.nonzero(d)[0]
    if len(nz) == 0:
        return tuple(d.tolist())
    return tuple(((d * INV[d[nz[0]]]) % 29).tolist())


def pairs(forms):
    from collections import Counter
    return sum(v * (v - 1) // 2 for v in Counter(forms).values())


def stat(c, wst, n, d, full):
    h = hidden(c, d); tot = {}
    bounds = np.r_[wst, n]
    forms = {}
    for a, b in zip(bounds[:-1], bounds[1:]):
        L = b - a
        if L < 3:
            continue
        w = h[a:b] if full else h[a:min(b, a + 6)]
        forms.setdefault(min(len(w), 9), []).append(canon(w, d if full else None))
    return {L: pairs(f) for L, f in forms.items()}


def main(nnull=300):
    L = layout.layout(); c = L['c']; n = len(c); wst = L['wst']
    rng = np.random.default_rng(5); secs = randomness.sections(); pd = 86 / (n - 9)
    nul_c = [np.concatenate(randomness.synth(secs, pd, rng)) for _ in range(nnull)]
    # contrôle planté : anglais (vrais mots), σ_d au hasard parmi les 12, clé par position (6), a, b libres par mot, torsion
    with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
        ws = [w for w in spell.words(f.read()[:3000000], 'R')]
    rows = []
    print('%-4s %-6s %28s %28s %12s' % ('d', 'mots', 'paires de même forme (réel)', 'nul : moyenne ± écart (max)', 'z'))
    for full in (False, True):
        for d in DS:
            o = stat(c, wst, n, d, full); tot = sum(o.values())
            nl = np.array([sum(stat(x, wst, n, d, full).values()) for x in nul_c])
            z = (tot - nl.mean()) / nl.std()
            rows.append(dict(d=d, entier=full, paires=int(tot), nul=float(nl.mean()), ecart=float(nl.std()), z=float(z), detail={int(k): int(v) for k, v in o.items()}))
            print('%-4d %-6s %28d %20.1f ± %.1f (%d) %10.2f   par longueur %s' % (d, 'entier' if full else '6 run.', tot, nl.mean(), nl.std(), nl.max(), z, dict(sorted(o.items()))), flush=True)
    # contrôle positif
    print('contrôle (faux texte anglais chiffré par le modèle) :')
    for d in (1, 5, 27):
        o = int(rng.integers(0, len(ws) - 3000)); plain = ws[o:o + 2900]
        key = rng.integers(0, 29, 6); g = pow(G, pow(d, -1, 28), 29)
        cc, st = [], []
        for w in plain:
            a = int(rng.integers(1, 29)); b = int(rng.integers(29)); st.append(len(cc))
            for j, x in enumerate(w):
                h = (a * (x + key[j % 6]) + b) % 29
                h = (h * pow(g, j // 6, 29)) % 29
                cc.append((8 + pow(int(h), d, 29)) % 29)
        cc = np.array(cc); st = np.array(st)
        for dd in (d, [x for x in DS if x != d][0]):
            for full in (False, True):
                print('   planté d=%d, lu avec d=%d, %s : %d paires' % (d, dd, 'entier' if full else '6 runes', sum(stat(cc, st, len(cc), dd, full).values())))
    json.dump(rows, open(os.path.join(OUT, 'lot2_power12.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
