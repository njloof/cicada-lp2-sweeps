import sys, numpy as np, cupy as cp
sys.path.insert(0, r'bench')
import lot2_stage as st, lot2_anneal as la, spell
model = 'L'
ws = st.dict3(model); half = len(ws) // 2; train = [w for w in ws[:half] if len(w) >= 3]
T = st.tables3(train); rng = np.random.default_rng(404)
for r in range(2):
    o = half + int(rng.integers(0, len(ws) - half - 2900)); plain = ws[o:o + 2900]
    sigma = rng.permutation(29); key = rng.integers(0, 29, 6); cw = []
    for w in plain:
        a = int(rng.integers(1, 29)); b = int(rng.integers(29))
        cw.append([int(sigma[(a * (x + key[j % 6]) + b) % 29]) for j, x in enumerate(w)])
inv = np.argsort(sigma); kt = int((key[1] - key[0]) % 29 * 29 + (key[2] - key[0]) % 29)
W3 = np.array([w for w in cw if len(w) == 3], np.int64)
def score(h, k): return float(T[k][la.canon_np(h[W3])].sum())
print('mots de 3 runes :', len(W3), '| score de la vraie solution :', round(score(inv, kt)), '(clé', kt // 29, kt % 29, ')')
from collections import Counter
print('mots de 3 lettres les plus fréquents du clair :', [(spell.letters(np.array(w), model), c) for w, c in Counter(tuple(w) for w in plain if len(w) == 3).most_common(6)])
st.THR = 1e9
best, state, nw = st.stage_a(cw, T, 1024, lambda m: None, seed=11)
o = np.argsort(-best)[:4]
for k in o:
    h = state[k].astype(np.int64)
    print('clé %2d %2d : score %.0f ; runes justes à une affine près %d/29 ; score de la vraie σ avec cette clé %.0f' % (k // 29, k % 29, best[k], la.affine_match(h, inv), score(inv, k)))
# la fausse solution est-elle la vraie à une symétrie près ?  relation entre h trouvé et vraie σ⁻¹
h = state[o[0]].astype(np.int64); g = np.zeros(29, int); g[inv] = h          # g = h ∘ σ : domaine caché vrai -> trouvé
print('h∘σ :', g.tolist())
