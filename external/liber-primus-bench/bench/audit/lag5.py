import sys, numpy as np
sys.path.insert(0, r'bench')
import layout, randomness
L = layout.layout(); c = L['c']; n = len(c); w = L['word'] * 100 + L['sec']; sec = L['sec']
def table(cc):
    out = {}
    for lag in range(2, 13):
        same = w[lag:] == w[:-lag]; ss = sec[lag:] == sec[:-lag]; eq = cc[lag:] == cc[:-lag]
        out[('mot', lag)] = (int(eq[same].sum()), int(same.sum()))
        out[('hors mot', lag)] = (int(eq[ss & ~same].sum()), int((ss & ~same).sum()))
    return out
obs = table(c)
rng = np.random.default_rng(5); secs = randomness.sections(); pd = 86 / (n - 9)
nul = {k: [] for k in obs}
for _ in range(3000):
    cc = np.concatenate(randomness.synth(secs, pd, rng))
    for k, v in table(cc).items(): nul[k].append(v[0])
zmax = []
print('cas          lag   égalités / paires    taux    nul moy   z')
Z = {}
for k, (e, m) in obs.items():
    a = np.array(nul[k]); z = (e - a.mean()) / a.std(); Z[k] = z
    if abs(z) > 1.8 or k[1] == 5: print('%-9s %5d   %5d / %5d   %.2f %%   %.1f   %+.2f' % (k[0], k[1], e, m, 100 * e / m, a.mean(), z))
# max |z| sur la famille, sous le nul
A = np.array([[ (nul[k][i] - np.mean(nul[k])) / np.std(nul[k]) for k in obs] for i in range(3000)])
mx = np.abs(A).max(1); zo = max(abs(z) for z in Z.values())
print('max |z| observé %.2f ; sous le nul : médiane %.2f, 99 %% %.2f ; p famille = %.4f (22 cas)' % (zo, np.median(mx), np.quantile(mx, .99), (1 + (mx >= zo).sum()) / 3001))
# par moitié de texte
for name, m in (('sections 0-3', sec <= 3), ('sections 4-8', sec >= 4)):
    lag = 5; same = (w[lag:] == w[:-lag]) & m[lag:]; eq = c[lag:] == c[:-lag]
    e, t = int(eq[same].sum()), int(same.sum()); p = 1 / 29
    print('%s lag 5 dans le mot : %d / %d = %.2f %% (z %+.2f)' % (name, e, t, 100 * e / t, (e - t * p) / np.sqrt(t * p * (1 - p))))
