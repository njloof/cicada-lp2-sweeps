# -*- coding: utf-8 -*-
"""Idée 1 (audit) : autoclé sur le clair, rejouée avec TOUS les modèles d'orthographe (R, L, T, A de spell.py).

Différences avec autokey.py (piste 2b) :
  - le clair peut être écrit lettre par lettre (22 ou 26 symboles) et non en runes ;
  - un doublon n'est plus supposé être « EA » : la lettre d'un doublon est INCONNUE, et la chaîne repart de là
    avec une valeur libre (toutes essayées) ;
  - mêmes familles : z29  c_i = a·p_i + b·p_{i-d} + s (mod 29) ; chaînée  u_i = a·p_i + b·p_{i-d} + s (mod 28) ;
    a, b = ±1, tout s, d = 1 … 100, amorce exhaustive (29 valeurs par chaîne).
Noyau CUDA : un fil par (variante, chaîne, valeur de départ).
Usage : python autokey2.py [--controls]
"""
import os, sys, json, time
import numpy as np
import cupy as cp
import gp, spell
from autokey import increments, gumbel

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'campaign')

_K = cp.RawKernel(r'''
extern "C" __global__
void pak2(const short* c, int form, const float* lu, const int* cs, const int* cd, const int* cn,
          int nch, int nvar, float* out)
{
    long long g = (long long)blockIdx.x * blockDim.x + threadIdx.x;
    long long tot = (long long)nvar * nch * 29;
    if (g >= tot) return;
    int v = (int)(g % 29); long long r = g / 29;
    int ch = (int)(r % nch); int var = (int)(r / nch);
    int M = form ? 28 : 29;
    int s = var % M, ab = var / M;
    int a = (ab >> 1) ? -1 : 1, b = (ab & 1) ? -1 : 1;
    int i = cs[ch], d = cd[ch], n = cn[ch];
    int p = v;
    float sc = lu[p];
    for (int t = 1; t < n; t++) {
        i += d;
        int x = (int)c[i] - b * (form ? (p % 28) : p) - s;
        x %= M; if (x < 0) x += M;
        int q = (a == 1) ? x : (M - x) % M;
        sc += lu[q];
        p = q;
    }
    out[g] = sc;
}
''', 'pak2')


def chains(st, form, dlist):
    """Chaînes (départ, pas, longueur). Forme chaînée : toute position sans incrément connu (doublon, début)
    commence une nouvelle chaîne (sa lettre est libre). Renvoie cs, cd, cn, et l'indice de d de chaque chaîne."""
    n = len(st); cs, cd, cn, cdi = [], [], [], []
    bad = np.asarray(st) < 0 if form else np.zeros(n, bool)
    for di, d in enumerate(dlist):
        for r in range(min(d, n)):
            pos = np.arange(r, n, d)
            cut = [0] + [j for j in range(1, len(pos)) if bad[pos[j]]] + [len(pos)]
            for a, b in zip(cut, cut[1:]):
                cs.append(int(pos[a])); cd.append(d); cn.append(b - a); cdi.append(di)
    return (np.array(cs, np.int32), np.array(cd, np.int32), np.array(cn, np.int32), np.array(cdi, np.int32))


def scores(st, form, dlist, lu, ch=None):
    """best[var, di] = Σ_chaînes max_v score / n ; argv[var, chaîne]."""
    M = 28 if form else 29; nvar = 4 * M
    cs, cd, cn, cdi = ch if ch is not None else chains(st, form, dlist)
    nch = len(cs)
    stc = np.asarray(st, np.int16).copy(); stc[stc < 0] = 0
    out = cp.empty(nvar * nch * 29, cp.float32)
    tot = nvar * nch * 29
    _K(((tot + 255) // 256,), (256,), (cp.asarray(stc), np.int32(form), cp.asarray(lu), cp.asarray(cs), cp.asarray(cd),
                                       cp.asarray(cn), np.int32(nch), np.int32(nvar), out))
    out = out.reshape(nvar, nch, 29)
    mx = out.max(axis=2)
    oh = cp.zeros((nch, len(dlist)), cp.float32); oh[cp.arange(nch), cp.asarray(cdi)] = 1
    best = (mx @ oh) / len(st)
    return cp.asnumpy(best), out.argmax(axis=2)


def decrypt(st, form, var, cs, cd, cn, vals):
    """Clair complet pour une variante et un d (cs, cd, cn, vals restreints à ce d)."""
    M = 28 if form else 29
    s = var % M; ab = var // M; a = -1 if ab >> 1 else 1; b = -1 if ab & 1 else 1
    p = np.zeros(len(st), np.int64)
    for i0, d, n, v in zip(cs, cd, cn, vals):
        q = int(v); p[i0] = q; i = i0
        for _ in range(1, n):
            i += d
            x = (int(st[i]) - b * (q % 28 if form else q) - s) % M
            q = x if a == 1 else (M - x) % M
            p[i] = q
    return p


def climb(st, form, var, cs, cd, cn, vals, model, passes=2):
    """Ascension en quadrigrammes : on change la valeur de départ d'une chaîne si le texte entier y gagne."""
    M = 28 if form else 29
    s = var % M; ab = var // M; a = -1 if ab >> 1 else 1; b = -1 if ab & 1 else 1
    # table[chaîne] = (positions, lettres pour chacune des 29 valeurs de départ)
    tab = []
    for i0, d, n in zip(cs, cd, cn):
        pos = i0 + d * np.arange(n)
        L = np.zeros((29, n), np.int64); q = np.arange(29); L[:, 0] = q
        for t in range(1, n):
            x = (int(st[pos[t]]) - b * (q % 28 if form else q) - s) % M
            q = x if a == 1 else (M - x) % M
            L[:, t] = q
        tab.append((pos, L))
    vals = [int(v) for v in vals]
    P = np.zeros(len(st), np.int64)
    for (pos, L), v in zip(tab, vals):
        P[pos] = L[v]
    best = spell.quad(P, model)
    for _ in range(passes):
        imp = False
        for k, (pos, L) in enumerate(tab):
            if len(pos) < 2:
                continue
            cand = np.repeat(P[None, :], 29, axis=0); cand[:, pos] = L
            q = spell.quad(cand, model); j = int(q.argmax())
            if q[j] > best + 1e-9:
                best = float(q[j]); vals[k] = j; P[pos] = L[j]; imp = True
        if not imp:
            break
    return best, P


def stream(c, form):
    return np.asarray(increments(c) if form else c, np.int16)


def run(units, models=spell.MODELS, nnull=20, seed=9, topk=4, verbose=True):
    rng = np.random.default_rng(seed)
    res = {}
    for unit, c in units.items():
        for form in (0, 1):
            st = stream(c, form); n = len(st)
            dlist = list(range(1, max(2, min(100, n // 15)) + 1))
            ch = chains(st, form, dlist)
            for model in models:
                lu = spell.tables(model)[1]
                best, argv = scores(st, form, dlist, lu, ch)
                nb = []
                for _ in range(nnull):
                    sp = st.copy(); rng.shuffle(sp)
                    nb.append(scores(sp, form, dlist, lu, chains(sp, form, dlist) if form else ch)[0])
                nb = np.array(nb)
                mu = nb.mean(axis=(0, 1)); sd = nb.std(axis=(0, 1)) + 1e-9
                z = (best - mu[None]) / sd[None]
                zn = ((nb - mu[None, None]) / sd[None, None]).max(axis=(1, 2))
                cands = []
                for f in np.argsort(-z.ravel())[:topk]:
                    var, di = divmod(int(f), len(dlist))
                    m = ch[3] == di
                    q, P = climb(st, form, var, ch[0][m], ch[1][m], ch[2][m], cp.asnumpy(argv[var])[m], model)
                    cands.append(dict(var=var, d=dlist[di], z=round(float(z[var, di]), 2), quad=round(q, 3),
                                      debut=spell.letters(P[:60], model)))
                key = '%s|%s|%s' % (unit, 'chain' if form else 'z29', model)
                res[key] = dict(n=n, z_max=round(float(z.max()), 2), z_null_max=round(float(zn.max()), 2),
                                p=gumbel(float(z.max()), zn), quad_max=max(x['quad'] for x in cands), candidats=cands)
                if verbose:
                    print(key, 'z', res[key]['z_max'], 'nul', res[key]['z_null_max'], 'quad', res[key]['quad_max'], flush=True)
    return res


def encrypt(p, d, form, var, primer, rng, pdbl=0.0066):
    """Autoclé sur le clair. Forme chaînée : un doublon tombe au hasard (0,66 %), sans lien avec la lettre."""
    M = 28 if form else 29
    s = var % M; ab = var // M; a = -1 if ab >> 1 else 1; b = -1 if ab & 1 else 1
    if not form:
        return [int((a * x + b * (p[i - d] if i >= d else primer[i]) + s) % 29) for i, x in enumerate(p)]
    c = [int(rng.integers(29))]
    for i, x in enumerate(p[1:], 1):
        if rng.random() < pdbl:
            c.append(c[-1]); continue
        k = p[i - d] if i >= d else primer[i]
        c.append((c[-1] + 1 + (a * x + b * (k % 28) + s) % 28) % 29)
    return c


def controls():
    rng = np.random.default_rng(77)
    rows = []
    for model in spell.MODELS:
        X = spell.tables(model)[0]
        for L in (308, 1145):
            for form in (0, 1):
                d = int(rng.integers(1, min(100, L // 15))); M = 28 if form else 29
                var = int(rng.integers(0, 4 * M))
                p = X[rng.integers(0, len(X) - L):][:L].tolist()
                c = encrypt(p, d, form, var, list(rng.integers(0, 22, d)), rng)
                r = run({'ctl': c}, models=(model,), nnull=8, topk=2, verbose=False)['ctl|%s|%s' % ('chain' if form else 'z29', model)]
                t = r['candidats'][0]
                rows.append(dict(modele=model, L=L, form=form, d=d, var=var, trouve=(t['d'] == d and t['var'] == var),
                                 z=r['z_max'], z_nul=r['z_null_max'], quad=t['quad'], debut=t['debut'][:36],
                                 vrai=spell.letters(p[:36], model)))
                print(rows[-1], flush=True)
    c = list(rng.integers(0, 29, 1145))
    r = run({'nul': c}, nnull=8, topk=2, verbose=False)
    rows.append(dict(test='nul', quad_max=max(v['quad_max'] for v in r.values()), z_max=max(v['z_max'] for v in r.values())))
    print(rows[-1], flush=True)
    json.dump(rows, open(os.path.join(OUT, 'autokey2_controls.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)


def main():
    if '--controls' in sys.argv:
        return controls()
    corp = gp.unsolved_corpus()
    t0 = time.time()
    res = run({s: corp[s][1] for s in gp.UNSOLVED})
    json.dump(res, open(os.path.join(OUT, 'autokey2_results.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)
    print('fini', round(time.time() - t0), 's | meilleur quad', max(v['quad_max'] for v in res.values()),
          '| p min', min(v['p'] for v in res.values()))


if __name__ == '__main__':
    main()
