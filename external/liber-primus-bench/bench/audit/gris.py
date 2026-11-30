# Pages en niveaux de gris (21) contre pages en couleur : le chiffre se comporte-t-il différemment ?
import sys, numpy as np
sys.path.insert(0, r'bench')
import layout
L = layout.layout(); c = L['c']; page = L['page']; w = L['word'] * 100 + L['sec']
gris = set(list(range(16, 22)) + [24, 25] + list(range(28, 32)) + list(range(41, 49)) + [50, 51, 52])
g = np.isin(page, list(gris))
print('pages %d ; runes en gris %d, en couleur %d' % (page.max() + 1, g.sum(), (~g).sum()))
d = L['d']
for name, m in (('gris', g), ('couleur', ~g)):
    ok = m & (d >= 0); k = np.bincount(c[m], minlength=29); n = m.sum()
    lag = 6; mm = (w[lag:] == w[:-lag]) & m[lag:]; hit = ((c[lag:] + 2 * c[:-lag] - 24) % 29 == 0)[mm]
    m5 = (w[5:] == w[:-5]) & m[5:]; e5 = (c[5:] == c[:-5])[m5]
    print('%-8s doublons %d / %d = %.2f %% | IoC %.4f | relation à 6 : %d / %d = %.1f %% | écho à 5 : %d / %d = %.1f %% | longueur moyenne des mots %.2f'
          % (name, (d[ok] == 0).sum(), ok.sum(), 100 * (d[ok] == 0).mean(), 29 * (k * (k - 1)).sum() / (n * (n - 1)), hit.sum(), mm.sum(), 100 * hit.mean(), e5.sum(), m5.sum(), 100 * e5.mean(), L['lw'][L['wst']][m[L['wst']]].mean()))
