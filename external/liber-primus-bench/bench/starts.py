# -*- coding: utf-8 -*-
"""Pistes 2 et 3 : une suite de nombres connue (OEIS, ~400 000 suites) comme clé, qui COMMENCE au début d'une page
ou d'une section, comme la clé « totient des premiers » d'une page résolue.

Clé k_j = terme t0 + j de la suite (t0 = 0, 1, 2), réduit mod 29 ou mod 28. Alphabet Gematria fixe.
Variantes (684) :
  z29, sur les runes c (lettre F du chiffré : normale, ou F laissé en clair sans avancer la clé) :
     additive        c = a·p + b·k + s  (mod 29)          a, b = ±1, s = 0..28
     multiplicative  c = (p + 1 + s) · k^(±1)  (mod 29)   (piste 2 : le produit au lieu de la somme)
  chaînée, sur les incréments Δ = c_i - c_(i-1) (doublon : clé sautée ou consommée) :
     additive        Δ - 1 = a·p + b·k + s  (mod 28)
     multiplicative  Δ = ((p + s) mod 28 + 1) · k^(±1)  (mod 29)
Note : avec un alphabet QUELCONQUE, produit et somme sont déjà couverts par l'IoC conditionnel (campagnes 3 et 7) ;
seul le cas « alphabet Gematria fixe + début de page » est neuf, et c'est lui qu'on teste ici.
Score : quadrigrammes, 4 orthographes (R, L, T, A), en z (écarts-types au-dessus d'un texte au hasard).
Nul : la même recherche sur le chiffré mélangé (mêmes suites, mêmes débuts). Contrôle : un faux début de page chiffré.
Usage : python starts.py [--controls] [--max N]
"""
import os, sys, gzip, json, time
import numpy as np
import cupy as cp
import gp, spell

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'campaign')
OEIS = os.path.join(ROOT, 'corpora', 'oeis', 'stripped.gz')
CACHE = os.path.join(HERE, 'cache', 'oeis_812.npz')
NT = 128                       # termes gardés au plus
NMAX = 120                     # symboles déchiffrés au plus après un début
T0 = 3
NVAR = 684


def load_oeis():
    if os.path.exists(CACHE):
        z = np.load(CACHE)
        return z['K'], z['n'], z['ids']
    K, n, ids = [], [], []
    with gzip.open(OEIS, 'rt', encoding='ascii', errors='ignore') as f:
        for line in f:
            if not line.startswith('A'):
                continue
            a, _, rest = line.partition(' ')
            terms = [t for t in rest.strip().strip(',').split(',') if t]
            if len(terms) < 24:
                continue
            v = np.zeros(NT, np.uint16)
            m = min(NT, len(terms))
            v[:m] = [int(t) % 812 for t in terms[:m]]
            K.append(v); n.append(m); ids.append(int(a[1:]))
    K = np.array(K); n = np.array(n, np.int16); ids = np.array(ids, np.int32)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    np.savez_compressed(CACHE, K=K, n=n, ids=ids)
    return K, n, ids


def dedupe(K, n):
    """Suites identiques sur les termes gardés : un seul calcul (les termes sont réduits mod 812 = 28 × 29)."""
    seen, first, inv = {}, [], np.empty(len(K), np.int64)
    for i in range(len(K)):
        h = K[i, :n[i]].tobytes()
        j = seen.get(h)
        if j is None:
            j = seen[h] = len(first); first.append(i)
        inv[i] = j
    return np.array(first), inv


_SRC = r'''
// Une variante = (forme, mode, type, A, B, S, dir) précalculée sur l'hôte (tableau VP, 7 entiers par variante).
// forme 0 : z29 sur c ; forme 1 : chaînée sur d. type 0 : additif x = A*c + B*k + S ; type 1 : x = c*K^dir - 1 - S.
extern "C" __global__
void starts(const unsigned char* K29, const unsigned char* K28, const short* NK, int nseq,
            const unsigned char* C, const unsigned char* D, const short* UL, int nst,
            const float* Q, const float* MU, const float* SD, const int* VP, int nvar, const unsigned char* POW,
            float* best, int* arg)
{
    int tid = blockIdx.x * blockDim.x + threadIdx.x;
    int total = nseq * nst * 3;
    if (tid >= total) return;
    int t0 = tid % 3; int st = (tid / 3) % nst; int q = tid / (3 * nst);
    int nk = NK[q] - t0;
    int L = UL[st]; if (L > 120) L = 120; if (nk < L) L = nk;
    float b0 = -1e9f, b1 = -1e9f, b2 = -1e9f, b3 = -1e9f; int a0 = 0, a1 = 0, a2 = 0, a3 = 0;
    if (L >= 20) {
        const unsigned char* c = C + st * 128; const unsigned char* d = D + st * 128;
        const unsigned char* k29 = K29 + q * 128 + t0; const unsigned char* k28 = K28 + q * 128 + t0;
        const float* Q1 = Q + 707281; const float* Q2 = Q + 2 * 707281; const float* Q3 = Q + 3 * 707281;
        #pragma unroll 1
        for (int v = 0; v < nvar; v++) {
            int form = VP[v * 7], mode = VP[v * 7 + 1], typ = VP[v * 7 + 2], A = VP[v * 7 + 3], B = VP[v * 7 + 4],
                S = VP[v * 7 + 5], dir = VP[v * 7 + 6];
            int M = (form == 1 && typ == 0) ? 28 : 29;
            int j = 0, code = 0; float s0 = 0.f, s1 = 0.f, s2 = 0.f, s3 = 0.f;
            #pragma unroll 1
            for (int i = 0; i < L; i++) {
                int x;
                if (form == 0) {
                    int ci = c[i];
                    if (mode && ci == 0) x = 0;
                    else {
                        int k = k29[j]; j++;
                        if (typ == 0) x = (A * ci + B * k + S + 29 * 64) % 29;
                        else { x = (ci * POW[dir * 29 + k] + 29 * 64 - 1 - S) % 29; }
                    }
                } else {
                    int di = d[i];
                    if (di == 255) x = 28;
                    else if (di == 0) { x = 28; j += mode; }
                    else if (typ == 0) { int k = k28[j]; j++; x = (A * (di - 1) + B * k + S + 28 * 64) % 28; }
                    else { int k = k29[j]; j++; x = ((di * POW[dir * 29 + k]) % 29 + 28 * 64 - 1 - S) % 28; }
                }
                code = (code % 24389) * 29 + x;
                if (i >= 3) { s0 += Q[code]; s1 += Q1[code]; s2 += Q2[code]; s3 += Q3[code]; }
            }
            float r = rsqrtf((float)(L - 3)); float nq = (float)(L - 3);
            float z0 = (s0 - nq * MU[0]) * r / SD[0], z1 = (s1 - nq * MU[1]) * r / SD[1];
            float z2 = (s2 - nq * MU[2]) * r / SD[2], z3 = (s3 - nq * MU[3]) * r / SD[3];
            if (z0 > b0) { b0 = z0; a0 = v; } if (z1 > b1) { b1 = z1; a1 = v; }
            if (z2 > b2) { b2 = z2; a2 = v; } if (z3 > b3) { b3 = z3; a3 = v; }
        }
    }
    best[tid * 4] = b0; best[tid * 4 + 1] = b1; best[tid * 4 + 2] = b2; best[tid * 4 + 3] = b3;
    arg[tid * 4] = a0; arg[tid * 4 + 1] = a1; arg[tid * 4 + 2] = a2; arg[tid * 4 + 3] = a3;
}
'''


def variant_table():
    """684 lignes (forme, mode, type, A, B, S, dir), dans l'ordre de decrypt_one / describe."""
    rows = []
    for v in range(NVAR):
        if v < 348:
            mode = v & 1; w = v >> 1
            if w < 116:
                a = -1 if w & 1 else 1; b = -1 if w & 2 else 1; s = w >> 2
                rows.append((0, mode, 0, a, -a * b, -a * s, 0))          # p = a(c - b k - s)
            else:
                w -= 116; rows.append((0, mode, 1, 0, 0, w >> 1, w & 1))
        else:
            w = v - 348; mode = w & 1; w >>= 1
            if w < 112:
                a = -1 if w & 1 else 1; b = -1 if w & 2 else 1; s = w >> 2
                rows.append((1, mode, 0, a, -a * b, -a * s, 0))          # p = a(Δ-1 - b k - s)
            else:
                w -= 112; rows.append((1, mode, 1, 0, 0, w >> 1, w & 1))
    return np.array(rows, np.int32)


def pow_table():
    """POW[dir][k] : k^-1 (dir 0) ou k (dir 1) mod 29 ; k = 0 -> 1 (clé neutre)."""
    P = np.ones((2, 29), np.uint8)
    for k in range(1, 29):
        P[0, k] = pow(k, -1, 29); P[1, k] = k
    return P
_K = None


def kernel():
    global _K
    if _K is None:
        _K = cp.RawKernel(_SRC, 'starts')
    return _K


def units():
    """Débuts de page et de section dans le flux complet ; pour chacun : runes c et incréments Δ (128 au plus)."""
    import depth
    corp = gp.unsolved_corpus()
    full = np.concatenate([corp[s][1] for s in gp.UNSOLVED]).astype(int)
    secst = depth.section_starts(); pst = depth.page_starts()
    starts = sorted(set(secst) | set(pst))
    ends = starts[1:] + [len(full)]
    return full, starts, ends, set(secst)


def unit_arrays(full, starts, ends, secst):
    C = np.zeros((len(starts), 128), np.uint8); D = np.full((len(starts), 128), 255, np.uint8); UL = []
    for i, (a, b) in enumerate(zip(starts, ends)):
        m = min(128, b - a); UL.append(m)
        C[i, :m] = full[a:a + m]
        for j in range(m):
            g = a + j
            if g == 0 or g in secst:
                continue
            D[i, j] = (full[g] - full[g - 1]) % 29
    return C, D, np.array(UL, np.int16)


def lm_tables():
    Q = np.stack([spell.tables(m)[2] for m in spell.MODELS]).astype(np.float32)
    rng = np.random.default_rng(0)
    mu, sd = [], []
    for m in range(4):
        x = rng.integers(0, 29, 2_000_000)
        code = ((x[:-3] * 29 + x[1:-2]) * 29 + x[2:-1]) * 29 + x[3:]
        v = Q[m][code]; mu.append(v.mean()); sd.append(v.std())
    return Q, np.array(mu, np.float32), np.array(sd, np.float32)


def run(K812, NK, C, D, UL, chunk=8192, log=print):
    Q, MU, SD = lm_tables()
    gQ, gMU, gSD = cp.asarray(Q.ravel()), cp.asarray(MU), cp.asarray(SD)
    gVP = cp.asarray(variant_table().ravel()); gPOW = cp.asarray(pow_table().ravel())
    gC, gD, gUL = cp.asarray(C), cp.asarray(D), cp.asarray(UL)
    nst = len(UL); ns = len(K812)
    best = np.full((ns, 4), -1e9, np.float32); where = np.zeros((ns, 4, 3), np.int32)    # (début, t0, variante)
    t0 = time.time()
    for a in range(0, ns, chunk):
        b = min(ns, a + chunk); q = b - a
        k29 = cp.asarray((K812[a:b] % 29).astype(np.uint8)); k28 = cp.asarray((K812[a:b] % 28).astype(np.uint8))
        nk = cp.asarray(NK[a:b].astype(np.int16))
        tot = q * nst * 3
        bz = cp.empty(tot * 4, cp.float32); ba = cp.empty(tot * 4, cp.int32)
        kernel()(((tot + 127) // 128,), (128,), (k29, k28, nk, np.int32(q), gC, gD, gUL, np.int32(nst),
                                                 gQ, gMU, gSD, gVP, np.int32(NVAR), gPOW, bz, ba))
        bz = bz.reshape(q, nst * 3, 4); ba = ba.reshape(q, nst * 3, 4)
        i = cp.argmax(bz, axis=1)                                                   # (q, 4)
        best[a:b] = cp.asnumpy(cp.take_along_axis(bz, i[:, None, :], 1)[:, 0, :])
        av = cp.asnumpy(cp.take_along_axis(ba, i[:, None, :], 1)[:, 0, :]); ii = cp.asnumpy(i)
        where[a:b, :, 0] = ii // 3; where[a:b, :, 1] = ii % 3; where[a:b, :, 2] = av
        if (a // chunk) % 10 == 0:
            log('  %d / %d suites | %.0f s' % (b, ns, time.time() - t0))
    return best, where


def decrypt_one(k812, t0, unit_c, unit_d, v, L):
    """Même déchiffrement que le noyau (CPU), pour relire un candidat."""
    k29 = [x % 29 for x in k812[t0:]]; k28 = [x % 28 for x in k812[t0:]]
    form = 0 if v < 348 else 1; w = v if form == 0 else v - 348; mode = w & 1; w >>= 1
    p, j = [], 0
    for i in range(L):
        if form == 0:
            ci = int(unit_c[i])
            if mode and ci == 0:
                p.append(0); continue
            k = k29[j]; j += 1
            if w < 116:
                a = -1 if w & 1 else 1; b = -1 if w & 2 else 1; s = w >> 2; x = (a * (ci - b * k - s)) % 29
            else:
                ww = w - 116; dr = ww & 1; s = ww >> 1; kk = 1 if k == 0 else (k if dr else pow(k, -1, 29)); x = ((ci * kk) % 29 - 1 - s) % 29
        else:
            di = int(unit_d[i])
            if di == 255 or di == 0:
                p.append(28); j += (di == 0 and mode); continue
            if w < 112:
                k = k28[j]; j += 1; a = -1 if w & 1 else 1; b = -1 if w & 2 else 1; s = w >> 2; x = (a * (di - 1 - b * k - s)) % 28
            else:
                k = k29[j]; j += 1; ww = w - 112; dr = ww & 1; s = ww >> 1; kk = 1 if k == 0 else (k if dr else pow(k, -1, 29)); x = ((di * kk) % 29 - 1 - s) % 28
        p.append(x)
    return p


def describe(v):
    if v < 348:
        w = v >> 1; f = 'z29' + (' F-en-clair' if v & 1 else '')
        if w < 116:
            return '%s add a=%d b=%d s=%d' % (f, -1 if w & 1 else 1, -1 if w & 2 else 1, w >> 2)
        w -= 116; return '%s mult k^%s s=%d' % (f, '+1' if w & 1 else '-1', w >> 1)
    w = v - 348; f = 'chaînée doublon-%s' % ('consommé' if w & 1 else 'sauté'); w >>= 1
    if w < 112:
        return '%s add a=%d b=%d s=%d' % (f, -1 if w & 1 else 1, -1 if w & 2 else 1, w >> 2)
    w -= 112; return '%s mult k^%s s=%d' % (f, '+1' if w & 1 else '-1', w >> 1)


def main():
    t0 = time.time()
    logf = open(os.path.join(OUT, 'starts.log'), 'a', encoding='utf-8')
    def log(msg):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
        print(line, flush=True); logf.write(line + '\n'); logf.flush()
    K, NK, ids = load_oeis()
    import seqlib
    S = seqlib.sequences()
    extra = np.array([np.asarray(v[:NT], np.int64) % 812 for v in S.values()], np.uint16)
    K = np.concatenate([K, extra]); NK = np.concatenate([NK, np.full(len(extra), NT, np.int16)])
    names = ['A%06d' % i for i in ids] + ['seqlib:' + s for s in S]
    if '--max' in sys.argv:
        m = int(sys.argv[sys.argv.index('--max') + 1]); K, NK, names = K[:m], NK[:m], names[:m]
    first, inv = dedupe(K, NK)
    Ku, NKu = K[first], NK[first]
    full, starts, ends, secst = units()
    C, D, UL = unit_arrays(full, starts, ends, secst)
    log('départ : %d suites (%d distinctes), %d débuts, %d variantes, t0 = 0..2' % (len(K), len(Ku), len(starts), NVAR))
    best, where = run(Ku, NKu, C, D, UL, log=log)
    # nul : chiffré mélangé dans chaque section, mêmes débuts
    rng = np.random.default_rng(11)
    fs = full.copy(); b0 = 0
    for s in gp.UNSOLVED:
        n = len(gp.unsolved_corpus()[s][1]); x = fs[b0:b0 + n]; rng.shuffle(x); fs[b0:b0 + n] = x; b0 += n
    C0, D0, _ = unit_arrays(fs, starts, ends, secst)
    log('nul (chiffré mélangé)')
    best0, _ = run(Ku, NKu, C0, D0, UL, log=log)
    res = dict(n_suites=len(K), n_distinctes=len(Ku), debuts=len(starts), modeles=list(spell.MODELS), top={}, nul={})
    for m, model in enumerate(spell.MODELS):
        o = np.argsort(-best[:, m])[:25]
        nul = np.sort(best0[:, m])[::-1]
        res['nul'][model] = dict(max=float(nul[0]), q999=float(nul[len(nul) // 1000]), moyenne=float(nul.mean()))
        res['top'][model] = []
        for r in o:
            st, tt, v = where[r, m]
            L = int(min(UL[st], NKu[r] - tt, NMAX))
            p = decrypt_one([int(x) for x in Ku[r]], int(tt), C[st], D[st], int(v), L)
            same = [names[i] for i in np.nonzero(inv == r)[0][:3]]
            res['top'][model].append(dict(z=float(best[r, m]), suites=same, debut=int(starts[st]), t0=int(tt), variante=describe(int(v)),
                                          quad=float(spell.quad(p, model)), clair=spell.letters(np.array(p), model)[:80],
                                          rang_dans_nul=int((nul >= best[r, m]).sum())))
        log('%s : meilleur z %.2f (nul : max %.2f) %s' % (model, res['top'][model][0]['z'], nul[0], res['top'][model][0]))
    res['duree_s'] = round(time.time() - t0, 1)
    json.dump(res, open(os.path.join(OUT, 'starts_results.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)
    log('fini en %.0f s' % (time.time() - t0))


def controls(nrep=8):
    """On remplace le début d'une page par un texte anglais chiffré avec une suite OEIS au hasard (variante au hasard),
    puis on cherche parmi 20 000 suites : la bonne doit sortir en tête, bien au-dessus du nul."""
    rng = np.random.default_rng(5)
    K, NK, ids = load_oeis()
    full, starts, ends, secst = units()
    rows = []
    for r in range(nrep):
        model = spell.MODELS[r % 4]
        X = spell.tables(model)[0]
        st = int(rng.integers(1, len(starts)))
        while ends[st] - starts[st] < 80:
            st = int(rng.integers(1, len(starts)))
        pool = np.nonzero(NK >= 100)[0]; q = int(rng.choice(pool)); t0 = int(rng.integers(0, 3))
        v = int(rng.integers(0, NVAR)); L = 60
        p = X[rng.integers(0, len(X) - L):][:L].astype(int)
        ff = full.copy(); a = starts[st]
        # chiffrement de p (inverse exact de decrypt_one) par recherche : on choisit c symbole par symbole
        k812 = [int(x) for x in K[q]]
        for i in range(L):
            for cand in range(29):
                ff[a + i] = cand
                Cu, Du, _ = unit_arrays(ff, [a], [a + L], secst)
                if decrypt_one(k812, t0, Cu[0], Du[0], v, i + 1)[i] == p[i]:
                    break
        sub = np.unique(np.r_[q, rng.choice(len(K), 20000, replace=False)])
        C, D, UL = unit_arrays(ff, starts, ends, secst)
        best, where = run(K[sub], NK[sub], C, D, UL, chunk=8192, log=lambda *_: None)
        m = r % 4; iq = int(np.nonzero(sub == q)[0][0])
        rank = int((best[:, m] > best[iq, m]).sum())
        rows.append(dict(modele=model, variante=describe(v), z_vraie=float(best[iq, m]), rang=rank,
                         z_max_autres=float(np.max(np.delete(best[:, m], iq))), debut_ok=bool(where[iq, m, 0] == st),
                         variante_ok=bool(where[iq, m, 2] == v)))
        print(rows[-1], flush=True)
    json.dump(rows, open(os.path.join(OUT, 'starts_controls.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)



def nulls(nrep=4):
    """Nuls supplémentaires : n chiffrés mélangés de plus ; on compare le meilleur z réel au maximum de chaque nul."""
    K, NK, ids = load_oeis()
    import seqlib
    S = seqlib.sequences()
    extra = np.array([np.asarray(v[:NT], np.int64) % 812 for v in S.values()], np.uint16)
    K = np.concatenate([K, extra]); NK = np.concatenate([NK, np.full(len(extra), NT, np.int16)])
    first, inv = dedupe(K, NK); Ku, NKu = K[first], NK[first]
    full, starts, ends, secst = units()
    out = []
    for r in range(nrep):
        rng = np.random.default_rng(100 + r)
        fs = full.copy(); b0 = 0
        for s in gp.UNSOLVED:
            n = len(gp.unsolved_corpus()[s][1]); x = fs[b0:b0 + n]; rng.shuffle(x); fs[b0:b0 + n] = x; b0 += n
        C0, D0, UL = unit_arrays(fs, starts, ends, secst)
        b, _ = run(Ku, NKu, C0, D0, UL, log=lambda *a: None)
        out.append(b.max(0).tolist()); print('nul', r, np.round(b.max(0), 2), flush=True)
    json.dump(dict(modeles=list(spell.MODELS), max_par_nul=out), open(os.path.join(OUT, 'starts_nulls.json'), 'w'), indent=1)


if __name__ == '__main__':
    controls() if '--controls' in sys.argv else nulls() if '--nulls' in sys.argv else main()
