# -*- coding: utf-8 -*-
"""L'espace entre deux mots compte-t-il comme une position ? (27/11, suite de REPORT11, piste 2)

Indice de départ : relation T à 5 runes d'écart à travers UNE coupure (307 pour 254, p ≈ 0,001 sous tous les modèles).
Si l'espace compte comme une position, la distance « virtuelle » est (écart en runes + nombre de coupures), et les deux
structures connues dans le mot (T à distance 6, égalité à distance 5) doivent reparaître aux distances virtuelles 6 et 5
à travers des coupures. Cases prédites, ANNONCÉES AVANT le calcul, en excluant la case qui a donné l'idée (5, 1) :
   T      : (4, 2), (3, 3)            [distance virtuelle 6]
   égalité: (4, 1), (3, 2), (2, 3)    [distance virtuelle 5]
Test : somme des z de ces 5 cases, contre les tirages des modèles M4, M5, M7 (mêmes générateurs que mechanisms.py).
Contrôle positif : un faux texte M5 dans lequel l'espace compte vraiment (le générateur voit une position vide entre les mots)
doit faire sortir la somme. Usage : python space_test.py [--reps 5000]
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mechanisms as me

PRED_T = [(4, 2), (3, 3)]
PRED_E = [(4, 1), (3, 2), (2, 3)]


def grids(X, Ly):
    """(R, 8, 4) comptes T et égalité, écart en runes 1..8 × coupures 0..3 (même section)."""
    R = X.shape[0]; gt = np.zeros((R, 8, 4)); ge = np.zeros((R, 8, 4)); TX = me.T[X]
    for d in range(1, 9):
        same, k = Ly.lag[d]
        ht = (X[:, d:] == TX[:, :-d]) & same; he = (X[:, d:] == X[:, :-d]) & same
        for kk in range(4):
            m = k == kk
            gt[:, d - 1, kk] = (ht & m).sum(1); ge[:, d - 1, kk] = (he & m).sum(1)
    return gt, ge


def score(gt, ge, mu_t, sd_t, mu_e, sd_e):
    s = 0
    for d, k in PRED_T:
        s = s + (gt[..., d - 1, k] - mu_t[d - 1, k]) / sd_t[d - 1, k]
    for d, k in PRED_E:
        s = s + (ge[..., d - 1, k] - mu_e[d - 1, k]) / sd_e[d - 1, k]
    return s


def spaced_layout(Ly):
    """Mise en page où chaque coupure de mot est une position vide (pour le contrôle positif)."""
    class L2: pass
    L2 = L2()
    n = Ly.n; cut = np.r_[False, (Ly.wid[1:] != Ly.wid[:-1]) & (Ly.sec[1:] == Ly.sec[:-1])]
    pos = np.arange(n) + np.cumsum(cut)                       # position de chaque rune dans le flux avec espaces
    return pos


def main():
    R = me.arg('--reps', 5000, int)
    Ly = me.Lay(); peng, byl = me.english('L'); pengR, bylR = me.english('R')
    gt0, ge0 = grids(Ly.c[None], Ly)
    rng = np.random.default_rng(3301)
    out = {}
    lines = []
    for name, sp in (('M4 R4', 'R'), ('M5 R4+echo5', 'R'), ('M7 torsion+nul+echo5', 'R'), ('M6 torsion+echo5', 'L'), ('M5 R4+echo5', 'L')):
        pe, by = (pengR, bylR) if sp == 'R' else (peng, byl)
        cfg = me.MODELS[name]; r = me.fit_r(Ly, pe) if cfg['nulls'] else 0.0
        GT, GE = [], []
        for r0 in range(0, R, 250):
            X = me.generate(cfg, min(250, R - r0), Ly, pe, by, r, rng)
            a, b = grids(X, Ly); GT.append(a); GE.append(b)
        GT = np.concatenate(GT); GE = np.concatenate(GE)
        mu_t, sd_t, mu_e, sd_e = GT.mean(0), GT.std(0) + 1e-9, GE.mean(0), GE.std(0) + 1e-9
        s_rep = score(GT, GE, mu_t, sd_t, mu_e, sd_e); s_obs = float(score(gt0[0], ge0[0], mu_t, sd_t, mu_e, sd_e))
        p = float((s_rep >= s_obs).mean())
        cells = {('T', d, k): (float(gt0[0, d - 1, k]), float(mu_t[d - 1, k]), float((gt0[0, d - 1, k] - mu_t[d - 1, k]) / sd_t[d - 1, k])) for d, k in PRED_T + [(5, 1)]}
        cells.update({('E', d, k): (float(ge0[0, d - 1, k]), float(mu_e[d - 1, k]), float((ge0[0, d - 1, k] - mu_e[d - 1, k]) / sd_e[d - 1, k])) for d, k in PRED_E})
        line = '%s (%s) : somme des z des 5 cases prédites %+.2f, P = %.4f | ' % (name, sp, s_obs, p) + ' ; '.join(
            '%s%d,%d obs %d att %.1f z %+.1f' % (t, d, k, o, m, z) for (t, d, k), (o, m, z) in cells.items())
        print(line, flush=True); lines.append(line)
        out['%s|%s' % (name, sp)] = dict(somme=s_obs, P=p, cases={'%s%d,%d' % key: v for key, v in cells.items()})
    # contrôle positif : génère M5 sur un flux « avec espaces » (chaque coupure = une rune fantôme supprimée ensuite)
    cfg = me.MODELS['M5 R4+echo5']; r = me.fit_r(Ly, pengR)
    pos = spaced_layout(Ly)

    class SL: pass
    S = SL(); n2 = int(pos[-1]) + 1
    keep = np.zeros(n2, bool); keep[pos] = True
    # mise en page du flux avec espaces : la rune fantôme appartient au mot suivant (elle fait la mémoire à travers la coupure)
    wid2 = np.zeros(n2, int); wid2[pos] = Ly.wid
    for i in range(n2 - 1, -1, -1):
        if not keep[i]: wid2[i] = wid2[i + 1]
    sec2 = np.zeros(n2, int); sec2[pos] = Ly.sec
    for i in range(n2 - 1, -1, -1):
        if not keep[i]: sec2[i] = sec2[i + 1]
    # mots « longs » = phrases d'une section : on fusionne tous les mots d'une même section pour que la mémoire traverse
    S.n = n2; S.sec = sec2; S.wid = sec2.copy(); S.wst = np.nonzero(np.r_[True, sec2[1:] != sec2[:-1]])[0]
    S.wlen = np.diff(np.r_[S.wst, n2]); S.nw = len(S.wst); S.pw = np.arange(n2) - S.wst[S.wid]; S.lw = S.wlen[S.wid]
    S.secfirst = np.r_[True, sec2[1:] != sec2[:-1]]
    cfg2 = dict(cfg); cfg2['nulls'] = None
    pos_scores = []
    for t in range(4):
        X2 = me.generate(cfg2, 50, S, pengR, bylR, 0.0, rng)[:, keep]
        a, b = grids(X2, Ly)
        GT, GE = [], []
        pos_scores.append(score(a, b, mu_t, sd_t, mu_e, sd_e))
    pos_scores = np.concatenate(pos_scores)
    line = 'contrôle positif (mémoire à travers les coupures) : somme des z médiane %+.1f, part > seuil 5 %% : %.2f' % (
        float(np.median(pos_scores)), float((pos_scores > np.quantile(s_rep, 0.95)).mean()))
    print(line, flush=True); lines.append(line)
    out['controle_positif'] = dict(mediane=float(np.median(pos_scores)))
    json.dump(out, open(os.path.join(me.OUT, 'space_test.json'), 'w'), indent=1)
    open(os.path.join(me.OUT, 'space_test.log'), 'a', encoding='utf-8').write(time.strftime('%Y-%m-%d %H:%M ') + '\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
