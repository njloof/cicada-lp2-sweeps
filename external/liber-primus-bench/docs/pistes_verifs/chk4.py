import sys, numpy as np
sys.path.insert(0, r'bench')
import layout
L = layout.layout(); c = L['c']; pw, lw = L['pw'], L['lw']
rng = np.random.default_rng(2)
def g2(a, b):
    tab = np.zeros((29, 29)); np.add.at(tab, (a, b), 1)
    e = tab.sum(1, keepdims=True) * tab.sum(0, keepdims=True) / tab.sum()
    m = tab > 0
    return 2 * (tab[m] * np.log(tab[m] / e[m])).sum(), tab
starts = np.nonzero(pw == 0)[0]; ends = np.nonzero(pw == lw - 1)[0]
for name, a, b in (('1re x 2e', c[starts[lw[starts] > 1]], c[starts[lw[starts] > 1] + 1]),
                   ('avant-dernière x dernière', c[ends[lw[ends] > 1] - 1], c[ends[lw[ends] > 1]]),
                   ('toutes paires voisines dans le mot', c[np.nonzero(pw > 0)[0] - 1], c[np.nonzero(pw > 0)[0]])):
    s, tab = g2(a, b); nd = int(np.trace(tab)); nn = len(a); pd = nd / nn
    nul = []
    for _ in range(2000):
        x = rng.integers(0, 29, nn); d = np.where(rng.random(nn) < pd, 0, rng.integers(1, 29, nn)); nul.append(g2(x, (x + d) % 29)[0])
    nul = np.array(nul)
    # même nul mais avec les vraies marges de a
    nul2 = []
    for _ in range(2000):
        x = rng.permutation(a); d = np.where(rng.random(nn) < pd, 0, rng.integers(1, 29, nn)); nul2.append(g2(x, (x + d) % 29)[0])
    nul2 = np.array(nul2)
    print('%-36s n=%d doublons %d G=%.0f | nul M0 %.0f±%.0f p=%.3f | nul marges %.0f±%.0f p=%.3f' % (name, nn, nd, s, nul.mean(), nul.std(), (nul >= s).mean(), nul2.mean(), nul2.std(), (nul2 >= s).mean()))
