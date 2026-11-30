import sys, numpy as np
sys.path.insert(0, r'bench')
import spell
T = lambda x: (24 - 2*x) % 29
def lagT(c, w, lag):
    m = w[lag:] == w[:-lag]
    return int((c[lag:][m] == T(c[:-lag][m])).sum()), int(m.sum())
txt = open(spell.TRAIN, encoding='utf-8', errors='ignore').read()
rng = np.random.default_rng(11)
W = [x for x in spell.words(txt, 'R') if x]
for r in (0.0, 0.45):
    res = {k: [] for k in (5, 6, 7, 8)}
    for rep in range(200):
        st = rng.integers(0, len(W) - 4000); cc, ww = [], []; wid = 0; n = 0
        while n < 12956:
            p = W[st + wid]; wid += 1
            A = [rng.permutation(29) for _ in range(6)]
            out = []
            for j, x in enumerate(p):
                y = A[j % 6][x]
                for _ in range(j // 6): y = T(y)
                out.append(int(y))
            if len(p) > 1 and rng.random() < r:
                out.insert(int(rng.integers(1, len(p))), int(rng.integers(29)))
            cc += out; ww += [wid]*len(out); n += len(out)
        cc = np.array(cc); ww = np.array(ww)
        for k in res:
            h, N = lagT(cc, ww, k); res[k].append(h - N/29)
    print('torsion + nul par mot r=%.2f :' % r, ' '.join('lag%d excès %.1f±%.1f' % (k, np.mean(v), np.std(v)) for k, v in res.items()))
print('LP : lag5 excès %.1f lag6 %.1f lag7 %.1f lag8 %.1f' % (59-2105/29, 80-1290/29, 22-731/29, 11-388/29))
