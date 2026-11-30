# -*- coding: utf-8 -*-
"""Lot 1, test final : chiffre MULTIPLICATIF autour de la rune 8 avec un codage FIXE des lettres ?

Modèle : dans un mot, c_j - 8 = a_j · u(lettre_j) (mod 29), multiplicateurs a_j libres mais a_(j+6) = -2·a_j (la relation
observée), u = codage fixe et inconnu des 29 lettres (une lettre vaut 0 et donne toujours la rune 8).
Alors, pour deux runes à 6 d'écart dans un mot :  log[(c_i - 8)/(c_(i-6) - 8)] - log(-2) = λ(lettre_i) - λ(lettre_(i-6))  (mod 28),
λ = logarithme discret de u. La loi de cette différence ne dépend que du codage : on cherche λ par recuit simulé
(maximum de vraisemblance, loi des paires de lettres à 6 d'écart prise dans de l'anglais) et on compare le gain obtenu
  - sur le vrai texte,
  - sur des textes NULS (alphabets au hasard par mot + torsion : le pic à 0 existe, le reste est plat) : niveau du sur-ajustement,
  - sur des textes PLANTÉS (vrai modèle multiplicatif, codage tiré au hasard) : ce qu'on verrait si le modèle était vrai.
Usage : python lag6_coding.py
"""
import os, sys, json, time
import numpy as np
from multiprocessing import Pool
import layout, spell

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'campaign')
DLOG = np.zeros(29, int)
_x = 1
for _k in range(28):
    DLOG[_x] = _k; _x = _x * 2 % 29
INV = np.array([0] + [pow(a, -1, 29) for a in range(1, 29)])
LOGM2 = int(DLOG[27])                                           # log(-2) = 15


def delta_counts(c, w, lag=6):
    """Histogramme (28) de log((c_i-8)/(c_(i-6)-8)) - log(-2), paires dans le mot, runes ≠ 8."""
    m = w[lag:] == w[:-lag]; a = (c[:-lag][m] - 8) % 29; b = (c[lag:][m] - 8) % 29
    ok = (a != 0) & (b != 0)
    d = (DLOG[b[ok]] - DLOG[a[ok]] - LOGM2) % 28
    return np.bincount(d, minlength=28).astype(float)


def anneal(args):
    k, Q, seed, iters = args
    rng = np.random.default_rng(seed)
    N = k.sum()
    def ll(perm):
        # perm[x] = 0..27 : logarithme du codage ; 28 : la lettre « zéro » (exclue)
        lam = perm; nz = lam < 28
        D = (lam[None, :] - lam[:, None]) % 28
        P = np.bincount(D[np.ix_(nz, nz)].ravel(), weights=Q[np.ix_(nz, nz)].ravel(), minlength=28)
        P = P / P.sum()
        return float((k * np.log(P + 1e-9)).sum())
    perm = rng.permutation(29); cur = ll(perm); best = cur; bestp = perm.copy()
    T0, T1 = 3.0, 0.05
    for it in range(iters):
        t = T0 * (T1 / T0) ** (it / iters)
        i, j = rng.integers(0, 29, 2)
        if i == j:
            continue
        perm[i], perm[j] = perm[j], perm[i]
        new = ll(perm)
        if new >= cur or rng.random() < np.exp((new - cur) / t):
            cur = new
            if cur > best:
                best = cur; bestp = perm.copy()
        else:
            perm[i], perm[j] = perm[j], perm[i]
    return best - float(N * np.log(1 / 28)), bestp.tolist()


def main(iters=60000, nchain=4, nnull=24, nplant=16):
    t0 = time.time()
    L = layout.layout(); c = L['c']; w = L['word'] * 100 + L['sec']; n = len(c)
    pw = L['pw']; wid = np.cumsum(np.r_[0, w[1:] != w[:-1]]); nw = wid[-1] + 1
    with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
        stream = np.array([x for wd in spell.words(f.read()[:8000000], 'R') for x in wd])
    rng = np.random.default_rng(21)
    lag = 6; m = w[lag:] == w[:-lag]; idx = np.nonzero(m)[0]
    # loi des paires de lettres à 6 d'écart (texte courant découpé comme le LP), moitié « apprentissage » du texte
    half = len(stream) // 2
    Q = np.zeros((29, 29))
    for _ in range(300):
        o = rng.integers(0, half - n); p = stream[o:o + n]
        np.add.at(Q, (p[idx], p[idx + lag]), 1)
    Q /= Q.sum()
    def plain():
        o = rng.integers(half, len(stream) - n); return stream[o:o + n]
    def twist(a_or_x, mult):
        return a_or_x
    def null_text():
        p = plain(); A = np.argsort(rng.random((nw, 6, 29)), axis=2); x = A[wid, pw % 6, p]
        for t in (1, 2):
            mk = (pw // 6) >= t; x[mk] = (24 - 2 * x[mk]) % 29
        return x
    def planted_text():
        p = plain(); u = rng.permutation(29)
        a = rng.integers(1, 29, (nw, 6))[wid, pw % 6]
        for t in (1, 2):
            a = np.where(pw // 6 >= t, (a * 27) % 29, a)
        return (8 + a * u[p]) % 29
    jobs = [(delta_counts(c, w), Q, 1000 + i, iters) for i in range(nchain * 3)]
    kinds = ['reel'] * (nchain * 3)
    for i in range(nnull):
        k = delta_counts(null_text(), w); jobs += [(k, Q, 5000 + 10 * i + j, iters) for j in range(nchain)]; kinds += ['nul%d' % i] * nchain
    for i in range(nplant):
        k = delta_counts(planted_text(), w); jobs += [(k, Q, 9000 + 10 * i + j, iters) for j in range(nchain)]; kinds += ['plante%d' % i] * nchain
    with Pool(11) as pool:
        res = pool.map(anneal, jobs, chunksize=1)
    best = {}
    for kd, (g, perm) in zip(kinds, res):
        if kd not in best or g > best[kd][0]:
            best[kd] = (g, perm)
    real = best['reel'][0]
    nul = np.array([v[0] for kd, v in best.items() if kd.startswith('nul')])
    pla = np.array([v[0] for kd, v in best.items() if kd.startswith('plante')])
    chains = sorted(g for kd, (g, _) in zip(kinds, res) if kd == 'reel')
    print('gain de vraisemblance (unités log) du meilleur codage trouvé :')
    print('  vrai texte        : %.1f   (les %d chaînes : %.1f à %.1f)' % (real, len(chains), chains[0], chains[-1]))
    print('  textes nuls       : %.1f ± %.1f (max %.1f) sur %d' % (nul.mean(), nul.std(), nul.max(), len(nul)))
    print('  textes plantés    : %.1f ± %.1f (min %.1f) sur %d' % (pla.mean(), pla.std(), pla.min(), len(pla)))
    print('  rang du vrai texte parmi les nuls : %d / %d ; durée %.0f s' % (int((nul >= real).sum()), len(nul), time.time() - t0))
    json.dump(dict(reel=real, nul=nul.tolist(), plante=pla.tolist(), codage_reel=best['reel'][1]),
              open(os.path.join(OUT, 'lag6_coding.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
