import sys, numpy as np
sys.path.insert(0, r'bench')
import lot2_search as ls
INV = ls.INV
def pairs(P, h):
    d2 = (h[P[:, 1]] - h[P[:, 0]]) % 29; d3 = (h[P[:, 2]] - h[P[:, 0]]) % 29
    k = np.bincount((d3 * INV[d2]) % 29, minlength=29)[2:]
    return int((k * (k - 1) // 2).sum()), len(P), k
rng = np.random.default_rng(77)
for rep in range(3):
    c, wst, inv = ls.plant(rng); P = ls.prefixes(c, wst)
    s, n, k = pairs(P, inv); e = n * (n - 1) / 2 / 27
    rnd = [pairs(P, rng.permutation(29))[0] for _ in range(300)]
    print('texte planté %d : %d mots utiles ; vraie σ : %d paires (hasard %.0f ± %.0f) ; IoC des ρ = %.2f' % (rep, n, s, np.mean(rnd), np.std(rnd), s / e))
    for m in (8, 9, 10, 11, 12):
        S, cov = ls.choose_set(P, m, np.random.default_rng(rep), tries=60)
        Pm = P[np.isin(P, S).all(1)]
        st = pairs(Pm, inv)[0]; rn = np.array([pairs(Pm, rng.permutation(29))[0] for _ in range(4000)])
        print('   m=%2d : %3d mots couverts ; vraie σ %d paires ; hasard %.1f ± %.1f (max de 4000 : %d) ; z = %.1f' % (m, cov, st, rn.mean(), rn.std(), rn.max(), (st - rn.mean()) / rn.std()))
