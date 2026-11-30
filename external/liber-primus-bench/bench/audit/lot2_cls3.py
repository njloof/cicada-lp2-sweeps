# Avec seulement les mots de 3 runes (et la bonne clé k1, k2), le recuit retrouve-t-il σ ?  Et avec une mauvaise clé, quel score ?
import sys, time, numpy as np, cupy as cp
sys.path.insert(0, r'bench')
import lot2_anneal as la, spell
rng = np.random.default_rng(31)
with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
    ws = spell.words(f.read(), 'R')
half = len(ws) // 2; train = [w for w in ws[:half] if len(w) >= 3]
class M3(la.Model):
    def __init__(self, cw, T, classes):
        super().__init__(cw, T); self.C = {k: v for k, v in self.C.items() if k in classes}
for rep in range(2):
    o = half + int(rng.integers(0, len(ws) - half - 2900)); plain = ws[o:o + 2900]
    sigma = rng.permutation(29); key = rng.integers(0, 29, 6); inv = np.argsort(sigma); cw = []
    for w in plain:
        a = int(rng.integers(1, 29)); b = int(rng.integers(29))
        cw.append([int(sigma[(a * (x + key[j % 6]) + b) % 29]) for j, x in enumerate(w)])
    for classes in ((3,), (3, 4)):
        for label, kk in (('bonne clé', key), ('mauvaise clé', (key + rng.integers(1, 29, 6)) % 29)):
            t0 = time.time(); model = M3(cw, la.tables(train, kk), classes)
            true = float(model.score(cp.asarray(inv[None]))[0])
            S, sc, allb = la.anneal(model, 2048, 4000, 20.0, 1.0, rng)
            print('essai %d, classes %s, %s : meilleur %.0f | vraie σ %.0f | runes justes %d/29 | chaînes au niveau du vrai : %d / 2048 | médiane des chaînes %.0f | %.0f s'
                  % (rep, classes, label, sc, true, la.affine_match(S, inv), int((allb >= true - 30).sum()), float(np.median(allb)), time.time() - t0), flush=True)
