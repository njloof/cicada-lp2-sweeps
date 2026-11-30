import sys, numpy as np
sys.path.insert(0, r'bench')
import layout, randomness, gp
L = layout.layout(); c = L['c']; n = len(c); w = L['word'] * 100 + L['sec']; sec = L['sec']; pw = L['pw']; lw = L['lw']
def zmax(cc, lags=range(1, 9)):
    best = (-9,)
    for lag in lags:
        m = w[lag:] == w[:-lag]; x = cc[:-lag][m]; y = cc[lag:][m]; N = len(x)
        for a in range(1, 29):
            k = np.bincount((y - a * x) % 29, minlength=29)
            z = (k - N / 29) / np.sqrt(N / 29 * 28 / 29); b = int(z.argmax())
            if lag == 1 and a == 1: z[0] = -9; b = int(z.argmax())      # doublons : effet connu
            if z[b] > best[0]: best = (float(z[b]), lag, a, b, int(k[b]))
    return best
print('lags 1..8 (cases bien remplies) : meilleur', zmax(c))
rng = np.random.default_rng(9); secs = randomness.sections(); pd = 86 / (n - 9)
mx = np.array([zmax(np.concatenate(randomness.synth(secs, pd, rng)))[0] for _ in range(400)])
print('nul : médiane %.2f, 99 %% %.2f, max %.2f ; p famille <= %.4f' % (np.median(mx), np.quantile(mx, .99), mx.max(), (1 + (mx >= 5.42).sum()) / 401))
lag = 6; m = w[lag:] == w[:-lag]; hit = ((c[lag:] + 2 * c[:-lag] - 24) % 29 == 0)
for name, mk in (('sections 0-3', sec <= 3), ('sections 4-8', sec >= 4), ('pages paires', L['page'] % 2 == 0), ('pages impaires', L['page'] % 2 == 1)):
    mm = m & mk[lag:]; e = mm.sum() / 29
    print('  %-14s : %d / %d (attendu %.1f), z %+.2f' % (name, hit[mm].sum(), mm.sum(), e, (hit[mm].sum() - e) / np.sqrt(e * 28 / 29)))
print('  selon la position de la 1re rune :', ' '.join('%d:%d/%d' % (p, hit[m & (pw[:-lag] == p)].sum(), (m & (pw[:-lag] == p)).sum()) for p in range(6)))
print('  selon la longueur du mot :', ' '.join('%d:%d/%d' % (k, hit[m & (lw[:-lag] == k)].sum(), (m & (lw[:-lag] == k)).sum()) for k in range(7, 14)))
x = c[:-lag][m & hit]; print('  valeurs de la 1re rune :', ' '.join('%s:%d' % (gp.LETTERS[i], v) for i, v in enumerate(np.bincount(x, minlength=29))))
print('  point fixe de x -> 24-2x : x = 8 (H) ; paires avec x = y = 8 :', int(((c[:-lag] == 8) & (c[lag:] == 8) & m).sum()))
# relation voisine : somme pondérée aux autres écarts ? c_i + 2 c_(i-L) = 24
for l2 in range(1, 11):
    m2 = w[l2:] == w[:-l2]; h2 = ((c[l2:] + 2 * c[:-l2] - 24) % 29 == 0)[m2]
    print('  écart %2d : %d / %d (attendu %.1f)' % (l2, h2.sum(), m2.sum(), m2.sum() / 29), end=' |')
print()
