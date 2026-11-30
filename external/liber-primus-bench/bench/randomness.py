# -*- coding: utf-8 -*-
"""Audit : le chiffré se distingue-t-il d'une suite ALÉATOIRE à doublons rares ?

Modèle nul M0 : c_i = c_(i-1) + Δ_i, les Δ tirés au hasard : 0 avec la fréquence observée des doublons, sinon uniforme
sur 1..28 ; chaque section recommence. C'est ce que donnerait un masque jetable (ou n'importe quel bon générateur) suivi
d'une règle « pas deux runes identiques de suite ». Si aucun test ne rejette M0, la statistique seule ne peut plus rien dire.
Tests (chacun : valeur observée, moyenne et quantiles sous M0, valeur p bilatérale) :
  digrammes de Δ (χ², 29×29) ; trigrammes de Δ (χ² sur 3 gros groupes de résidus) ;
  n-grammes répétés de c et de Δ (n = 3..7), plus longue répétition ;
  autocorrélation des égalités de Δ aux décalages 1..60 (max |z|) ;
  suites montantes/descendantes de c ; espacement des doublons (indice de dispersion) ; doublons par section (χ²) ;
  somme de Δ consécutifs (χ²) ; Δ selon c_(i-1) (χ², 29×29) ; taux de compression (lzma) ; spectre de Fourier de c (max).
Usage : python randomness.py
"""
import os, sys, json, lzma
import numpy as np
import gp

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'campaign')


def sections():
    corp = gp.unsolved_corpus()
    return [np.array(corp[s][1]) for s in gp.UNSOLVED]


def deltas(secs):
    return [np.diff(c) % 29 for c in secs]


def synth(secs, pd, rng):
    out = []
    for c in secs:
        n = len(c)
        d = rng.integers(1, 29, n - 1)
        d[rng.random(n - 1) < pd] = 0
        out.append((rng.integers(29) + np.r_[0, np.cumsum(d)]) % 29)
    return out


def chi2(T):
    T = T.astype(float); E = T.sum(1, keepdims=True) * T.sum(0, keepdims=True) / max(T.sum(), 1)
    m = E > 0
    return float(((T - E) ** 2 / np.where(m, E, 1))[m].sum())


def ngram_repeats(seqs, n):
    codes = []
    for s in seqs:
        if len(s) < n:
            continue
        w = np.lib.stride_tricks.sliding_window_view(s, n)
        codes.append(w @ (31 ** np.arange(n, dtype=np.int64)))
    c = np.concatenate(codes)
    _, cnt = np.unique(c, return_counts=True)
    return int((cnt * (cnt - 1) // 2).sum())


def longest_repeat(seqs):
    n = 3
    while ngram_repeats(seqs, n + 1) > 0:
        n += 1
    return n


def stats(secs):
    ds = deltas(secs)
    D = np.concatenate(ds); C = np.concatenate(secs)
    r = {}
    # digrammes de Δ
    T = np.zeros((29, 29))
    for d in ds:
        np.add.at(T, (d[:-1], d[1:]), 1)
    r['digrammes de delta (chi2)'] = chi2(T)
    # trigrammes de Δ, résidus groupés en 3 classes (27 cases)
    g = lambda x: np.where(x == 0, 0, 1 + (x > 14))
    T3 = np.zeros(27)
    for d in ds:
        nz = d[d > 0]
        k = (nz[:-2] > 14) * 4 + (nz[1:-1] > 14) * 2 + (nz[2:] > 14)
        T3[:8] += np.bincount(k, minlength=8)
    e = T3[:8].sum() / 8
    r['trigrammes de delta, haut/bas (chi2)'] = float(((T3[:8] - e) ** 2 / e).sum())
    for n in (3, 4, 5, 6, 7):
        r['repetitions de %d runes' % n] = ngram_repeats(secs, n)
        r['repetitions de %d deltas' % n] = ngram_repeats(ds, n)
    r['plus longue repetition (runes)'] = longest_repeat(secs)
    # autocorrélation des égalités de Δ
    zs = []
    nzD = [d for d in ds]
    for lag in range(1, 61):
        eq = n = 0
        for d in nzD:
            a, b = d[:-lag], d[lag:]
            m = (a > 0) & (b > 0)
            eq += int((a[m] == b[m]).sum()); n += int(m.sum())
        p = 1 / 28
        zs.append((eq - n * p) / np.sqrt(n * p * (1 - p)))
    r['autocorrelation de delta, max |z| (1..60)'] = float(np.max(np.abs(zs)))
    r['autocorrelation de delta, somme z^2'] = float(np.sum(np.square(zs)))
    # suites montantes / descendantes de c
    runs = 0
    for c in secs:
        s = np.sign(np.diff(c)); s = s[s != 0]
        runs += 1 + int((s[1:] != s[:-1]).sum())
    r['nombre de suites montantes/descendantes'] = runs
    # doublons : espacement et répartition
    pos = np.nonzero(D == 0)[0]
    gaps = np.diff(pos)
    r['doublons : dispersion des ecarts (var/moy^2)'] = float(gaps.var() / gaps.mean() ** 2)
    r['doublons : ecart minimal'] = int(gaps.min())
    e = np.array([len(d) for d in ds]) * (len(pos) / len(D)); o = np.array([(d == 0).sum() for d in ds])
    r['doublons par section (chi2)'] = float(((o - e) ** 2 / e).sum())
    r['doublons : quelle rune (chi2)'] = float(((np.bincount(C[1:][np.diff(C) == 0], minlength=29) - len(pos) / 29) ** 2 / (len(pos) / 29)).sum())
    # sommes de Δ consécutifs et Δ selon la rune précédente
    S = np.zeros(29)
    for d in ds:
        m = (d[:-1] > 0) & (d[1:] > 0)
        S += np.bincount((d[:-1][m] + d[1:][m]) % 29, minlength=29)
    r['delta_i + delta_(i+1) (chi2)'] = float(((S - S.sum() / 29) ** 2 / (S.sum() / 29)).sum())
    T = np.zeros((29, 29))
    for c, d in zip(secs, ds):
        np.add.at(T, (c[:-1], d), 1)
    r['delta selon la rune precedente (chi2)'] = chi2(T)
    r['frequences des runes (chi2)'] = float(((np.bincount(C, minlength=29) - len(C) / 29) ** 2 / (len(C) / 29)).sum())
    nzall = D[D > 0]
    r['frequences des deltas non nuls (chi2)'] = float(((np.bincount(nzall, minlength=29)[1:] - len(nzall) / 28) ** 2 / (len(nzall) / 28)).sum())
    r['taille compressee lzma (octets)'] = len(lzma.compress(bytes(C.astype(np.uint8)), preset=9 | lzma.PRESET_EXTREME))
    # spectre : max du périodogramme des indicatrices de runes (périodes 2..2000)
    F = 0
    for x in range(29):
        f = np.fft.rfft((C == x) - 1 / 29); F = F + np.abs(f) ** 2
    r['spectre : pic maximal / moyenne'] = float(F[1:].max() / F[1:].mean())
    return r


def main(nnull=2000):
    rng = np.random.default_rng(2026)
    secs = sections()
    D = np.concatenate(deltas(secs)); pd = float((D == 0).mean())
    obs = stats(secs)
    nul = {k: [] for k in obs}
    for _ in range(nnull):
        for k, v in stats(synth(secs, pd, rng)).items():
            nul[k].append(v)
    rep = {}
    print('%-46s %10s %10s %10s %10s %8s' % ('test', 'observe', 'nul moy', 'nul 1%', 'nul 99%', 'p'))
    for k, v in obs.items():
        a = np.array(nul[k], float)
        p = min(1.0, 2 * min((1 + (a >= v).sum()) / (1 + nnull), (1 + (a <= v).sum()) / (1 + nnull)))
        rep[k] = dict(observe=v, nul_moyen=float(a.mean()), nul_q01=float(np.quantile(a, .01)), nul_q99=float(np.quantile(a, .99)), p=p)
        print('%-46s %10.2f %10.2f %10.2f %10.2f %8.4f' % (k, v, a.mean(), np.quantile(a, .01), np.quantile(a, .99), p))
    ps = sorted(r['p'] for r in rep.values())
    rep['_bilan'] = dict(tests=len(ps), p_min=ps[0], p_min_bonferroni=min(1.0, ps[0] * len(ps)), taux_doublons=pd)
    print('tests %d ; p min %.4f ; après correction %.3f' % (len(ps), ps[0], rep['_bilan']['p_min_bonferroni']))
    json.dump(rep, open(os.path.join(OUT, 'randomness_results.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
