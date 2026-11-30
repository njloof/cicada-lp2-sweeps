# -*- coding: utf-8 -*-
"""Lot 2 bis : même famille (alphabet caché + affine libre par mot + clé par position), AVEC ~10 % de runes de bourrage.

Les tables de formes canoniques sont apprises sur de l'anglais auquel on a ajouté du bourrage (une rune au hasard après
chaque rune réelle avec la probabilité Q) : un « mot de 3 runes » du chiffré est alors soit un vrai mot de 3 runes, soit
un mot de 2 runes plus un nul. Étape A seulement (841 clés), beaucoup de chaînes. Mesure : écart meilleur - médiane.
Usage : python lot2_nulls.py
"""
import os, sys, json, time
import numpy as np
import spell, layout, randomness
import lot2_anneal as la
import lot2_stage as st

OUT = st.OUT
Q = 0.1065


def add_nulls(words, rng, keyed):
    """keyed : le nul prend la place d'une position de clé (la clé avance) -> on marque le nul par -1."""
    out = []
    for w in words:
        x = []
        for ch in w:
            x.append(ch)
            if rng.random() < Q:
                x.append(-1)
        out.append(x)
    return out


def tables3_nulls(train, rng):
    """Tables (841 clés × 841 codes) pour des mots de 3 runes observées, nuls compris (nul = rune uniforme)."""
    T = np.zeros((841, 841), np.float64)
    W = [w for w in add_nulls(train, rng, True) if len(w) == 3]
    clean = np.array([w for w in W if -1 not in w], np.int64)
    frac_dirty = 1 - len(clean) / len(W)
    for k1 in range(29):
        for k2 in range(29):
            X = (clean + np.array([0, k1, k2])) % 29
            cnt = np.bincount(la.canon_np(X), minlength=841).astype(np.float64)
            p = cnt / cnt.sum()
            T[k1 * 29 + k2] = np.log((1 - frac_dirty) * p + frac_dirty / 813.0 + 1e-6)
    return T.astype(np.float32), frac_dirty


def main():
    logf = open(os.path.join(OUT, 'lot2_nulls.log'), 'a', encoding='utf-8')
    def log(msg):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
        print(line, flush=True); logf.write(line + '\n'); logf.flush()
    st.THR = 1e9
    rng = np.random.default_rng(1212)
    L = layout.layout(); c = L['c']; wst = L['wst']; n = len(c)
    words_of = lambda cc: [cc[a:b].tolist() for a, b in zip(wst, np.r_[wst[1:], n])]
    res = {}
    for model in ('R', 'L'):
        ws = st.dict3(model); half = len(ws) // 2; train = [w for w in ws[:half] if len(w) >= 2]
        T, fd = tables3_nulls(train[:400000], rng)
        log('%s : part des mots de 3 runes contenant un nul : %.0f %%' % (model, 100 * fd))
        runs = []
        for r in range(4):
            o = half + int(rng.integers(0, len(ws) - half - 2700)); plain = ws[o:o + 2620]
            sigma = rng.permutation(29); key = rng.integers(0, 29, 12); cw = []
            for w in add_nulls(plain, rng, True):
                a = int(rng.integers(1, 29)); b = int(rng.integers(29)); j = 0; x = []
                for ch in w:
                    if ch < 0:
                        x.append(int(rng.integers(29)))
                    else:
                        x.append(int(sigma[(a * (ch + key[j % 12]) + b) % 29])); j += 1      # la clé n'avance pas sur un nul
                cw.append(x)
            runs.append(('planté %d' % r, cw, (np.argsort(sigma), key)))
        for r in range(2):
            runs.append(('hasard %d' % r, words_of(np.concatenate(randomness.synth(randomness.sections(), 86 / (n - 9), rng))), None))
        runs.append(('LIBER PRIMUS', words_of(c), None))
        for label, cw, truth in runs:
            best, state, nw = st.stage_a(cw, T, 16384, lambda m: None, seed=int(rng.integers(1, 5000)))
            o = int(np.argmax(best)); gap = float(best[o] - np.median(best)); top = np.sort(best)[::-1]
            extra = ''
            if truth is not None:
                inv, key = truth; kt = int((key[1] - key[0]) % 29 * 29 + (key[2] - key[0]) % 29)
                extra = ' | runes justes %d/29, clé juste %s' % (la.affine_match(state[o].astype(np.int64), inv), o == kt)
            log('%s | %-12s : écart %4.0f (2e clé : %.0f)%s' % (model, label, gap, top[1] - np.median(best), extra))
            res['%s|%s' % (model, label)] = dict(ecart=gap, second=float(top[1] - np.median(best)))
    json.dump(res, open(os.path.join(OUT, 'lot2_nulls.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
