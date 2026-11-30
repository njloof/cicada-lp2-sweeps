# -*- coding: utf-8 -*-
"""Lot 2, vérification en deux temps (pour ne pas rater un cas où l'étape A sort à peine du bruit).

Pour chaque orthographe : étape A complète (pas d'arrêt anticipé), puis, pour les 40 meilleures clés (k1, k2), on garde
la σ trouvée et on cherche k3 avec les mots de 4 runes. Mesure : séparation = (score de la meilleure valeur de k3) -
(score de la deuxième). Une vraie solution donne plusieurs centaines ; du bruit, quelques dizaines.
Même mesure sur un texte planté et sur un texte au hasard.
Usage : python lot2_final.py
"""
import os, sys, json, time
import numpy as np
import cupy as cp
import spell, layout, randomness
import lot2_anneal as la
import lot2_stage as st

OUT = st.OUT


def sep_scan(cw, train, best, state, ntop=40):
    out = []
    W4 = [w for w in cw if len(w) == 4]
    C4 = cp.asarray(np.array(W4, np.int64))
    inv = cp.asarray(la.INV); pw = cp.asarray(la.PW)
    D4 = np.array([w for w in train if len(w) == 4], np.int64)
    for k in np.argsort(-best)[:ntop]:
        h = cp.asarray(state[k].astype(np.int64))
        H = h[C4]; d = (H - H[:, :1]) % 29; nz = d != 0
        piv = cp.where(nz.any(1), cp.take_along_axis(d, nz.argmax(1)[:, None], 1)[:, 0], 1)
        code = cp.asnumpy(((d * inv[piv][:, None]) % 29)[:, 1:] @ pw[:3])
        sc = []
        for k3 in range(29):
            X = (D4 + np.array([0, k // 29, k % 29, k3])) % 29
            cnt = np.bincount(la.canon_np(X), minlength=29 ** 3).astype(np.float64) + 0.02
            sc.append(float(np.log(cnt / cnt.sum())[code].sum()))
        s = sorted(sc)
        out.append((s[-1] - s[-2], int(k), int(np.argmax(sc)), s[-1]))
    return sorted(out, reverse=True)


def main():
    logf = open(os.path.join(OUT, 'lot2_final.log'), 'a', encoding='utf-8')
    def log(msg):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
        print(line, flush=True); logf.write(line + '\n'); logf.flush()
    st.THR = 1e9
    L = layout.layout(); c = L['c']; wst = L['wst']; n = len(c)
    words_of = lambda cc: [cc[a:b].tolist() for a, b in zip(wst, np.r_[wst[1:], n])]
    rng = np.random.default_rng(2026); res = {}
    for model in spell.MODELS:
        ws = st.dict3(model); half = len(ws) // 2; train = [w for w in ws[:half] if len(w) >= 3]
        T = st.tables3(train)
        runs = []
        for r in range(2):
            o = half + int(rng.integers(0, len(ws) - half - 2900)); plain = ws[o:o + 2900]
            sigma = rng.permutation(29); key = rng.integers(0, 29, 6); cw = []
            for w in plain:
                a = int(rng.integers(1, 29)); b = int(rng.integers(29))
                cw.append([int(sigma[(a * (x + key[j % 6]) + b) % 29]) for j, x in enumerate(w)])
            runs.append(('planté %d' % r, cw, 2048))
        runs.append(('hasard', words_of(np.concatenate(randomness.synth(randomness.sections(), 86 / (n - 9), rng))), 4096))
        runs.append(('LIBER PRIMUS', words_of(c), 8192))
        for label, cw, chains in runs:
            best, state, nw = st.stage_a(cw, T, chains, lambda m: None, seed=int(rng.integers(1, 5000)))
            gap = float(best.max() - np.median(best))
            s = sep_scan(cw, train, best, state)
            log('%s | %-12s : écart étape A %4.0f | séparation sur les mots de 4 runes : %s' % (model, label, gap, ' '.join('%.0f' % x[0] for x in s[:5])))
            res['%s|%s' % (model, label)] = dict(ecart=gap, separations=[x[0] for x in s[:10]], cle=s[0][1], k3=s[0][2])
    json.dump(res, open(os.path.join(OUT, 'lot2_final.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
