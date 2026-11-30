# -*- coding: utf-8 -*-
"""Lot 2 ter : décodeur qui gère À LA FOIS les runes de bourrage et la structure dans les mots.

Famille : c = σ(a_w·(p + k_j) + b_w), σ alphabet caché commun, (a_w, b_w) libres par mot, clé k_j par position RÉELLE
dans le mot (la clé n'avance pas sur un nul), et une proportion Q de runes de bourrage glissées n'importe où dans le mot.
Le recuit (GPU, un bloc = une clé (k1, k2), un fil = une chaîne) note σ avec une vraisemblance de MÉLANGE : pour chaque mot
chiffré de longueur L, somme sur toutes les façons d'y placer 0, 1 ou 2 nuls (poids = loi des longueurs × loi binomiale du
bourrage) du rapport P(forme canonique du mot réel | clé) / P(forme | hasard). Tables : mots réels de 3 runes, de 4 runes
(k3 intégré), 4 premières runes des mots ≥ 5 (k3 intégré). Tous les mots du texte servent (pas seulement ceux de 3 runes).
Contrôles : faux textes plantés (avec bourrage), textes au hasard, puis le Liber Primus.
Usage : python lot2_mix.py [--spell R,L] [--planted 4] [--null 2] [--real] [--rounds 32] [--cpk 64] [--steps 3000]
"""
import os, sys, json, time, itertools, math, zlib
import numpy as np
import cupy as cp
import spell, layout, randomness
import lot2_anneal as la

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'campaign')
INV = la.INV
Q = 0.1065
KMAX = int(os.environ.get('LOT2_KMAX', '1'))                       # nuls au plus par mot dans la vraisemblance

NULLMODE = os.environ.get('LOT2_NULLS', 'rune')     # 'rune' : ~Q par rune ; 'word' : au plus UN nul par mot, part RW des mots
RW = float(os.environ.get('LOT2_R', '0.324'))


def arg(name, default, typ=str):
    return typ(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


_SRC = r'''
__device__ __forceinline__ unsigned int rnd(unsigned int* s) { unsigned int x = *s; x ^= x << 13; x ^= x >> 17; x ^= x << 5; *s = x; return x; }
__constant__ unsigned char INVC[29];
__device__ __forceinline__ int canon(const unsigned char* h, const unsigned char* r, int n) {
    int v0 = h[r[0]]; int d[3]; int piv = 0;
    for (int j = 1; j < n; j++) { int x = h[r[j]] - v0; if (x < 0) x += 29; d[j - 1] = x; if (!piv && x) piv = x; }
    if (!piv) return 0;
    int ip = INVC[piv]; int code = 0, m = 1;
    for (int j = 0; j < n - 1; j++) { code += ((d[j] * ip) % 29) * m; m *= 29; }
    return code;
}
__device__ __forceinline__ float wordlr(const unsigned char* h, int w, const int* TS, const float* TW, const unsigned char* TT,
                                        const unsigned char* TR, const float* REST, const float* T3, const float* T4, const float* T4p) {
    float s = REST[w];
    for (int t = TS[w]; t < TS[w + 1]; t++) {
        int ty = TT[t];
        if (ty == 0) s += TW[t] * __expf(T3[canon(h, TR + 4 * t, 3)]);
        else if (ty == 1) s += TW[t] * __expf(T4[canon(h, TR + 4 * t, 4)]);
        else s += TW[t] * __expf(T4p[canon(h, TR + 4 * t, 4)]);
    }
    return __logf(s);
}
extern "C" __global__
void anneal(int nw, const int* TS, const float* TW, const unsigned char* TT, const unsigned char* TR, const float* REST,
            const unsigned int* MASK, const int* RS, const unsigned short* RL,
            const float* TAB3, const float* TAB4, const float* TAB4p, int cpk, unsigned int seed0, int steps,
            float T0, float T1, float* WL, float* best_out, unsigned char* state_out, int kstride,
            const unsigned char* init, int use_init)
{
    int key = blockIdx.x * kstride; int tid = blockIdx.x * cpk + threadIdx.x; int nth = gridDim.x * cpk;
    if (threadIdx.x >= cpk) return;
    const float* T3 = TAB3 + (size_t)key * 841; const float* T4 = TAB4 + (size_t)key * 24389; const float* T4p = TAB4p + (size_t)key * 24389;
    unsigned int s = seed0 ^ ((unsigned int)tid * 2654435761u + 12345u); if (s == 0) s = 1;
    for (int i = 0; i < 8; i++) rnd(&s);
    unsigned char h[29], hb[29];
    for (int i = 0; i < 29; i++) h[i] = (unsigned char)i;
    for (int i = 28; i > 0; i--) { int j = rnd(&s) % (i + 1); unsigned char t = h[i]; h[i] = h[j]; h[j] = t; }
    if (use_init) for (int i = 0; i < 29; i++) h[i] = init[(size_t)tid * 29 + i];
    float cur = 0.f;
    for (int w = 0; w < nw; w++) { float v = wordlr(h, w, TS, TW, TT, TR, REST, T3, T4, T4p); WL[(size_t)w * nth + tid] = v; cur += v; }
    float best = cur; for (int i = 0; i < 29; i++) hb[i] = h[i];
    float l0 = logf(T0), l1 = logf(T1);
    for (int it = 0; it < steps; it++) {
        float temp = __expf(l0 + (l1 - l0) * (float)it / (float)steps);
        int x = rnd(&s) % 29; int y = (x + 1 + rnd(&s) % 28) % 29;
        unsigned char t = h[x]; h[x] = h[y]; h[y] = t;
        float d = 0.f;
        for (int q = RS[x]; q < RS[x + 1]; q++) { int w = RL[q]; d += wordlr(h, w, TS, TW, TT, TR, REST, T3, T4, T4p) - WL[(size_t)w * nth + tid]; }
        for (int q = RS[y]; q < RS[y + 1]; q++) { int w = RL[q]; if (!(MASK[w] >> x & 1u)) d += wordlr(h, w, TS, TW, TT, TR, REST, T3, T4, T4p) - WL[(size_t)w * nth + tid]; }
        float u = (float)(rnd(&s) >> 8) * (1.0f / 16777216.0f) + 1e-9f;
        if (d >= 0.f || __logf(u) < d / temp) {
            cur += d;
            for (int q = RS[x]; q < RS[x + 1]; q++) { int w = RL[q]; WL[(size_t)w * nth + tid] = wordlr(h, w, TS, TW, TT, TR, REST, T3, T4, T4p); }
            for (int q = RS[y]; q < RS[y + 1]; q++) { int w = RL[q]; if (!(MASK[w] >> x & 1u)) WL[(size_t)w * nth + tid] = wordlr(h, w, TS, TW, TT, TR, REST, T3, T4, T4p); }
            if (cur > best) { best = cur; for (int i = 0; i < 29; i++) hb[i] = h[i]; }
        } else { t = h[x]; h[x] = h[y]; h[y] = t; }
    }
    best_out[tid] = best;
    for (int i = 0; i < 29; i++) state_out[(size_t)tid * 29 + i] = hb[i];
}

// variante : la clé (k1, k2) fait partie de l'état de la chaîne (mouvement de clé avec probabilité PK, rescore complet)
extern "C" __global__
void anneal_joint(int nw, const int* TS, const float* TW, const unsigned char* TT, const unsigned char* TR, const float* REST,
            const unsigned int* MASK, const int* RS, const unsigned short* RL,
            const float* TAB3, const float* TAB4, const float* TAB4p, unsigned int seed0, int steps,
            float T0, float T1, float PK, float* WL, float* best_out, unsigned char* state_out, int* key_out, int nth)
{
    int tid = blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= nth) return;
    unsigned int s = seed0 ^ ((unsigned int)tid * 2654435761u + 12345u); if (s == 0) s = 1;
    for (int i = 0; i < 8; i++) rnd(&s);
    int key = rnd(&s) % 841;
    const float* T3 = TAB3 + (size_t)key * 841; const float* T4 = TAB4 + (size_t)key * 24389; const float* T4p = TAB4p + (size_t)key * 24389;
    unsigned char h[29], hb[29]; int kb = key;
    for (int i = 0; i < 29; i++) h[i] = (unsigned char)i;
    for (int i = 28; i > 0; i--) { int j = rnd(&s) % (i + 1); unsigned char t = h[i]; h[i] = h[j]; h[j] = t; }
    float cur = 0.f;
    for (int w = 0; w < nw; w++) { float v = wordlr(h, w, TS, TW, TT, TR, REST, T3, T4, T4p); WL[(size_t)w * nth + tid] = v; cur += v; }
    float best = cur; for (int i = 0; i < 29; i++) hb[i] = h[i];
    float l0 = logf(T0), l1 = logf(T1);
    for (int it = 0; it < steps; it++) {
        float temp = __expf(l0 + (l1 - l0) * (float)it / (float)steps);
        float u0 = (float)(rnd(&s) >> 8) * (1.0f / 16777216.0f);
        if (u0 < PK) {
            int k1 = key / 29, k2 = key % 29;
            if (rnd(&s) & 1) k1 = (k1 + 1 + rnd(&s) % 28) % 29; else k2 = (k2 + 1 + rnd(&s) % 28) % 29;
            int nk = k1 * 29 + k2;
            const float* N3 = TAB3 + (size_t)nk * 841; const float* N4 = TAB4 + (size_t)nk * 24389; const float* N4p = TAB4p + (size_t)nk * 24389;
            float tot = 0.f;
            for (int w = 0; w < nw; w++) tot += wordlr(h, w, TS, TW, TT, TR, REST, N3, N4, N4p);
            float d = tot - cur;
            float u = (float)(rnd(&s) >> 8) * (1.0f / 16777216.0f) + 1e-9f;
            if (d >= 0.f || __logf(u) < d / temp) {
                key = nk; T3 = N3; T4 = N4; T4p = N4p; cur = tot;
                for (int w = 0; w < nw; w++) WL[(size_t)w * nth + tid] = wordlr(h, w, TS, TW, TT, TR, REST, T3, T4, T4p);
                if (cur > best) { best = cur; kb = key; for (int i = 0; i < 29; i++) hb[i] = h[i]; }
            }
            continue;
        }
        int x = rnd(&s) % 29; int y = (x + 1 + rnd(&s) % 28) % 29;
        unsigned char t = h[x]; h[x] = h[y]; h[y] = t;
        float d = 0.f;
        for (int q = RS[x]; q < RS[x + 1]; q++) { int w = RL[q]; d += wordlr(h, w, TS, TW, TT, TR, REST, T3, T4, T4p) - WL[(size_t)w * nth + tid]; }
        for (int q = RS[y]; q < RS[y + 1]; q++) { int w = RL[q]; if (!(MASK[w] >> x & 1u)) d += wordlr(h, w, TS, TW, TT, TR, REST, T3, T4, T4p) - WL[(size_t)w * nth + tid]; }
        float u = (float)(rnd(&s) >> 8) * (1.0f / 16777216.0f) + 1e-9f;
        if (d >= 0.f || __logf(u) < d / temp) {
            cur += d;
            for (int q = RS[x]; q < RS[x + 1]; q++) { int w = RL[q]; WL[(size_t)w * nth + tid] = wordlr(h, w, TS, TW, TT, TR, REST, T3, T4, T4p); }
            for (int q = RS[y]; q < RS[y + 1]; q++) { int w = RL[q]; if (!(MASK[w] >> x & 1u)) WL[(size_t)w * nth + tid] = wordlr(h, w, TS, TW, TT, TR, REST, T3, T4, T4p); }
            if (cur > best) { best = cur; kb = key; for (int i = 0; i < 29; i++) hb[i] = h[i]; }
        } else { t = h[x]; h[x] = h[y]; h[y] = t; }
    }
    best_out[tid] = best; key_out[tid] = kb;
    for (int i = 0; i < 29; i++) state_out[(size_t)tid * 29 + i] = hb[i];
}
'''
_MOD = cp.RawModule(code=_SRC, options=('--use_fast_math',))
_K = _MOD.get_function('anneal')
_KJ = _MOD.get_function('anneal_joint')
_g = _MOD.get_global('INVC')
cp.ndarray((29,), cp.uint8, _g)[...] = cp.asarray(INV.astype(np.uint8))


def uniform_logp(n):
    """log P(forme canonique) pour n runes au hasard (énumération exacte)."""
    X = np.stack(np.meshgrid(*[np.arange(29)] * n, indexing='ij'), -1).reshape(-1, n)
    cnt = np.bincount(la.canon_np(X), minlength=29 ** (n - 1)).astype(np.float64)
    with np.errstate(divide='ignore'):
        return np.log(cnt / cnt.sum())


def build_tables(train):
    """Log-rapports (forme | clé) / (forme | hasard) : T3 (841, 841), T4 et T4p (841, 24389), k3 intégré."""
    U3, U4 = uniform_logp(3), uniform_logp(4)
    D3 = cp.asarray(np.array([w for w in train if len(w) == 3], np.int64))
    D4 = cp.asarray(np.array([w for w in train if len(w) == 4], np.int64))
    D5 = cp.asarray(np.array([w[:4] for w in train if len(w) >= 5], np.int64))
    inv = cp.asarray(INV); pw = cp.asarray(la.PW)

    def canon(X):
        d = (X - X[:, :1]) % 29; nz = d != 0
        first = nz.argmax(1); piv = cp.where(nz.any(1), d[cp.arange(len(d)), first], 1)
        g = (d * inv[piv][:, None]) % 29
        return (g[:, 1:] * pw[:X.shape[1] - 1]).sum(1)
    T3 = np.zeros((841, 841), np.float32); T4 = np.zeros((841, 24389), np.float32); T4p = np.zeros((841, 24389), np.float32)
    sh3 = cp.stack([cp.asarray([0, 0, 0, v]) for v in range(29)])[:, None, :]
    for k1 in range(29):
        for k2 in range(29):
            k = k1 * 29 + k2
            c = cp.bincount(canon((D3 + cp.asarray([0, k1, k2])) % 29), minlength=841).astype(cp.float64)
            T3[k] = cp.asnumpy(cp.log((c + 0.02) / (c.sum() + 0.02 * 841)))
            for D, T in ((D4, T4), (D5, T4p)):
                X = (D[None] + cp.asarray([0, k1, k2, 0])[None, None] + sh3) % 29
                c = cp.bincount(canon(X.reshape(-1, 4)), minlength=24389).astype(cp.float64)
                T[k] = cp.asnumpy(cp.log((c + 0.5) / (c.sum() + 0.5 * 24389)))
    for T, U in ((T3, U3), (T4, U4), (T4p, U4)):
        ok = np.isfinite(U)
        T[:, ok] -= U[ok]; T[:, ~ok] = -30.0              # formes impossibles au hasard : n'arrivent jamais
    return T3, T4, T4p


def pattern_terms(L, plen):
    """Mot chiffré de longueur L : liste (poids, type, positions des runes réelles utilisées) + poids sans information."""
    terms = {}; rest = 0.0; tot = 0.0
    for k in range(0, min(KMAX, L - 1) + 1):
        m = L - k
        pm = plen.get(m, 0.0)
        if pm <= 0:
            continue
        if NULLMODE == 'word':
            if k > 1:
                continue
            w = pm * (RW if k == 1 else 1 - RW) / math.comb(L, k)
        else:
            w = pm * math.comb(m, k) * Q ** k * (1 - Q) ** (m - k) / math.comb(L, k)
        for nulls in itertools.combinations(range(L), k):
            real = [i for i in range(L) if i not in nulls]
            tot += w
            if m == 3: key = (0, tuple(real))
            elif m == 4: key = (1, tuple(real))
            elif m >= 5: key = (2, tuple(real[:4]))
            else:
                rest += w; continue
            terms[key] = terms.get(key, 0.0) + w
    return [(w / tot, ty, pos) for (ty, pos), w in terms.items()], rest / tot


def pack(cwords, plen):
    cache = {}; TS = [0]; TW = []; TT = []; TR = []; REST = []; MASK = []
    for w in cwords:
        L = len(w)
        if L < 3:
            continue
        if L not in cache:
            cache[L] = pattern_terms(L, plen)
        terms, rest = cache[L]
        if not terms:
            continue
        m = 0
        for (wt, ty, pos) in terms:
            TW.append(wt); TT.append(ty); TR.extend([w[i] for i in pos] + [0] * (4 - len(pos)))
            for i in pos:
                m |= 1 << w[i]
        TS.append(len(TW)); REST.append(rest); MASK.append(m)
    nw = len(REST)
    lists = [[i for i in range(nw) if MASK[i] >> r & 1] for r in range(29)]
    RS = np.zeros(30, np.int32); RS[1:] = np.cumsum([len(x) for x in lists])
    RL = np.array([i for x in lists for i in x], np.uint16)
    return dict(nw=nw, TS=np.array(TS, np.int32), TW=np.array(TW, np.float32), TT=np.array(TT, np.uint8),
                TR=np.array(TR, np.uint8), REST=np.array(REST, np.float32), MASK=np.array(MASK, np.uint32), RS=RS, RL=RL)


class Decoder:
    def __init__(self, tabs):
        self.T = [cp.asarray(t.ravel()) for t in tabs]

    def run(self, cwords, plen, rounds, cpk, steps, log, seed=1, T0=8.0, T1=0.3):
        P = pack(cwords, plen)
        g = {k: cp.asarray(v) for k, v in P.items() if k != 'nw'}
        nth = 841 * cpk
        WL = cp.zeros(P['nw'] * nth, cp.float32)
        best = np.full(841, -1e9, np.float32); state = np.zeros((841, 29), np.uint8); t0 = time.time()
        for r in range(rounds):
            bo = cp.zeros(nth, cp.float32); so = cp.zeros(nth * 29, cp.uint8)
            _K((841,), (cpk,), (np.int32(P['nw']), g['TS'], g['TW'], g['TT'], g['TR'], g['REST'], g['MASK'], g['RS'], g['RL'],
                                self.T[0], self.T[1], self.T[2], np.int32(cpk), np.uint32((seed * 7919 + r * 104729 + 17) % 4294967291),
                                np.int32(steps), np.float32(T0), np.float32(T1), WL, bo, so, np.int32(1), so, np.int32(0)))
            b = cp.asnumpy(bo).reshape(841, cpk); s = cp.asnumpy(so).reshape(841, cpk, 29)
            j = b.argmax(1); bb = b[np.arange(841), j]; up = bb > best
            best[up] = bb[up]; state[up] = s[np.arange(841), j][up]
            med = float(np.median(best)); top = np.sort(best)[::-1][:3]
            if r % 4 == 0 or r == rounds - 1:
                log('    %5d chaînes par clé | médiane %.1f | trois premiers %.1f %.1f %.1f | écart %.1f | %.0f s'
                    % ((r + 1) * cpk, med, top[0], top[1], top[2], top[0] - med, time.time() - t0))
        return best, state, P['nw']


def plant(plain, rng, nulls=True):
    sigma = rng.permutation(29); key = rng.integers(0, 29, 12); cw = []
    for w in plain:
        m = len(w)
        k = (int(rng.random() < RW) if NULLMODE == 'word' else int(rng.binomial(m, Q))) if nulls else 0
        L = m + k; npos = set(rng.choice(L, k, replace=False).tolist()) if k else set()
        a = int(rng.integers(1, 29)); b = int(rng.integers(29)); j = 0; x = []
        for i in range(L):
            if i in npos:
                x.append(int(rng.integers(29)))
            else:
                x.append(int(sigma[(a * (w[j] + key[j % 12]) + b) % 29])); j += 1
        cw.append(x)
    return cw, (np.argsort(sigma), key)


def main():
    models = arg('--spell', 'R,L').split(',')
    rounds = arg('--rounds', 32, int); cpk = arg('--cpk', 64, int); steps = arg('--steps', 3000, int)
    logf = open(os.path.join(OUT, 'lot2_mix.log'), 'a', encoding='utf-8')

    def log(msg):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
        print(line, flush=True); logf.write(line + '\n'); logf.flush()
    rng = np.random.default_rng(arg('--seed', 2611, int))
    L_ = layout.layout(); c = L_['c']; wst = L_['wst']; n = len(c)
    words_of = lambda cc: [cc[a:b].tolist() for a, b in zip(wst, np.r_[wst[1:], n])]
    nlp = len(words_of(c))
    resp = os.path.join(OUT, 'lot2_mix.json')
    res = json.load(open(resp)) if os.path.exists(resp) else {}
    log('réglages : %s' % ' '.join(sys.argv[1:]))
    for model in models:
        with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
            ws = [w for w in spell.words(f.read(), model) if w]
        half = len(ws) // 2; train = ws[:half]
        lens = np.bincount([len(w) for w in train]); plen = {m: lens[m] / lens.sum() for m in range(1, len(lens))}
        t0 = time.time(); D = Decoder(build_tables(train)); log('%s : tables prêtes (%.0f s)' % (model, time.time() - t0))
        runs = []
        for r in range(arg('--planted', 4, int)):
            o = half + int(rng.integers(0, len(ws) - half - nlp - 10)); plain = ws[o:o + int(nlp / (1 + Q))]
            cw, truth = plant(plain, rng, nulls='--nonulls' not in sys.argv); runs.append(('planté %d' % r, cw, truth))
        for r in range(arg('--null', 2, int)):
            runs.append(('hasard %d' % r, words_of(np.concatenate(randomness.synth(randomness.sections(), 86 / (n - 9), rng))), None))
        if '--real' in sys.argv:
            runs.append(('LIBER PRIMUS', words_of(c), None))
        for label, cw, truth in runs:
            log('%s | %s : %d mots' % (model, label, len(cw)))
            best, state, nw = D.run(cw, plen, rounds, cpk, steps, log, seed=int(rng.integers(1, 1 << 30)))
            o = int(np.argmax(best)); med = float(np.median(best)); top = np.sort(best)[::-1]
            mad = float(np.median(np.abs(best - med))) + 1e-9
            extra = ''
            d = dict(ecart=float(top[0] - med), second=float(top[1] - med), mad=mad, z=float((top[0] - med) / mad), cle=o, mots=nw)
            if truth is not None:
                inv, key = truth; kt = int((key[1] - key[0]) % 29 * 29 + (key[2] - key[0]) % 29)
                d['runes_justes'] = la.affine_match(state[o].astype(np.int64), inv); d['cle_juste'] = bool(o == kt)
                d['rang_vraie_cle'] = int((best > best[kt]).sum()); d['ecart_vraie_cle'] = float(best[kt] - med)
                extra = ' | runes justes %d/29, clé juste %s (rang de la vraie clé %d)' % (d['runes_justes'], d['cle_juste'], d['rang_vraie_cle'])
            log('%s | %-12s : écart %.1f (2e : %.1f, dispersion %.1f, z %.1f)%s' % (model, label, d['ecart'], d['second'], mad, d['z'], extra))
            d['sigma_inv'] = state[o].tolist(); res['%s|%s' % (model, label)] = d
            json.dump(res, open(resp, 'w'), indent=1)


STOP = os.path.join(os.path.dirname(OUT), 'STOP')


def full():
    """Recherche complète reprenable : python lot2_mix.py --full R --chains 49152 [--text lp|hasard|planteN] [--kstride 1]
    Chaque tour = 64 chaînes de 3000 pas sur chacune des clés ; état sauvé après chaque tour ; pause = fichier STOP."""
    model = arg('--full', 'R'); chains = arg('--chains', 49152, int); text = arg('--text', 'lp'); ks = arg('--kstride', 1, int)
    cpk = 64; steps = 3000; nkeys = (841 + ks - 1) // ks
    tag = 'lot2_mix%s_%s_%s' % (os.environ.get('LOT2_TAG', ''), model, text)
    logf = open(os.path.join(OUT, tag + '.log'), 'a', encoding='utf-8')

    def log(msg):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
        print(line, flush=True); logf.write(line + '\n'); logf.flush()
    with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
        ws = [w for w in spell.words(f.read(), model) if w]
    half = len(ws) // 2; train = ws[:half]
    lens = np.bincount([len(w) for w in train]); plen = {m: lens[m] / lens.sum() for m in range(1, len(lens))}
    L_ = layout.layout(); c = L_['c']; wst = L_['wst']; n = len(c)
    words_of = lambda cc: [cc[a:b].tolist() for a, b in zip(wst, np.r_[wst[1:], n])]
    truth = None
    if text == 'lp':
        cw = words_of(c)
    elif text.startswith('hasard'):
        cw = words_of(np.concatenate(randomness.synth(randomness.sections(), 86 / (n - 9), np.random.default_rng(7000 + int(text[6:] or 0)))))
    else:
        rng = np.random.default_rng(int(text[6:]))
        o = half + int(rng.integers(0, len(ws) - half - 3000)); plain = ws[o:o + 2365]
        cw, truth = plant(plain, rng, nulls=True)
    tabs = build_tables(train)
    T = [cp.asarray(t.ravel()) for t in tabs]
    P = pack(cw, plen); g = {k: cp.asarray(v) for k, v in P.items() if k != 'nw'}
    nth = nkeys * cpk
    WL = cp.zeros(P['nw'] * nth, cp.float32)
    ck = os.path.join(OUT, tag + '.npz')
    if os.path.exists(ck):
        z = np.load(ck); best = z['best']; state = z['state']; done = int(z['done']); allbest = z['allbest']
    else:
        best = np.full(nkeys, -1e9, np.float32); state = np.zeros((nkeys, 29), np.uint8); done = 0; allbest = np.zeros((0,), np.float32)
    keys = np.arange(nkeys) * ks
    log('%s : %d mots, %d termes, %d clés, %d chaînes par clé visées, %d déjà faites' % (tag, P['nw'], len(P['TW']), nkeys, chains, done))
    t0 = time.time(); r0 = done; alerted = False
    while done < chains:
        if os.path.exists(STOP):
            log('pause demandée (fichier STOP)'); break
        bo = cp.zeros(nth, cp.float32); so = cp.zeros(nth * 29, cp.uint8)
        _K((nkeys,), (cpk,), (np.int32(P['nw']), g['TS'], g['TW'], g['TT'], g['TR'], g['REST'], g['MASK'], g['RS'], g['RL'],
                             T[0], T[1], T[2], np.int32(cpk), np.uint32((zlib.crc32(tag.encode()) % 100000 * 7919 + done * 104729 + 17) % 4294967291),
                             np.int32(steps), np.float32(0.5), np.float32(0.03), WL, bo, so, np.int32(ks), so, np.int32(0)))
        b = cp.asnumpy(bo).reshape(nkeys, cpk); sx = cp.asnumpy(so).reshape(nkeys, cpk, 29)
        j = b.argmax(1); bb = b[np.arange(nkeys), j]; up = bb > best
        best[up] = bb[up]; state[up] = sx[np.arange(nkeys), j][up]
        allbest = np.r_[allbest, np.sort(b.ravel())[-20:]].astype(np.float32)
        done += cpk
        np.savez(ck, best=best, state=state, done=done, allbest=allbest)
        if (done // cpk) % 16 == 0 or done >= chains:
            o = np.argsort(-best); med = float(np.median(best)); el = time.time() - t0
            rest = el / (done - r0) * (chains - done) if done > r0 else 0
            log('  %6d / %d chaînes par clé | médiane des clés %.1f | meilleures clés %s : %s | reste ~%.1f h'
                % (done, chains, med, [int(keys[i]) for i in o[:3]], ' '.join('%.1f' % best[i] for i in o[:3]), rest / 3600))
        if best.max() > 120 and not alerted:
            alerted = True; i = int(best.argmax())
            log('  !!! ALERTE : clé %d, score %.1f (seuil 120) — à vérifier, ce n\'est PAS une solution' % (keys[i], best[i]))
    o = np.argsort(-best)
    rep = dict(texte=text, orthographe=model, chaines_par_cle=done, cles=nkeys, mediane=float(np.median(best)),
               top=[(int(keys[i]), float(best[i])) for i in o[:10]], sigma_inv_top=state[o[0]].tolist())
    if truth is not None:
        inv, key = truth; kt = int((key[1] - key[0]) % 29 * 29 + (key[2] - key[0]) % 29)
        rep['vraie_cle'] = kt; rep['runes_justes'] = la.affine_match(state[o[0]].astype(np.int64), inv)
        if kt % ks == 0: rep['score_vraie_cle'] = float(best[kt // ks])
    json.dump(rep, open(os.path.join(OUT, tag + '.json'), 'w'), indent=1)
    log('bilan : ' + json.dumps({k: v for k, v in rep.items() if k != 'sigma_inv_top'}))


if __name__ == '__main__':
    full() if '--full' in sys.argv else main()
