# -*- coding: utf-8 -*-
"""Lot 2, dernier essai de faisabilité : recuit simulé massif (GPU) sur l'alphabet caché σ, clé par position CONNUE.

Score d'une σ : pour chaque mot, on calcule la forme canonique (invariante par a_w, b_w) de ses 5 premières runes dans le
domaine caché, et on lit dans une table la probabilité qu'un mot anglais (décalé par la clé) ait cette forme.
Tables : mots de 3 runes, de 4 runes, et début de 5 runes des mots plus longs. B chaînes en parallèle, échanges de 2 runes.
Si même avec la clé connue le recuit ne retrouve pas σ sur un texte planté, la famille est hors de portée de cette méthode.
Usage : python lot2_anneal.py
"""
import os, sys, json, time
import numpy as np
import cupy as cp
import spell

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'campaign')
INV = np.array([0] + [pow(a, -1, 29) for a in range(1, 29)], np.int64)
PW = 29 ** np.arange(4, dtype=np.int64)


def canon_np(X):
    """X : (n, L) -> code canonique (n,) ; base 29 sur les positions 1..L-1."""
    d = (X - X[:, :1]) % 29
    nzmask = d != 0
    first = nzmask.argmax(1); has = nzmask.any(1)
    piv = np.where(has, d[np.arange(len(d)), first], 1)
    g = (d * INV[piv][:, None]) % 29
    return (g[:, 1:] * PW[:X.shape[1] - 1]).sum(1)


def tables(words, key):
    """log P(forme canonique) par classe : 3 = mots de 3 runes, 4 = mots de 4, 5 = début de 5 runes des mots ≥ 5."""
    T = {}
    for cls in (3, 4, 5):
        ws = [w[:cls] for w in words if (len(w) == cls if cls < 5 else len(w) >= 5)]
        X = (np.array(ws, np.int64) + key[None, :cls]) % 29
        cnt = np.bincount(canon_np(X), minlength=29 ** (cls - 1)).astype(np.float64) + 0.02
        T[cls] = np.log(cnt / cnt.sum()).astype(np.float32)
    return T


def pack(cwords):
    out = {}
    for cls in (3, 4, 5):
        ws = [w[:cls] for w in cwords if (len(w) == cls if cls < 5 else len(w) >= 5)]
        out[cls] = np.array(ws, np.int64)
    return out


class Model:
    def __init__(self, cw, T):
        self.C = {k: cp.asarray(v) for k, v in pack(cw).items()}
        self.T = {k: cp.asarray(v) for k, v in T.items()}
        self.inv = cp.asarray(INV); self.pw = cp.asarray(PW)
        self.base = float(sum(len(v) * -np.log(29.0 ** (k - 1)) for k, v in pack(cw).items()))

    def score(self, S):
        """S : (B, 29) σ⁻¹ -> (B,) log-vraisemblance."""
        tot = cp.zeros(S.shape[0], cp.float32)
        for cls, C in self.C.items():
            H = S[:, C]                                              # (B, n, cls)
            d = (H - H[:, :, :1]) % 29
            nz = d != 0
            first = nz.argmax(2)
            piv = cp.take_along_axis(d, first[:, :, None], 2)[:, :, 0]
            piv = cp.where(nz.any(2), piv, 1)
            g = (d * self.inv[piv][:, :, None]) % 29
            code = (g[:, :, 1:] * self.pw[:cls - 1]).sum(2)
            tot += self.T[cls][code].sum(1)
        return tot


def anneal(model, B, steps, T0, T1, rng, log=None):
    S = cp.asarray(np.stack([rng.permutation(29) for _ in range(B)]).astype(np.int64))
    cur = model.score(S); best = cur.copy(); bestS = S.copy()
    ar = cp.arange(B)
    for it in range(steps):
        t = T0 * (T1 / T0) ** (it / steps)
        i = cp.random.randint(0, 29, B); j = (i + cp.random.randint(1, 29, B)) % 29
        S2 = S.copy(); S2[ar, i] = S[ar, j]; S2[ar, j] = S[ar, i]
        new = model.score(S2)
        acc = (new >= cur) | (cp.random.random(B) < cp.exp((new - cur) / t))
        S = cp.where(acc[:, None], S2, S); cur = cp.where(acc, new, cur)
        up = cur > best
        best = cp.where(up, cur, best); bestS = cp.where(up[:, None], S, bestS)
        if log and it % 500 == 0:
            log('    pas %d : température %.2f, meilleur %.0f, médiane %.0f' % (it, t, float(best.max()), float(cp.median(cur))))
    k = int(best.argmax())
    return cp.asnumpy(bestS[k]), float(best[k]), cp.asnumpy(best)


def affine_match(x, y):
    return max(int(((a * x + b) % 29 == y).sum()) for a in range(1, 29) for b in range(29))


def main():
    rng = np.random.default_rng(11)
    with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
        ws = spell.words(f.read(), 'R')
    half = len(ws) // 2; train = [w for w in ws[:half] if len(w) >= 3]
    rows = []
    for rep in range(3):
        t0 = time.time()
        o = half + int(rng.integers(0, len(ws) - half - 2900)); plain = ws[o:o + 2900]
        sigma = rng.permutation(29); key = rng.integers(0, 29, 6); inv = np.argsort(sigma)
        cw = []
        for w in plain:
            a = int(rng.integers(1, 29)); b = int(rng.integers(29))
            cw.append([int(sigma[(a * (x + key[j % 6]) + b) % 29]) for j, x in enumerate(w)])
        model = Model(cw, tables(train, key))
        true = float(model.score(cp.asarray(inv[None]))[0])
        rnd = cp.asnumpy(model.score(cp.asarray(np.stack([rng.permutation(29) for _ in range(512)]))))
        print('essai %d : score de la vraie σ %.0f ; σ au hasard %.0f ± %.0f (max %.0f)' % (rep, true, rnd.mean(), rnd.std(), rnd.max()), flush=True)
        for (B, steps, T0, T1) in ((1024, 4000, 40.0, 2.0), (1024, 12000, 80.0, 1.0)):
            S, sc, allb = anneal(model, B, steps, T0, T1, rng, log=lambda m: print(m, flush=True))
            ok = affine_match(S, inv)
            n_good = sum(affine_match(x, inv) >= 25 for x in [S])
            print('  recuit %d chaînes × %d pas : meilleur %.0f (vraie %.0f) ; runes justes à une affine près : %d / 29 ; chaînes ≥ 95 %% du score vrai : %d | %.0f s'
                  % (B, steps, sc, true, ok, int((allb >= true - 0.05 * abs(true - rnd.mean())).sum()), time.time() - t0), flush=True)
            rows.append(dict(essai=rep, B=B, pas=steps, meilleur=sc, vraie=true, hasard=float(rnd.mean()), justes=ok))
            if ok >= 27:
                break
    json.dump(rows, open(os.path.join(OUT, 'lot2_anneal.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
