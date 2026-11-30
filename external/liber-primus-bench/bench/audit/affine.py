import sys, numpy as np
sys.path.insert(0, r'bench')
import layout, randomness
L = layout.layout(); c = L['c']; n = len(c); w = L['word'] * 100 + L['sec']; sec = L['sec']
LAGS = range(1, 13)
def scan(cc):
    """Pour chaque écart et chaque relation affine c_i = a*c_(i-lag) + b (a = 1..28) : z du nombre de paires, dans le mot."""
    Z = np.zeros((13, 29, 29)); CNT = np.zeros((13, 29, 29), int)
    for lag in LAGS:
        m = w[lag:] == w[:-lag]
        x = cc[:-lag][m]; y = cc[lag:][m]; N = len(x)
        for a in range(1, 29):
            b = (y - a * x) % 29
            k = np.bincount(b, minlength=29); CNT[lag, a] = k
            Z[lag, a] = (k - N / 29) / np.sqrt(N / 29 * 28 / 29)
    return Z, CNT
Z, CNT = scan(c)
flat = [(Z[l, a, b], l, a, b, CNT[l, a, b]) for l in LAGS for a in range(1, 29) for b in range(29)]
flat.sort(reverse=True)
print('les 8 relations les plus fortes (dans le mot) : z, écart, a, b, nombre')
for z, l, a, b, k in flat[:8]: print('  z %+.2f  écart %d  c_i = %d*c_(i-%d) + %d  : %d paires (attendu %.1f)' % (z, l, a, l, b, k, (w[l:] == w[:-l]).sum() / 29))
print('relation rapportée : écart 6, c_i = 24 - 2 c_(i-6) -> a=27, b=24 : %d paires, z %+.2f ; sens inverse c_(i-6) = 24 - 2 c_i -> a=14,b=12 : %d, z %+.2f' % (CNT[6, 27, 24], Z[6, 27, 24], CNT[6, 14, 12], Z[6, 14, 12]))
rng = np.random.default_rng(8); secs = randomness.sections(); pd = 86 / (n - 9); mx = []
for _ in range(300):
    cc = np.concatenate(randomness.synth(secs, pd, rng)); zz, _ = scan(cc); mx.append(zz[1:, 1:].max())
mx = np.array(mx); zo = flat[0][0]
print('max z sur les 9 744 relations : observé %.2f ; nul : médiane %.2f, max %.2f sur 300 ; p = %.4f' % (zo, np.median(mx), mx.max(), (1 + (mx >= zo).sum()) / 301))
# réplication sur deux moitiés pour la meilleure relation et pour l'écho à 5
z, l, a, b, k = flat[0]
for name, mk in (('sections 0-3', sec <= 3), ('sections 4-8', sec >= 4)):
    m = (w[l:] == w[:-l]) & mk[l:]; hit = ((c[l:] - a * c[:-l] - b) % 29 == 0)[m]
    print('  %s : %d / %d (attendu %.1f), z %+.2f' % (name, hit.sum(), m.sum(), m.sum() / 29, (hit.sum() - m.sum() / 29) / np.sqrt(m.sum() / 29 * 28 / 29)))
# même relation hors des mots
m = (w[l:] != w[:-l]) & (sec[l:] == sec[:-l]); hit = ((c[l:] - a * c[:-l] - b) % 29 == 0)[m]
print('  hors mot : %d / %d (attendu %.1f)' % (hit.sum(), m.sum(), m.sum() / 29))
