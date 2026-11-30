# -*- coding: utf-8 -*-
"""Lot 2 : recherche constructive (GPU) d'un alphabet caché σ avec transformation affine libre par mot.

Famille visée :  dans le mot w, position j :  σ⁻¹(rune) = a_w · X_j(lettre) + b_w  (mod 29)
  σ : permutation inconnue des 29 runes, fixe ; (a_w, b_w) libres pour chaque mot ; X_j : n'importe quel codage des lettres
  qui ne dépend que de la position j dans le mot (clé par position, alphabet du clair brouillé ou non…).
Statistique SANS clé ni modèle de langue : pour les 3 premières runes d'un mot (toutes différentes),
     ρ = (h3 - h1) / (h2 - h1),  h = σ⁻¹(rune)        (27 valeurs possibles)
  ne dépend que des 3 premières lettres du clair. Sous la bonne σ, les débuts de mots fréquents (AND, THE-, YOU…) se
  retrouvent au même ρ : le nombre de paires de mots de même ρ monte. Sous une mauvaise σ : hasard.
Recherche :
  1. jauge : deux runes fixées à 0 et 1 (toute σ se ramène à ce cas par une affine, absorbée par a_w, b_w) ;
  2. ÉNUMÉRATION EXHAUSTIVE des valeurs de M-2 autres runes (M = 9 : 4,5 milliards de cas ; M = 10 : 81 milliards),
     notée sur les mots dont les 3 premières runes sont dans cet ensemble ; on garde le meilleur million ;
  3. extension rune par rune (toutes les valeurs libres), en gardant le meilleur million, jusqu'aux 29 runes ;
  4. vérification : paires de mots de même forme canonique complète.
Contrôles : faux textes anglais chiffrés par la famille (σ doit être retrouvée) ; textes au hasard (plafond du bruit).
Usage : python lot2_search.py [--controls N] [--null N] [--m 9] [--real]
"""
import os, sys, json, time
import numpy as np
import cupy as cp

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'campaign')
INV = np.array([0] + [pow(a, -1, 29) for a in range(1, 29)], np.int32)

_SRC = r'''
extern "C" __global__
void enumer(const unsigned char* W, int nw, int m, unsigned long long t0, unsigned long long nt,
            const unsigned char* INV, unsigned short* out)
{
    unsigned long long tid = (unsigned long long)blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= nt) return;
    unsigned long long t = t0 + tid;
    unsigned char h[12]; h[0] = 0; h[1] = 1;
    unsigned int used = 3u;
    for (int i = 2; i < m; i++) {
        int base = 29 - i; int dg = (int)(t % base); t /= base;
        for (int v = 2; v < 29; v++) {
            if (!((used >> v) & 1u)) { if (dg == 0) { h[i] = (unsigned char)v; used |= (1u << v); break; } dg--; }
        }
    }
    unsigned char hist[29];
    for (int i = 0; i < 29; i++) hist[i] = 0;
    for (int i = 0; i < nw; i++) {
        int h1 = h[W[3 * i]], d2 = h[W[3 * i + 1]] - h1, d3 = h[W[3 * i + 2]] - h1;
        if (d2 < 0) d2 += 29; if (d3 < 0) d3 += 29;
        hist[(d3 * INV[d2]) % 29]++;
    }
    int s = 0;
    for (int i = 2; i < 29; i++) s += hist[i] * (hist[i] - 1) / 2;
    out[tid] = (unsigned short)(s > 65535 ? 65535 : s);
}
'''
_K = cp.RawKernel(_SRC, 'enumer')


def prefixes(c, wst):
    """(n, 3) : les 3 premières runes de chaque mot d'au moins 3 runes, si elles sont toutes différentes."""
    n = len(c); b = np.r_[wst, n]
    P = [c[a:a + 3] for a, e in zip(b[:-1], b[1:]) if e - a >= 3]
    P = np.array(P)
    ok = (P[:, 0] != P[:, 1]) & (P[:, 0] != P[:, 2]) & (P[:, 1] != P[:, 2])
    return P[ok]


def choose_set(P, m, rng, tries=300):
    """m runes qui couvrent le plus de mots (3 premières runes dans l'ensemble) : recherche locale."""
    best, bs = None, -1
    for _ in range(tries):
        S = list(rng.choice(29, m, replace=False))
        improved = True
        cur = int(np.isin(P, S).all(1).sum())
        while improved:
            improved = False
            for i in range(m):
                for r in range(29):
                    if r in S:
                        continue
                    T = S[:i] + [r] + S[i + 1:]
                    v = int(np.isin(P, T).all(1).sum())
                    if v > cur:
                        S, cur, improved = T, v, True
        if cur > bs:
            best, bs = S, cur
    return best, bs


def unrank(t, m):
    """Indices -> valeurs (len(t), m) (même ordre que le noyau)."""
    t = np.asarray(t, np.uint64).copy(); K = len(t)
    h = np.zeros((K, m), np.int16); h[:, 1] = 1
    used = np.zeros((K, 29), bool); used[:, :2] = True
    for i in range(2, m):
        base = np.uint64(29 - i); dg = (t % base).astype(np.int64); t //= base
        free = np.cumsum(~used, 1) - 1                       # rang parmi les libres
        pick = ((free == dg[:, None]) & ~used).argmax(1)
        h[:, i] = pick; used[np.arange(K), pick] = True
    return h


def enumerate_base(P, S, keep, log, chunk=1 << 26):
    m = len(S); pos = {r: i for i, r in enumerate(S)}
    W = np.array([[pos[x] for x in row] for row in P if all(x in pos for x in row)], np.uint8)
    nw = len(W)
    total = 1
    for i in range(2, m):
        total *= 29 - i
    gW = cp.asarray(W.ravel()); gI = cp.asarray(INV.astype(np.uint8))
    per = max(1000, int(keep * 1.3 * chunk / total) + 1)
    idx_all, sc_all = [], []
    t0 = time.time(); s1 = s2 = 0.0; cnt = 0
    for a in range(0, total, chunk):
        nt = min(chunk, total - a)
        out = cp.zeros(nt, cp.uint16)
        _K(((nt + 255) // 256,), (256,), (gW, np.int32(nw), np.int32(m), np.uint64(a), np.uint64(nt), gI, out))
        if a == 0:
            f = out[:1 << 22].astype(cp.float64); mu0, sd0 = float(f.mean()), float(f.std())
        k = min(per, nt)
        top = cp.argpartition(out, nt - k)[nt - k:]
        idx_all.append(cp.asnumpy(top).astype(np.uint64) + np.uint64(a)); sc_all.append(cp.asnumpy(out[top]))
        del out
        if (a // chunk) % 8 == 0:
            log('    énumération %.1f %% | %.0f s' % (100 * (a + nt) / total, time.time() - t0))
    idx = np.concatenate(idx_all); sc = np.concatenate(sc_all)
    o = np.argsort(-sc.astype(np.int32), kind='stable')[:keep]
    return idx[o], sc[o], nw, total, (mu0, sd0)


def extend(P, S, H, keep, log):
    """H : (K, m) valeurs des runes de S. Ajoute les runes restantes une à une. Renvoie (ordre des runes, H complet, scores)."""
    S = list(S); K = H.shape[0]
    gH = cp.asarray(H.astype(np.int16))
    gI = cp.asarray(INV)
    while len(S) < 29:
        m = len(S)
        # prochaine rune : celle qui couvre le plus de nouveaux mots
        inS = np.isin(P, S)
        best_r, best_n = None, -1
        for r in range(29):
            if r in S:
                continue
            n_new = int((np.isin(P, S + [r]).all(1) & ~inS.all(1)).sum())
            if n_new > best_n:
                best_r, best_n = r, n_new
        S2 = S + [best_r]; pos = {r: i for i, r in enumerate(S2)}
        cov = np.isin(P, S2).all(1)
        W = cp.asarray(np.array([[pos[x] for x in row] for row in P[cov]], np.int64))       # (n, 3) tous les mots couverts
        K = gH.shape[0]
        used = cp.zeros((K, 29), bool); used[cp.arange(K)[:, None], gH.astype(cp.int64)] = True
        sc_all, v_all = [], []
        for v in range(2, 29):
            ok = ~used[:, v]
            Hv = cp.concatenate([gH, cp.full((K, 1), v, cp.int16)], 1).astype(cp.int32)
            score = cp.zeros(K, cp.int32)
            hist = cp.zeros((K, 29), cp.int32)
            for a in range(0, W.shape[0], 256):
                w = W[a:a + 256]
                h1 = Hv[:, w[:, 0]]; d2 = (Hv[:, w[:, 1]] - h1) % 29; d3 = (Hv[:, w[:, 2]] - h1) % 29
                rho = (d3 * gI[d2]) % 29
                flat = (cp.arange(K, dtype=cp.int64)[:, None] * 29 + rho).ravel()
                hist += cp.bincount(flat, minlength=K * 29).reshape(K, 29).astype(cp.int32)
            score = (hist[:, 2:] * (hist[:, 2:] - 1) // 2).sum(1)
            score = cp.where(ok, score, -1)
            sc_all.append(score); v_all.append(cp.full(K, v, cp.int16))
            del hist, Hv
        SC = cp.stack(sc_all, 1)                                                           # (K, 27)
        flat = SC.ravel(); k = min(keep, int((flat >= 0).sum()))
        top = cp.argpartition(flat, flat.size - k)[flat.size - k:]
        top = top[cp.argsort(-flat[top])]
        ki = top // 27; vi = (top % 27 + 2).astype(cp.int16)
        gH = cp.concatenate([gH[ki], vi[:, None]], 1)
        best = int(flat[top[0]]); med = int(flat[top[k // 2]])
        S = S2
        log('    %2d runes : %4d mots couverts | meilleur %d, médiane des gardés %d, gardés %d' % (len(S), int(cov.sum()), best, med, k))
        del SC, used
    return S, cp.asnumpy(gH), cp.asnumpy(flat[top])


def canon_pairs(c, wst, sig_inv, maxlen=6):
    """Paires de mots de même forme canonique complète (6 premières runes), longueur ≥ 3 ; pondéré : (longueur - 2)."""
    from collections import Counter
    n = len(c); b = np.r_[wst, n]; h = sig_inv[c]; tot = 0; forms = {}
    for a, e in zip(b[:-1], b[1:]):
        L = min(e - a, maxlen)
        if L < 3:
            continue
        x = h[a:a + L].astype(np.int64); d = (x - x[0]) % 29; nz = np.nonzero(d)[0]
        f = tuple(d.tolist()) if len(nz) == 0 else tuple(((d * INV[d[nz[0]]]) % 29).tolist())
        forms.setdefault(L, []).append(f)
    out = {L: sum(v * (v - 1) // 2 for v in Counter(f).values()) for L, f in forms.items()}
    return out


def search(c, wst, m, keep, log, seed=0):
    rng = np.random.default_rng(seed)
    P = prefixes(c, wst)
    S, cov = choose_set(P, m, rng)
    log('  %d mots utiles ; ensemble de départ de %d runes : %d mots couverts' % (len(P), m, cov))
    idx, sc, nw, total, (mu0, sd0) = enumerate_base(P, S, keep, log)
    log('  énumération : %.3g cas ; score moyen %.1f ± %.1f ; meilleur %d (%+.1f σ) ; seuil des gardés %d' % (total, mu0, sd0, sc[0], (sc[0] - mu0) / sd0, sc[-1]))
    H = unrank(idx, m)
    S2, Hf, scf = extend(P, S, H, keep, log)
    sig_inv = np.zeros(29, np.int64); sig_inv[np.array(S2)] = Hf[0]
    return dict(S=S2, sig_inv=sig_inv.tolist(), score=int(scf[0]), base_best_sigma=float((sc[0] - mu0) / sd0),
                canon=canon_pairs(c, wst, sig_inv), top10=[int(x) for x in scf[:10]])


def plant(rng, nwords=2900, P=6):
    import spell
    with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
        ws = spell.words(f.read()[:6000000], 'R')
    o = int(rng.integers(0, len(ws) - nwords)); plain = ws[o:o + nwords]
    sigma = rng.permutation(29); key = rng.integers(0, 29, P); c, st = [], []
    for w in plain:
        a = int(rng.integers(1, 29)); b = int(rng.integers(29)); st.append(len(c))
        c += [int(sigma[(a * (x + key[j % P]) + b) % 29]) for j, x in enumerate(w)]
    return np.array(c), np.array(st), np.argsort(sigma)


def same_up_to_affine(x, y):
    x = np.asarray(x); y = np.asarray(y)
    return max(int(((a * x + b) % 29 == y).sum()) for a in range(1, 29) for b in range(29))


def main():
    import layout, randomness
    m = int(sys.argv[sys.argv.index('--m') + 1]) if '--m' in sys.argv else 9
    keep = int(sys.argv[sys.argv.index('--keep') + 1]) if '--keep' in sys.argv else 1_000_000
    logf = open(os.path.join(OUT, 'lot2_search.log'), 'a', encoding='utf-8')
    def log(msg):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
        print(line, flush=True); logf.write(line + '\n'); logf.flush()
    res = {}
    rng = np.random.default_rng(77)
    if '--controls' in sys.argv:
        for r in range(int(sys.argv[sys.argv.index('--controls') + 1])):
            c, wst, inv = plant(rng)
            log('CONTRÔLE planté %d (m = %d)' % (r, m))
            o = search(c, wst, m, keep, log, seed=r)
            o['runes_justes'] = same_up_to_affine(o['sig_inv'], inv); o['canon_vraie'] = canon_pairs(c, wst, inv)
            log('  -> runes retrouvées à une affine près : %d / 29 | score %d | formes canoniques %s (vraie σ : %s)' % (o['runes_justes'], o['score'], o['canon'], o['canon_vraie']))
            res['plante%d' % r] = o
    L = layout.layout(); c = L['c']; wst = L['wst']
    if '--null' in sys.argv:
        secs = randomness.sections()
        for r in range(int(sys.argv[sys.argv.index('--null') + 1])):
            cc = np.concatenate(randomness.synth(secs, 86 / (len(c) - 9), rng))
            log('NUL %d (texte au hasard, mise en page du Liber Primus, m = %d)' % (r, m))
            o = search(cc, wst, m, keep, log, seed=100 + r)
            log('  -> score %d | formes canoniques %s' % (o['score'], o['canon'])); res['nul%d' % r] = o
    if '--real' in sys.argv:
        log('LIBER PRIMUS (m = %d)' % m)
        o = search(c, wst, m, keep, log, seed=999)
        log('  -> score %d | formes canoniques %s | σ⁻¹ %s' % (o['score'], o['canon'], o['sig_inv'])); res['reel'] = o
    p = os.path.join(OUT, 'lot2_search_m%d.json' % m)
    old = json.load(open(p)) if os.path.exists(p) else {}
    old.update(res); json.dump(old, open(p, 'w'), indent=1, default=int)


if __name__ == '__main__':
    main()
