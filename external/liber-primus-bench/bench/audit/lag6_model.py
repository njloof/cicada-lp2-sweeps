# Quel clair donne 6,2 % ?  Taux « même lettre à 6 d'écart » pour : (a) vrais mots anglais aux longueurs du LP,
# (b) texte anglais courant découpé aux longueurs de mots du LP (espaces factices), (c) lettres anglaises mélangées.
# Puis simulation complète du mécanisme « 6 alphabets par mot + torsion T à chaque tour ».
import sys, numpy as np
sys.path.insert(0, r'bench')
import layout, spell, gp
L = layout.layout(); c = L['c']; w = L['word'] * 100 + L['sec']; n = len(c)
T = lambda x: (24 - 2 * x) % 29
lag = 6; m = w[lag:] == w[:-lag]; idx = np.nonzero(m)[0]; N = len(idx)
obs = int((c[idx + lag] == T(c[idx])).sum())
rng = np.random.default_rng(12)
print('observé : %d / %d = %.2f %%' % (obs, N, 100 * obs / N))
for model in spell.MODELS:
    with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
        ws = spell.words(f.read()[:6000000], model)
    stream = np.array([x for wd in ws for x in wd])
    rb = []
    for _ in range(200):                                   # (b) texte courant découpé comme le LP
        o = rng.integers(0, len(stream) - n); p = stream[o:o + n]
        rb.append((p[idx + lag] == p[idx]).mean())
    rb = np.array(rb)
    f = np.bincount(stream, minlength=29) / len(stream); kappa = float((f ** 2).sum())
    with_chance = lambda r: r
    print('%s : (b) texte courant %.2f %% ± %.2f -> %.1f vraies attendues (± %.1f) | (c) lettres mélangées %.2f %% -> %.1f attendues'
          % (model, 100 * rb.mean(), 100 * rb.std(), N * with_chance(rb.mean()), N * rb.std(), 100 * kappa, N * with_chance(kappa)))
# simulation complète : clair = texte courant, découpé aux mots du LP ; par mot : 6 alphabets au hasard ; position j : T^(j // 6) o A_(j mod 6)
with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
    stream = np.array([x for wd in spell.words(f.read()[:6000000], 'R') for x in wd])
pw = L['pw']; wid = np.cumsum(np.r_[0, w[1:] != w[:-1]]); nw = wid[-1] + 1
hits, dbl, ioc, lag5 = [], [], [], []
for _ in range(200):
    o = rng.integers(0, len(stream) - n); p = stream[o:o + n]
    A = np.argsort(rng.random((nw, 6, 29)), axis=2)        # 6 alphabets au hasard par mot
    x = A[wid, pw % 6, p]
    for t in range(1, 3):
        mk = (pw // 6) >= t; x[mk] = T(x[mk])
    hits.append(int((x[idx + lag] == T(x[idx])).sum())); dbl.append(int((x[1:] == x[:-1]).sum()))
    k = np.bincount(x, minlength=29); ioc.append(29 * (k * (k - 1)).sum() / (n * (n - 1)))
    m5 = w[5:] == w[:-5]; lag5.append(int((x[5:][m5] == x[:-5][m5]).sum()))
print('simulation « 6 alphabets par mot + torsion T » : vraies %.1f ± %.1f (observé %d) | doublons %.0f ± %.0f (observé 86) | IoC %.4f | égalités à 5 : %.1f ± %.1f (observé 104)'
      % (np.mean(hits), np.std(hits), obs, np.mean(dbl), np.std(dbl), np.mean(ioc), np.mean(lag5), np.std(lag5)))
