import sys, os, numpy as np
sys.path.insert(0, r'bench')
import gp
from math import comb
SOLVED = ['0_koan_1', '0_loss_of_divinity', '0_warning', '0_welcome', '0_wisdom', 'jpg107-167', 'jpg229', 'p56_an_end', 'p57_parable']
def wl(names, prefix=''):
    out = []
    for nm in names:
        toks = gp.parse(open(os.path.join(gp.PAGES, prefix + nm + '.txt'), encoding='utf-8').read())
        out += [len(w) for w in gp.words(toks)]
    return np.array(out)
u = wl(gp.UNSOLVED); s = wl(SOLVED, 'solved_') if os.path.exists(os.path.join(gp.PAGES, 'solved_0_koan_1.txt')) else wl(SOLVED)
print('non résolu : %d mots, moyenne %.3f | résolu (clair) : %d mots, moyenne %.3f | rapport %.3f' % (len(u), u.mean(), len(s), s.mean(), u.mean() / s.mean()))
K = 15
hu = np.bincount(np.minimum(u, K), minlength=K + 1)[1:].astype(float)
hs = np.bincount(np.minimum(s, K), minlength=K + 1).astype(float) / len(s)
def model(q, mode):
    # mode 'in' : chaque rune réelle est suivie d'un nul avec la probabilité q (dans le même mot) ; L -> L + Bin(L, q)
    # mode 'gap': L + 1 intervalles (les deux bords comptent pour moitié)
    out = np.zeros(4 * K)
    for L in range(1, K + 1):
        n = L if mode == 'in' else L
        for k in range(0, n + 1):
            out[L + k] += hs[L] * comb(n, k) * q ** k * (1 - q) ** (n - k)
    m = np.zeros(K + 1); m[:K] = out[:K]; m[K] = out[K:].sum()
    return m[1:]
def chi(m):
    e = m * hu.sum()
    # regrouper les longueurs >= 11
    o2 = np.r_[hu[:10], hu[10:].sum()]; e2 = np.r_[e[:10], e[10:].sum()]
    return ((o2 - e2) ** 2 / e2).sum(), len(o2) - 1
c0, d0 = chi(model(0, 'in')); print('sans nuls : χ² %.1f (%d ddl)' % (c0, d0))
best = min(((chi(model(q, 'in'))[0], q) for q in np.arange(0.0, 0.3, 0.005)))
print('meilleur taux de nuls par rune réelle : q = %.3f -> χ² %.1f (%d ddl)' % (best[1], best[0], d0 - 1))
for q in (0.05, 0.08, 0.10, 0.106, 0.12, 0.15):
    print('   q = %.3f : χ² %.1f | moyenne prédite %.3f' % (q, chi(model(q, 'in'))[0], s.mean() * (1 + q)))
q = 86 * 29 / 2 / len(np.concatenate([gp.unsolved_corpus()[x][1] for x in gp.UNSOLVED])); qr = q / (1 - q)
print('taux de nuls déduit des 86 doublons : %.4f du texte, soit %.4f par rune réelle -> χ² %.1f' % (q, qr, chi(model(qr, 'in'))[0]))
# incertitude d'échantillonnage du texte résolu (740 mots) : bootstrap du χ² minimal
rng = np.random.default_rng(1); mins = []
for _ in range(300):
    sb = rng.choice(s, len(s)); hs = np.bincount(np.minimum(sb, K), minlength=K + 1).astype(float) / len(sb)
    mins.append(min((chi(model(qq, 'in'))[0], qq) for qq in np.arange(0.0, 0.3, 0.01)))
mins = np.array(mins); print('bootstrap du résolu : q optimal %.3f ± %.3f ; χ² min médian %.1f (5 %% : %.1f)' % (mins[:, 1].mean(), mins[:, 1].std(), np.median(mins[:, 0]), np.quantile(mins[:, 0], .05)))
print('histogramme non résolu (%) :', np.round(100 * hu / hu.sum(), 1)[:12])
hs = np.bincount(np.minimum(s, K), minlength=K + 1).astype(float) / len(s)
print('résolu (%)                :', np.round(100 * hs[1:13], 1))
print('résolu + nuls q=0.106 (%) :', np.round(100 * model(0.106, 'in')[:12], 1))
