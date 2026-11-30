import sys, numpy as np
sys.path.insert(0, r'bench')
import layout
L = layout.layout(); c = L['c']; n = len(c); page = L['page']; w = L['word']*100 + L['sec']
dbl = np.zeros(n, bool); dbl[1:] = (c[1:] == c[:-1]) & ~L['first_sec'][1:]
print('doublons', dbl.sum())
# par page : taux de doublons vs longueur moyenne des mots
P = np.unique(page); rd, ml, nr = [], [], []
for p in P:
    m = page == p; ws = w[m]
    _, cnt = np.unique(ws, return_counts=True)
    rd.append(dbl[m].sum() / m.sum()); ml.append(cnt.mean()); nr.append(m.sum())
rd = np.array(rd); ml = np.array(ml); nr = np.array(nr)
r = np.corrcoef(rd, ml)[0, 1]
# nul par permutation des étiquettes de page des doublons (garder longueurs)
rng = np.random.default_rng(0); null = []
for _ in range(5000):
    # redistribuer les 86 doublons au hasard sur les positions
    d2 = np.zeros(n, bool); d2[rng.choice(np.arange(1, n), dbl.sum(), replace=False)] = True
    rr = np.array([d2[page == p].sum() / (page == p).sum() for p in P])
    null.append(np.corrcoef(rr, ml)[0, 1])
null = np.array(null); print('corr pages (taux doublons, longueur moy. mots) = %.3f ; p unilatéral (>=) %.3f' % (r, (null >= r).mean()))
# fenêtre T7
W0, W1 = 2787, 4436
inw = (np.arange(n) >= W0) & (np.arange(n) <= W1)
def mlen(mask):
    _, cnt = np.unique(w[mask], return_counts=True); return cnt.mean(), len(cnt)
print('fenêtre T7 : doublons %d ; longueur moy. %.3f (%d mots) ; dehors %.3f' % (dbl[inw].sum(), *mlen(inw), mlen(~inw)[0]))
# runes des doublons
print('runes des doublons :', np.bincount(c[dbl], minlength=29))
# contingence 1re rune x j-ième rune dans le mot ; dernière x j
from scipy.stats import chi2_contingency
pw, lw = L['pw'], L['lw']
starts = np.nonzero(pw == 0)[0]
for j in range(1, 5):
    ok = starts[(lw[starts] > j)]
    tab = np.zeros((29, 29)); np.add.at(tab, (c[ok], c[ok + j]), 1)
    tab = tab[tab.sum(1) > 0][:, tab.sum(0) > 0]
    ch, p, dof, _ = chi2_contingency(tab)
    print('1re rune x position %d : n=%d chi2 %.0f ddl %d p %.3f' % (j + 1, len(ok), ch, dof, p))
ends = np.nonzero(pw == lw - 1)[0]
for j in range(1, 4):
    ok = ends[lw[ends] > j]
    tab = np.zeros((29, 29)); np.add.at(tab, (c[ok], c[ok - j]), 1)
    ch, p, dof, _ = chi2_contingency(tab)
    print('dernière x dernière-%d : n=%d chi2 %.0f ddl %d p %.3f' % (j, len(ok), ch, dof, p))
