# La relation T survit-elle hors du mot si on compte autrement ?  Paires séparées par g coupures de mot (g = 1, 2),
# à tous les écarts en runes 1..10 ; et « espace compté comme une rune » (écart effectif = runes + coupures).
import sys, numpy as np
from math import exp, lgamma, log
sys.path.insert(0, r'bench')
import layout
L = layout.layout(); c = L['c']; sec = L['sec']; wd = L['word'] + L['sec'] * 100000
T = lambda x: (24 - 2 * x) % 29
def ptail(k, mu):
    s = 0.0
    for j in range(int(k)): s += exp(-mu + j * log(mu) - lgamma(j + 1))
    return max(1 - s, 1e-300)
wi = np.cumsum(np.r_[0, wd[1:] != wd[:-1]])            # numéro de mot global
print('T(x) = 24 - 2x : paires selon le nombre de coupures de mot g entre les deux runes, et l\'écart en runes')
for g in (0, 1, 2):
    row = []
    for lag in range(1, 11):
        m = (wi[lag:] - wi[:-lag] == g) & (sec[lag:] == sec[:-lag])
        k = int((c[lag:][m] == T(c[:-lag][m])).sum()); N = int(m.sum())
        row.append('%d:%d/%d%s' % (lag, k, N, '*' if N and ptail(k, N / 29) < 0.003 else ''))
    print('  g=%d  ' % g + '  '.join(row))
print('toutes relations affines, paires à g = 1 coupure : meilleure par écart')
for lag in range(1, 9):
    m = (wi[lag:] - wi[:-lag] == 1) & (sec[lag:] == sec[:-lag]); x = c[:-lag][m]; y = c[lag:][m]; N = len(x); best = (1, 0, 0, 0)
    for a in range(1, 29):
        k = np.bincount((y - a * x) % 29, minlength=29); b = int(k.argmax()); p = ptail(int(k[b]), N / 29)
        if p < best[0]: best = (p, a, b, int(k[b]))
    print('  écart %d (N=%d) : c = %d c\' + %d : %d (attendu %.1f ; p %.1e, × 812 = %.2g)' % (lag, N, best[1], best[2], best[3], N / 29, best[0], min(1, best[0] * 812)))
# position comptée depuis la FIN du mot ou depuis le début : la relation dépend-elle de (position mod 6) ?
lag = 6; m = wd[lag:] == wd[:-lag]; idx = np.nonzero(m)[0]; hit = c[idx + lag] == T(c[idx])
print('dans le mot, selon la position de la 2e rune comptée depuis la fin :', ' '.join('%d:%d/%d' % (r, hit[(L['lw'][idx] - 1 - L['pw'][idx] - lag) == r].sum(), ((L['lw'][idx] - 1 - L['pw'][idx] - lag) == r).sum()) for r in range(6)))
