# -*- coding: utf-8 -*-
"""Lot 1 : la relation à 6 runes d'écart DANS les mots,  c(i) + 2·c(i-6) = 24 (mod 29),  soit c(i) = T(c(i-6)), T(x) = 24 - 2x.

  A  forme du signal : toute la loi de S = c(i) + 2·c(i-6) ; répartition des 80 paires (cellules du tableau 29×29,
     sections, longueur de mot, position, coupure de ligne) ; suites de paires voisines.
  B  le clair est-il de l'anglais aux vrais mots ?  Si T relie deux positions qui portent la MÊME lettre du clair, le taux
     par (longueur du mot, position) doit suivre celui de l'anglais (lettre j = lettre j+6), sans aucun paramètre libre.
     Comparé à un taux plat et au hasard, pour 4 orthographes ; même test pour l'égalité à 5 d'écart.
  C  recherche exhaustive (GPU) de relations linéaires à plusieurs runes dans le mot :
     c(t) = a1·c(t-L1) + a2·c(t-L2) [+ a3·c(t-L3) [+ a4·c(t-L4)]] + d, écarts ≤ 8 ; nul = chiffrés au hasard à doublons rares.
Usage : python lag6.py [A] [B] [C]
"""
import os, sys, json, time, itertools
from math import lgamma, log, exp
import numpy as np
import gp, layout, randomness, spell

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'campaign')
T = lambda x: (24 - 2 * x) % 29


def ptail(k, mu):
    s = 0.0
    for j in range(int(k)):
        s += exp(-mu + j * log(mu) - lgamma(j + 1))
    return max(1 - s, 1e-300)


def base():
    L = layout.layout()
    L['w'] = L['word'] * 100 + L['sec']
    return L


# ---------------------------------------------------------------- A
def part_a(L):
    c, w = L['c'], L['w']; lag = 6
    m = w[lag:] == w[:-lag]; x = c[:-lag][m]; y = c[lag:][m]; N = len(x)
    S = (y + 2 * x) % 29; k = np.bincount(S, minlength=29); e = N / 29
    print('A1  loi de S = c(i) + 2c(i-6) dans le mot : N = %d ; χ² total %.1f (28 ddl) ; sans la valeur 24 : %.1f (27 ddl)'
          % (N, ((k - e) ** 2 / e).sum(), ((np.delete(k, 24) - (N - k[24]) / 28) ** 2 / ((N - k[24]) / 28)).sum()))
    print('    comptes par valeur :', ' '.join('%d:%d' % (i, v) for i, v in enumerate(k)))
    hit = S == 24
    # cellules : (x, T(x)) pour x = 0..28
    cell = np.bincount(x[hit], minlength=29); ex = np.bincount(x, minlength=29) / 29
    print('A2  les %d paires par valeur de c(i-6) : χ² contre « proportionnel » %.1f (28 ddl) ; max %d' % (hit.sum(), ((cell - ex * hit.sum() / ex.sum()) ** 2 / (ex * hit.sum() / ex.sum())).sum(), cell.max()))
    idx = np.nonzero(m)[0]                      # position de c(i-6)
    pw, lw, sec = L['pw'][idx], L['lw'][idx], L['sec'][idx]
    line_a, line_b = L['line'][idx], L['line'][idx + lag]
    def show(name, keys):
        out = []
        for kk in sorted(set(keys.tolist())):
            mm = keys == kk; out.append('%s:%d/%d(%.1f%%)' % (kk, hit[mm].sum(), mm.sum(), 100 * hit[mm].mean()))
        print('A3  %-22s %s' % (name, ' '.join(out)))
    show('par section', sec); show('par longueur de mot', np.minimum(lw, 13)); show('par position de départ', np.minimum(pw, 5))
    show('coupure de ligne entre', (line_a != line_b).astype(int))
    show('position de fin = fin de mot', (pw + lag == lw - 1).astype(int))
    # suites : deux paires voisines (i, i+1) toutes deux vraies, dans le même mot
    hpos = set(idx[hit].tolist()); allpos = set(idx.tolist())
    both = sum((p + 1) in hpos for p in hpos); poss = sum((p + 1) in allpos for p in allpos)
    r = hit.mean()
    print('A4  paires voisines toutes deux vraies : %d (attendu si indépendantes %.1f sur %d couples)' % (both, poss * r * r, poss))
    # doublons au milieu ?
    d = L['d']; mid = np.array([(d[p + 1:p + lag + 1] == 0).any() for p in idx])
    show('doublon entre les deux', mid.astype(int))
    return dict(N=int(N), hits=int(hit.sum()))


# ---------------------------------------------------------------- B
def english_rates(model, lag, nmax=14):
    """e[n][j] = P(lettre j = lettre j+lag) pour les mots anglais de n runes (texte d'entraînement), et effectifs."""
    with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
        ws = spell.words(f.read(), model)
    num = np.zeros((nmax + 1, nmax)); den = np.zeros((nmax + 1, nmax))
    for wd in ws:
        n = len(wd)
        if n <= lag or n > nmax:
            continue
        for j in range(n - lag):
            den[n, j] += 1; num[n, j] += wd[j] == wd[j + lag]
    return num / np.maximum(den, 1), den


def part_b(L, nnull=400):
    c, w = L['c'], L['w']
    rng = np.random.default_rng(6)
    res = {}
    for lag, rel, name in ((6, lambda x, y: y == T(x), 'T à 6 d\'écart'), (5, lambda x, y: y == x, 'égalité à 5 d\'écart')):
        m = w[lag:] == w[:-lag]; idx = np.nonzero(m)[0]
        hit = rel(c[idx], c[idx + lag]); n_ = np.minimum(L['lw'][idx], 14); j_ = L['pw'][idx]
        cells = {}
        for n, j, h in zip(n_, j_, hit):
            a = cells.setdefault((int(n), int(j)), [0, 0]); a[0] += 1; a[1] += int(h)
        keys = sorted(cells); Nc = np.array([cells[k][0] for k in keys]); Hc = np.array([cells[k][1] for k in keys])
        def ll(p):
            p = np.clip(p, 1e-6, 1 - 1e-6); return float((Hc * np.log(p) + (Nc - Hc) * np.log(1 - p)).sum())
        flat = Hc.sum() / Nc.sum()
        print('B   %s : %d paires, %d vraies (%.2f %%) ; %d cases (longueur, position)' % (name, Nc.sum(), Hc.sum(), 100 * flat, len(keys)))
        print('    log-vraisemblance : hasard (1/29) %.1f | taux plat %.1f (1 paramètre)' % (ll(np.full(len(keys), 1 / 29)), ll(np.full(len(keys), flat))))
        for model in spell.MODELS:
            e, den = english_rates(model, lag)
            pe = np.array([e[min(n, 14), j] if den[min(n, 14), j] >= 200 else np.nan for n, j in keys])
            ok = ~np.isnan(pe)
            pred = np.clip(pe, 1e-3, None)                           # alphabets bijectifs : autre lettre => relation fausse
            tot = float((Nc[ok] * pred[ok]).sum())
            l_e = float((Hc[ok] * np.log(pred[ok]) + (Nc[ok] - Hc[ok]) * np.log(1 - pred[ok])).sum())
            l_f = float((Hc[ok] * np.log(flat) + (Nc[ok] - Hc[ok]) * np.log(1 - flat)).sum())
            l_0 = float((Hc[ok] * np.log(1 / 29) + (Nc[ok] - Hc[ok]) * np.log(28 / 29)).sum())
            # la FORME suit-elle l'anglais ? corrélation pondérée taux observé / taux anglais, nul = cases permutées
            obs = Hc[ok] / Nc[ok]; wgt = Nc[ok]
            def wc(a, b):
                ma, mb = np.average(a, weights=wgt), np.average(b, weights=wgt)
                return np.average((a - ma) * (b - mb), weights=wgt) / np.sqrt(np.average((a - ma) ** 2, weights=wgt) * np.average((b - mb) ** 2, weights=wgt))
            r = wc(obs, pred[ok])
            # nul : tirages binomiaux au taux plat (même effectif par case)
            rn = np.array([wc(rng.binomial(Nc[ok], flat) / Nc[ok], pred[ok]) for _ in range(nnull)])
            print('    anglais %s : attendu %.1f vraies (observé %d sur ces cases) | logV %.1f (plat %.1f, hasard %.1f) | forme : corrélation %+.2f (nul %+.2f ± %.2f, p = %.3f)'
                  % (model, tot, Hc[ok].sum(), l_e, l_f, l_0, r, rn.mean(), rn.std(), (1 + (rn >= r).sum()) / (1 + nnull)))
            res['%d|%s' % (lag, model)] = dict(attendu=tot, observe=int(Hc[ok].sum()), ll_anglais=l_e, ll_plat=l_f, ll_hasard=l_0, corr=float(r))
        # détail par longueur
        print('    par longueur (observé %) :', ' '.join('%d:%.1f' % (n, 100 * Hc[[k[0] == n for k in keys]].sum() / max(1, Nc[[k[0] == n for k in keys]].sum())) for n in sorted(set(k[0] for k in keys))))
        e, den = english_rates('R', lag)
        print('    anglais R par longueur (%) :', ' '.join('%d:%.1f' % (n, 100 * np.average(e[n, :n - lag], weights=den[n, :n - lag] + 1e-9)) for n in range(lag + 1, 15)))
    return res


# ---------------------------------------------------------------- C
def windows(c, w, maxlag):
    """Matrice (N, maxlag+1) des fenêtres c(t-maxlag..t) entières dans un mot ; colonnes : écart maxlag … 0."""
    n = len(c); ok = w[maxlag:] == w[:-maxlag]
    idx = np.nonzero(ok)[0]
    return np.stack([c[idx + k] for k in range(maxlag + 1)], 1)


def part_c(L, maxlag=8, ntap=(2, 3, 4), nnull=20):
    import cupy as cp
    c, w = L['c'], L['w']
    def scan(cc):
        """Pour chaque jeu d'écarts et chaque (a1..ak) : max sur d du z (Poisson) et χ² de la loi de d. Renvoie les meilleurs."""
        best = {}
        for k in ntap:
            coef = cp.asarray(np.array(list(itertools.product(range(1, 29), repeat=k)), np.int16)) if k <= 3 else None
            for lags in itertools.combinations(range(1, maxlag + 1), k):
                Lm = max(lags)
                ok = w[Lm:] == w[:-Lm]; idx = np.nonzero(ok)[0]
                if len(idx) < 300:
                    continue
                tgt = cp.asarray(cc[idx + Lm].astype(np.int16)); src = cp.asarray(np.stack([cc[idx + Lm - l] for l in lags], 1).astype(np.int16))
                N = len(idx); e = N / 29
                zmax = -9.0; arg = None; chimax = 0.0; argc = None
                if k <= 3:
                    blocks = [coef[i:i + 4096] for i in range(0, len(coef), 4096)]
                else:
                    blocks = None
                def run(cf):
                    nonlocal zmax, arg, chimax, argc
                    d = (tgt[None, :] - cf @ src.T) % 29                       # (B, N)
                    B = d.shape[0]
                    cnt = cp.zeros((B, 29), cp.int32)
                    flat = (cp.arange(B, dtype=cp.int32)[:, None] * 29 + d.astype(cp.int32)).ravel()
                    cnt = cp.bincount(flat, minlength=B * 29).reshape(B, 29)
                    z = (cnt - e) / np.sqrt(e * 28 / 29)
                    chi = ((cnt - e) ** 2 / e).sum(1)
                    i = int(z.argmax()); zi = float(z.ravel()[i])
                    if zi > zmax:
                        zmax = zi; arg = (tuple(int(v) for v in cp.asnumpy(cf[i // 29])), i % 29, int(cnt.ravel()[i]))
                    j = int(chi.argmax()); cj = float(chi[j])
                    if cj > chimax:
                        chimax = cj; argc = tuple(int(v) for v in cp.asnumpy(cf[j]))
                if k <= 3:
                    for cf in blocks:
                        run(cf)
                else:
                    a = cp.arange(1, 29, dtype=cp.int16)
                    for a1 in range(1, 29):
                        g = cp.stack(cp.meshgrid(a, a, a, indexing='ij'), -1).reshape(-1, 3)
                        cf = cp.concatenate([cp.full((len(g), 1), a1, cp.int16), g], 1)
                        for i in range(0, len(cf), 4096):
                            run(cf[i:i + 4096])
                best[(k, lags)] = (zmax, arg, N, chimax, argc)
        return best
    t0 = time.time()
    obs = scan(c)
    print('C   balayage réel : %.0f s, %d jeux d\'écarts' % (time.time() - t0, len(obs)), flush=True)
    rng = np.random.default_rng(66); secs = randomness.sections(); pd = 86 / (len(c) - 9)
    nul = {k: [] for k in obs}; nulc = {k: [] for k in obs}
    for r in range(nnull):
        b = scan(np.concatenate(randomness.synth(secs, pd, rng)))
        for k in obs:
            nul[k].append(b[k][0]); nulc[k].append(b[k][3])
        print('    nul %d / %d | %.0f s' % (r + 1, nnull, time.time() - t0), flush=True)
    rows = []
    for k, (z, arg, N, chi, argc) in obs.items():
        a = np.array(nul[k]); ac = np.array(nulc[k])
        rows.append(dict(taps=k[0], ecarts=list(k[1]), N=N, z=round(z, 2), coef=arg[0], d=arg[1], compte=arg[2],
                         nul_moy=round(float(a.mean()), 2), nul_max=round(float(a.max()), 2), z_ecart=round(float((z - a.mean()) / (a.std() + 1e-9)), 2),
                         chi2=round(chi, 1), chi2_coef=argc, chi2_nul_max=round(float(ac.max()), 1), chi2_ecart=round(float((chi - ac.mean()) / (ac.std() + 1e-9)), 2)))
    rows.sort(key=lambda r: -r['z_ecart'])
    print('C   les 12 relations les plus au-dessus de leur propre nul (max du z) :')
    for r in rows[:12]:
        print('    %d runes, écarts %s, N=%d : z %.2f (nul %.2f, max %.2f ; %+.1f σ) coef %s d=%d compte %d' % (r['taps'], r['ecarts'], r['N'], r['z'], r['nul_moy'], r['nul_max'], r['z_ecart'], r['coef'], r['d'], r['compte']))
    rows2 = sorted(rows, key=lambda r: -r['chi2_ecart'])
    print('C   les 8 plus au-dessus de leur nul (χ² de toute la loi) :')
    for r in rows2[:8]:
        print('    %d runes, écarts %s, N=%d : χ² %.1f (nul max %.1f ; %+.1f σ) coef %s' % (r['taps'], r['ecarts'], r['N'], r['chi2'], r['chi2_nul_max'], r['chi2_ecart'], r['chi2_coef']))
    json.dump(rows, open(os.path.join(OUT, 'lag6_multitap.json'), 'w', encoding='utf-8'), indent=1, default=float)
    return rows


if __name__ == '__main__':
    L = base()
    parts = [a for a in sys.argv[1:] if a in 'ABC'] or ['A', 'B', 'C']
    if 'A' in parts:
        part_a(L)
    if 'B' in parts:
        json.dump(part_b(L), open(os.path.join(OUT, 'lag6_english.json'), 'w', encoding='utf-8'), indent=1)
    if 'C' in parts:
        part_c(L)
