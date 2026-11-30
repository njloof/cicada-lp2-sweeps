# Relations affines c_i = a*c_(i-L) + b DANS le mot, par écart L : les 3 meilleures par écart, avec p de Poisson exact.
import sys, numpy as np
from math import exp, lgamma, log
sys.path.insert(0, r'bench')
import layout
L_ = layout.layout(); c = L_['c']; w = L_['word'] * 100 + L_['sec']
def ptail(k, mu):          # P(X >= k), X ~ Poisson(mu)
    s = 0.0
    for j in range(0, k):
        s += exp(-mu + j * log(mu) - lgamma(j + 1))
    return max(1 - s, 1e-300)
for lag in range(1, 10):
    m = w[lag:] == w[:-lag]; x = c[:-lag][m]; y = c[lag:][m]; N = len(x)
    rows = []
    for a in range(1, 29):
        k = np.bincount((y - a * x) % 29, minlength=29)
        for b in range(29):
            if lag == 1 and a == 1 and b == 0: continue
            rows.append((ptail(int(k[b]), N / 29), a, b, int(k[b])))
    rows.sort()
    print('écart %d (%5d paires, attendu %.1f) : ' % (lag, N, N / 29) + ' | '.join('c=%d*c\'+%d : %d (p %.1e, ×%d=%.2g)' % (a, b, k, p, len(rows), min(1, p * len(rows))) for p, a, b, k in rows[:3]))
# la relation T(x) = 24 - 2x aux écarts 3, 6, 9 et l'égalité aux écarts 5, 10
T = lambda x: (24 - 2 * x) % 29
for lag in (3, 6, 9, 12):
    m = w[lag:] == w[:-lag]; k = int((c[lag:][m] == T(c[:-lag][m])).sum()); N = int(m.sum())
    print('T à l\'écart %2d : %d / %d (attendu %.1f, p %.1e)' % (lag, k, N, N / 29, ptail(k, N / 29)))
for lag in (5, 10):
    m = w[lag:] == w[:-lag]; k = int((c[lag:][m] == c[:-lag][m]).sum()); N = int(m.sum())
    print('égalité à l\'écart %2d : %d / %d (attendu %.1f, p %.1e)' % (lag, k, N, N / 29, ptail(k, N / 29)))
