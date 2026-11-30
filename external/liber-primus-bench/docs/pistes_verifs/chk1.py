# Vérifs rapides CPU : (1) fuite de la relation T de l'écart 6 vers 5/7/8 sous bourrage ; (2) doublons vs longueur des mots par page
import sys, numpy as np
sys.path.insert(0, r'bench')
import layout, gp, spell
L = layout.layout(); c = L['c']; w = L['word']*100 + L['sec']
T = lambda x: (24 - 2*x) % 29
def lagT(c, w, lag):
    m = w[lag:] == w[:-lag]
    return int((c[lag:][m] == T(c[:-lag][m])).sum()), int(m.sum())
print('LP :', {k: lagT(c, w, k) for k in range(4, 10)})
# simulation
txt = open(spell.TRAIN, encoding='utf-8', errors='ignore').read()
rng = np.random.default_rng(7)
for model in ('R', 'L'):
    W = [x for x in spell.words(txt, model) if x]
    for q in (0.0, 0.106):
        res = {k: [] for k in range(4, 10)}
        for rep in range(20):
            st = rng.integers(0, len(W) - 4000)
            cc, ww = [], []
            wid = 0; n = 0
            while n < 12956:
                p = W[st + wid]; wid += 1
                A = [rng.permutation(29) for _ in range(6)]
                out = []
                for j, x in enumerate(p):
                    y = A[j % 6][x]
                    for _ in range(j // 6): y = T(y)
                    out.append(y)
                    if rng.random() < q and j < len(p) - 1: out.append(rng.integers(29))
                cc += out; ww += [wid]*len(out); n += len(out)
            cc = np.array(cc); ww = np.array(ww)
            for k in res: res[k].append(lagT(cc, ww, k)[0] - lagT(cc, ww, k)[1]/29)
        print(model, 'q=%.3f' % q, ' '.join('lag%d excès %.1f±%.1f' % (k, np.mean(v), np.std(v)) for k, v in res.items()))
