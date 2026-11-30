# -*- coding: utf-8 -*-
"""Lot 2, test de faisabilité : « un alphabet caché commun + une transformation affine libre par mot ».

Famille (celle que le journal public du 12/11 n'a pas pu trancher) :
    dans le mot w, position j :   h = a_w · (lettre_j + k_(j mod P)) + b_w  (mod 29),   rune = σ(h)
    σ : alphabet caché (une permutation des 29 runes, la même pour tout le texte) ; k : clé par position, période P ;
    (a_w, b_w) : 812 possibilités, LIBRES pour chaque mot.
Question : le texte contient-il assez d'information pour retrouver σ ?  Chaque mot « paie » log(812) = 6,7 unités pour
son (a, b) libre ; un mot anglais n'en rapporte guère plus. On mesure, sur des textes PLANTÉS de la taille du Liber Primus :
    E = score(vraie σ, vraie k) - score(σ au hasard)      (score = somme sur les mots de log moyenne_(a,b) P_anglais(mot déchiffré))
et on le compare à ce que coûte le choix de σ : log(29!) = 71,3 (+ log 29^(P-1) pour la clé).
Puis : une montée locale partie du hasard retrouve-t-elle σ ? Et partie de la vraie σ avec 2 runes échangées ?
Usage : python lot2_power.py
"""
import os, sys, json, time
from math import lgamma, log
import numpy as np
import cupy as cp
import spell

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'campaign')
LMAX = 12
NW = 2900


def english_words(model='R'):
    with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
        return spell.words(f.read(), model)


def word_lm(ws):
    """Quadrigrammes de lettres AVEC bornes de mot (symbole 29) : log P(mot)."""
    cnt = np.full(30 ** 4, 0.05)
    for w in ws:
        s = [29, 29, 29] + list(w) + [29]
        for i in range(3, len(s)):
            cnt[((s[i - 3] * 30 + s[i - 2]) * 30 + s[i - 1]) * 30 + s[i]] += 1
    cnt = cnt.reshape(-1, 30)
    return np.log(cnt / cnt.sum(1, keepdims=True)).astype(np.float32).reshape(-1)


def pack(words):
    """(W, LMAX) rempli de -1, et longueurs."""
    M = np.full((len(words), LMAX), -1, np.int16)
    for i, w in enumerate(words):
        M[i, :min(len(w), LMAX)] = w[:LMAX]
    return M


INVA = np.array([0] + [pow(a, -1, 29) for a in range(1, 29)], np.int32)


class Scorer:
    def __init__(self, lm, P):
        self.lm = cp.asarray(lm); self.P = P

    def score(self, C, sig_inv, keys):
        """C : (W, LMAX) runes chiffrées (cupy int32, -1 = vide). sig_inv : (B, 29) σ⁻¹. keys : (B, P).
        Renvoie (B,) : somme sur les mots de log[ moyenne sur (a, b) de P(mot déchiffré) ]."""
        B = sig_inv.shape[0]; W = C.shape[0]
        valid = C >= 0
        H = sig_inv[:, cp.maximum(C, 0)]                                  # (B, W, L)
        kj = keys[:, cp.arange(LMAX) % self.P]                            # (B, L)
        tot = cp.zeros(B, cp.float64)
        bs = cp.arange(29, dtype=cp.int32)[None, None, :, None]           # b
        acc = None
        for a in range(1, 29):
            p = (int(INVA[a]) * (H[:, :, None, :] - bs) - kj[:, None, None, :]) % 29      # (B, W, 29, L)
            p = cp.where(valid[None, :, None, :], p, 29)
            ctx = cp.full((B, W, 29), (29 * 30 + 29) * 30 + 29, cp.int32)
            lp = cp.zeros((B, W, 29), cp.float32)
            for j in range(LMAX):
                x = p[..., j].astype(cp.int32)
                done = cp.zeros_like(lp, dtype=bool) if j == 0 else (p[..., j - 1] == 29)
                lp += cp.where(done, 0, self.lm[ctx * 30 + x])
                ctx = (ctx % 900) * 30 + x
            lp += cp.where(p[..., LMAX - 1] == 29, 0, self.lm[ctx * 30 + 29])          # fin de mot si le mot remplit tout
            m = lp.max(2, keepdims=True)
            s = m[..., 0] + cp.log(cp.exp(lp - m).sum(2))                               # logsumexp sur b
            acc = s if acc is None else cp.logaddexp(acc, s)
            del p, lp
        return cp.asnumpy((acc - log(812)).sum(1).astype(cp.float64))


def encrypt(words, sigma, key, P, rng):
    out = []
    for w in words:
        a = int(rng.integers(1, 29)); b = int(rng.integers(29))
        out.append([int(sigma[(a * (x + key[j % P]) + b) % 29]) for j, x in enumerate(w[:LMAX])])
    return out


def main():
    t0 = time.time()
    rng = np.random.default_rng(2)
    ws = [w for w in english_words() if len(w) >= 1]
    half = len(ws) // 2
    lm = word_lm(ws[:half])
    res = {}
    for P in (5, 6):
        sc = Scorer(lm, P)
        ev, ev_key, climbs = [], [], []
        for rep in range(4):
            o = half + int(rng.integers(0, len(ws) - half - NW)); plain = ws[o:o + NW]
            sigma = rng.permutation(29); key = rng.integers(0, 29, P); key[0] = 0
            C = cp.asarray(pack(encrypt(plain, sigma, key, P, rng)).astype(np.int32))
            inv = np.argsort(sigma)
            # vraie σ ; vraie σ + clé au hasard ; σ au hasard + vraie clé ; tout au hasard
            B = 24
            S = np.stack([inv] + [rng.permutation(29) for _ in range(B - 1)]); K = np.tile(key, (B, 1))
            s1 = sc.score(C, cp.asarray(S.astype(np.int32)), cp.asarray(K.astype(np.int32)))
            Kr = rng.integers(0, 29, (B, P)); Kr[:, 0] = 0; Kr[0] = key
            S2 = np.tile(inv, (B, 1))
            s2 = sc.score(C, cp.asarray(S2.astype(np.int32)), cp.asarray(Kr.astype(np.int32)))
            # vraie σ avec 2 runes échangées
            S3 = np.tile(inv, (B, 1))
            for i in range(1, B):
                x, y = rng.choice(29, 2, replace=False); S3[i, [x, y]] = S3[i, [y, x]]
            s3 = sc.score(C, cp.asarray(S3.astype(np.int32)), cp.asarray(K.astype(np.int32)))
            ev.append(s1[0] - s1[1:].mean()); ev_key.append(s2[0] - s2[1:].mean())
            print('P=%d essai %d : vraie %.1f | σ au hasard %.1f ± %.1f (max %.1f) | vraie σ, clé au hasard %.1f ± %.1f | vraie σ, 2 runes échangées %.1f ± %.1f | %.0f s'
                  % (P, rep, s1[0], s1[1:].mean(), s1[1:].std(), s1[1:].max(), s2[1:].mean(), s2[1:].std(), s3[1:].mean(), s3[1:].std(), time.time() - t0), flush=True)
            if rep < 2:
                # montée locale (meilleur échange parmi 60 tirés), vraie clé donnée, départ au hasard
                cur = rng.permutation(29); cs = float(sc.score(C, cp.asarray(cur[None].astype(np.int32)), cp.asarray(key[None].astype(np.int32)))[0])
                for it in range(40):
                    cand = np.tile(cur, (60, 1))
                    for i in range(60):
                        x, y = rng.choice(29, 2, replace=False); cand[i, [x, y]] = cand[i, [y, x]]
                    s = sc.score(C, cp.asarray(cand.astype(np.int32)), cp.asarray(np.tile(key, (60, 1)).astype(np.int32)))
                    j = int(s.argmax())
                    if s[j] > cs:
                        cs = float(s[j]); cur = cand[j]
                # combien de positions de σ⁻¹ sont justes, à une transformation affine près (indétermination du modèle) ?
                best = max(int(((a * cur + b) % 29 == inv).sum()) for a in range(1, 29) for b in range(29))
                climbs.append((cs, best)); print('    montée locale (clé connue) : score %.1f (vraie %.1f) ; runes justes à une affine près : %d / 29 | %.0f s' % (cs, s1[0], best, time.time() - t0), flush=True)
        res[P] = dict(evidence_sigma=[float(x) for x in ev], evidence_cle=[float(x) for x in ev_key], montees=climbs,
                      cout=lgamma(30) - log(812) + (P - 1) * log(29))
        print('P=%d : information en faveur de la vraie σ : %.0f ± %.0f unités log ; coût du choix de σ et de la clé : %.0f' % (P, np.mean(ev), np.std(ev), res[P]['cout']))
    json.dump(res, open(os.path.join(OUT, 'lot2_power.json'), 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
