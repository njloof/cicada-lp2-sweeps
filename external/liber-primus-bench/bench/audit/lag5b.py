import sys, numpy as np
sys.path.insert(0, r'bench')
import layout, randomness, spell
L = layout.layout(); c = L['c']; n = len(c); w = L['word'] * 100 + L['sec']; pw = L['pw']; lw = L['lw']
# anglais : mêmes statistiques dans le mot, 4 orthographes (texte d'entraînement)
def english(model, nw=300000):
    with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
        ws = spell.words(f.read()[:4000000], model)[:nw]
    x = np.array([i for w_ in ws for i in w_]); wid = np.repeat(np.arange(len(ws)), [len(w_) for w_ in ws])
    return x, wid
print('taux d\'égalité dans le mot, par écart (%)')
print('écart      ' + ' '.join('%5d' % l for l in range(1, 11)))
obs = []
for lag in range(1, 11):
    m = w[lag:] == w[:-lag]; obs.append(100 * (c[lag:] == c[:-lag])[m].mean())
print('LP chiffré ' + ' '.join('%5.2f' % v for v in obs))
E = {}
for model in spell.MODELS:
    x, wid = english(model); E[model] = (x, wid)
    r = []
    for lag in range(1, 11):
        m = wid[lag:] == wid[:-lag]; r.append(100 * (x[lag:] == x[:-lag])[m].mean())
    print('anglais %s  ' % model + ' '.join('%5.2f' % v for v in r))
# différence c[i+5]-c[i] dans le mot : uniforme ? ressemble à l'anglais (additif Gematria) ?
for lag in (4, 5, 6):
    m = w[lag:] == w[:-lag]
    d = (c[lag:] - c[:-lag])[m] % 29
    cnt = np.bincount(d, minlength=29); e = len(d) / 29
    chi_all = ((cnt - e) ** 2 / e).sum(); e1 = (len(d) - cnt[0]) / 28; chi_nz = ((cnt[1:] - e1) ** 2 / e1).sum()
    print('écart %d : %d paires ; χ² total %.1f (28 ddl) ; χ² hors zéro %.1f (27 ddl) ; zéro : %d (attendu %.1f)' % (lag, len(d), chi_all, chi_nz, cnt[0], e))
    for model in ('R', 'L'):
        x, wid = E[model]; mm = wid[lag:] == wid[:-lag]
        de = np.bincount((x[lag:] - x[:-lag])[mm] % 29, minlength=29) / mm.sum()
        print('    corrélation avec l\'anglais %s (différences non nulles) : %+.2f' % (model, np.corrcoef(cnt[1:], de[1:])[0, 1]))
# où dans le mot ? selon la position de départ et la longueur du mot
lag = 5; m = w[lag:] == w[:-lag]; eq = (c[lag:] == c[:-lag])
print('écart 5, selon la position de la 1re rune dans le mot :', ' '.join('%d:%d/%d' % (p, eq[m & (pw[:-lag] == p)].sum(), (m & (pw[:-lag] == p)).sum()) for p in range(0, 6)))
print('écart 5, selon la longueur du mot :', ' '.join('%d:%d/%d' % (k, eq[m & (lw[:-lag] == k)].sum(), (m & (lw[:-lag] == k)).sum()) for k in range(6, 13)))
# quelles runes ?
r = c[lag:][m & eq]; print('runes en écho :', ' '.join('%s:%d' % (__import__('gp').LETTERS[i], v) for i, v in enumerate(np.bincount(r, minlength=29)) if v))
