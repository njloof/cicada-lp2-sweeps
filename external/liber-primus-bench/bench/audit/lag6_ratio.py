# Si le chiffre est multiplicatif autour de la rune 8 :  c - 8 = a_j * u(lettre), avec a_(j+6) = -2 a_j et un codage u FIXE,
# alors le rapport (c_i - 8) / (c_(i-6) - 8), divisé par -2, vaut u(lettre_i)/u(lettre_(i-6)) : une loi « anglaise », pas plate.
import sys, numpy as np
sys.path.insert(0, r'bench')
import layout, randomness, spell
L = layout.layout(); c = L['c']; w = L['word'] * 100 + L['sec']; n = len(c)
inv = np.array([0] + [pow(a, -1, 29) for a in range(1, 29)])
dlog = np.zeros(29, int); x = 1
for k in range(28):
    dlog[x] = k; x = x * 2 % 29
def ratio_stats(cc, lag=6, centre=8):
    m = w[lag:] == w[:-lag]; a = (cc[:-lag][m] - centre) % 29; b = (cc[lag:][m] - centre) % 29
    ok = (a != 0) & (b != 0); r = (b[ok] * inv[a[ok]]) % 29
    k = np.bincount(r, minlength=29)[1:]                    # 28 rapports possibles
    peak = k[27 - 1]                                          # rapport -2 = 27
    rest = np.delete(k, 27 - 1); e = rest.sum() / 27
    return int(ok.sum()), int(peak), float(((rest - e) ** 2 / e).sum()), k
N, peak, chi, k = ratio_stats(c)
print('rapports (c_i - 8)/(c_(i-6) - 8) dans le mot : %d paires ; rapport -2 : %d ; χ² des 27 autres rapports : %.1f (26 ddl)' % (N, peak, chi))
rng = np.random.default_rng(4); secs = randomness.sections(); nul = [ratio_stats(np.concatenate(randomness.synth(secs, 86 / (n - 9), rng)))[2] for _ in range(1000)]
print('  nul (hasard) : χ² moyen %.1f, 95 %% %.1f ; p = %.3f' % (np.mean(nul), np.quantile(nul, .95), (1 + (np.array(nul) >= chi).sum()) / 1001))
# ce que donnerait le modèle multiplicatif à codage fixe (ordre Gematria, u = indice + s), clair anglais
with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
    stream = np.array([x for wd in spell.words(f.read()[:6000000], 'R') for x in wd])
pw = L['pw']; wid = np.cumsum(np.r_[0, w[1:] != w[:-1]]); nw = wid[-1] + 1
for s in (1, 3):
    sim = []
    for _ in range(60):
        o = rng.integers(0, len(stream) - n); p = stream[o:o + n]
        a = rng.integers(1, 29, (nw, 6))[wid, pw % 6]
        a = np.where(pw // 6 >= 1, (a * 27) % 29, a); a = np.where(pw // 6 >= 2, (a * 27) % 29, a)
        cc = (8 + a * ((p + s) % 29)) % 29
        sim.append(ratio_stats(cc)[1:3])
    sim = np.array(sim); print('  modèle multiplicatif, codage fixe u = indice + %d : pic %.0f ± %.0f ; χ² des autres rapports %.1f ± %.1f' % (s, sim[:, 0].mean(), sim[:, 0].std(), sim[:, 1].mean(), sim[:, 1].std()))
# même test, tous les centres possibles (au cas où le centre ne serait pas 8) : le pic -2 n'existe que pour 8 ?
print('  pic du rapport -2 selon le centre :', ' '.join('%d:%d' % (ce, ratio_stats(c, centre=ce)[1]) for ce in range(29)))
