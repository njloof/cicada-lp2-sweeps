# -*- coding: utf-8 -*-
"""Lot 2, calcul principal : alphabet caché σ + transformation affine libre par mot + clé par position, tout inconnu.

Étape A (GPU, un fil = une chaîne de recuit) : mots de 3 runes seulement. Leur forme canonique ne dépend que de σ et de
  deux nombres de clé (k1, k2) : 841 clés. Pour chaque clé, des milliers de chaînes de recuit sur σ (échanges de 2 runes,
  score = somme des log-probabilités des formes, table tirée d'un dictionnaire anglais décalé par la clé).
  Une vraie solution donne un score très au-dessus du plafond atteint par sur-ajustement (contrôles : ~ -1750 contre -2140).
Étape B : pour les meilleurs (σ, k1, k2), on cherche k3… avec les mots plus longs, puis on déchiffre mot par mot.
Contrôles : faux textes anglais chiffrés par la famille (tout doit être retrouvé) ; textes au hasard (plafond du bruit).
Usage : python lot2_stage.py [--controls N] [--null N] [--real] [--spell R] [--chains 4096]
"""
import os, sys, json, time
import numpy as np
import cupy as cp
import spell
import lot2_anneal as la

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'campaign')
INV = la.INV
THR = 260.0            # écart (meilleur - médiane des clés) au-delà duquel on parle de candidat ; textes au hasard : 130 à 150

_SRC = r'''
__device__ inline unsigned int rnd(unsigned int* s) { unsigned int x = *s; x ^= x << 13; x ^= x >> 17; x ^= x << 5; *s = x; return x; }
__device__ inline int code3(const unsigned char* h, const unsigned char* w, const unsigned char* INV) {
    int h1 = h[w[0]]; int d2 = h[w[1]] - h1; if (d2 < 0) d2 += 29; int d3 = h[w[2]] - h1; if (d3 < 0) d3 += 29;
    if (d2) return 1 + 29 * ((d3 * INV[d2]) % 29);
    return d3 ? 29 : 0;
}
extern "C" __global__
void anneal3(const unsigned char* W, int nw, const int* RS, const unsigned short* RL, const float* TAB,
             const unsigned char* INV, int nkeys, int cpk, unsigned int seed0, int steps, float T0, float T1,
             float* best_out, unsigned char* state_out)
{
    int tid = blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= nkeys * cpk) return;
    const float* T = TAB + (size_t)(tid / cpk) * 841;
    unsigned int s = seed0 ^ ((unsigned int)tid * 2654435761u + 12345u); if (s == 0) s = 1;
    for (int i = 0; i < 8; i++) rnd(&s);
    unsigned char h[29], hb[29];
    for (int i = 0; i < 29; i++) h[i] = (unsigned char)i;
    for (int i = 28; i > 0; i--) { int j = rnd(&s) % (i + 1); unsigned char t = h[i]; h[i] = h[j]; h[j] = t; }
    float cur = 0.f;
    for (int i = 0; i < nw; i++) cur += T[code3(h, W + 3 * i, INV)];
    float best = cur; for (int i = 0; i < 29; i++) hb[i] = h[i];
    float l0 = logf(T0), l1 = logf(T1);
    for (int it = 0; it < steps; it++) {
        float temp = expf(l0 + (l1 - l0) * (float)it / (float)steps);
        int x = rnd(&s) % 29; int y = (x + 1 + rnd(&s) % 28) % 29;
        float o = 0.f, n = 0.f;
        for (int q = RS[x]; q < RS[x + 1]; q++) o += T[code3(h, W + 3 * RL[q], INV)];
        for (int q = RS[y]; q < RS[y + 1]; q++) { const unsigned char* w = W + 3 * RL[q]; if (w[0] != x && w[1] != x && w[2] != x) o += T[code3(h, w, INV)]; }
        unsigned char t = h[x]; h[x] = h[y]; h[y] = t;
        for (int q = RS[x]; q < RS[x + 1]; q++) n += T[code3(h, W + 3 * RL[q], INV)];
        for (int q = RS[y]; q < RS[y + 1]; q++) { const unsigned char* w = W + 3 * RL[q]; if (w[0] != x && w[1] != x && w[2] != x) n += T[code3(h, w, INV)]; }
        float d = n - o;
        float u = (float)(rnd(&s) >> 8) * (1.0f / 16777216.0f) + 1e-9f;
        if (d >= 0.f || logf(u) < d / temp) {
            cur += d;
            if (cur > best) { best = cur; for (int i = 0; i < 29; i++) hb[i] = h[i]; }
        } else { t = h[x]; h[x] = h[y]; h[y] = t; }
    }
    best_out[tid] = best;
    for (int i = 0; i < 29; i++) state_out[(size_t)tid * 29 + i] = hb[i];
}
'''
_K = cp.RawKernel(_SRC, 'anneal3')


def dict3(model):
    with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
        ws = spell.words(f.read(), model)
    return ws


def tables3(train):
    """(841 clés, 841 codes) : log P(forme canonique) des mots de 3 runes décalés par (0, k1, k2)."""
    D = np.array([w for w in train if len(w) == 3], np.int64)
    T = np.zeros((841, 841), np.float32)
    for k1 in range(29):
        for k2 in range(29):
            X = (D + np.array([0, k1, k2])) % 29
            cnt = np.bincount(la.canon_np(X), minlength=841).astype(np.float64) + 0.02
            T[k1 * 29 + k2] = np.log(cnt / cnt.sum())
    return T


def stage_a(cwords, T, chains, log, steps=4000, cpk=48, seed=1):
    W = np.array([w for w in cwords if len(w) == 3], np.uint8)
    nw = len(W)
    lists = [[] for _ in range(29)]
    for i, w in enumerate(W):
        for r in set(w.tolist()):
            lists[r].append(i)
    RS = np.zeros(30, np.int32); RS[1:] = np.cumsum([len(x) for x in lists])
    RL = np.array([i for x in lists for i in x], np.uint16)
    gW, gRS, gRL, gT, gI = cp.asarray(W.ravel()), cp.asarray(RS), cp.asarray(RL), cp.asarray(T.ravel()), cp.asarray(INV.astype(np.uint8))
    best = np.full(841, -1e9, np.float32); state = np.zeros((841, 29), np.uint8); allb = []
    t0 = time.time(); n = 841 * cpk
    for r in range(max(1, chains // cpk)):
        bo = cp.zeros(n, cp.float32); so = cp.zeros(n * 29, cp.uint8)
        _K(((n + 127) // 128,), (128,), (gW, np.int32(nw), gRS, gRL, gT, gI, np.int32(841), np.int32(cpk),
                                         np.uint32((seed * 7919 + r * 104729 + 17) % 4294967291), np.int32(steps), np.float32(20.0), np.float32(1.0), bo, so))
        b = cp.asnumpy(bo).reshape(841, cpk); s = cp.asnumpy(so).reshape(841, cpk, 29)
        j = b.argmax(1); bb = b[np.arange(841), j]; up = bb > best
        best[up] = bb[up]; state[up] = s[np.arange(841), j][up]
        allb.append(np.sort(b.ravel())[-2000:])
        med = float(np.median(best)); top = np.sort(best)[::-1][:3]
        if r % 8 == 0 or (top[0] - med) > THR:
            log('    %5d chaînes par clé | meilleur par clé : médiane %.0f, trois premiers %.0f %.0f %.0f | %.0f s' % ((r + 1) * cpk, med, top[0], top[1], top[2], time.time() - t0))
        if (top[0] - med) > THR and (r + 1) * cpk >= 1536:
            break
    return best, state, nw


def stage_b(cwords, train, h, k12, log):
    """Complète la clé (k3, k4) avec les mots de 4 et 5+ runes, σ fixée ; puis déchiffre."""
    key = np.array([0, k12 // 29, k12 % 29, 0, 0, 0], np.int64)
    S = cp.asarray(h[None].astype(np.int64))
    for pos in (3, 4):
        sc = []
        for v in range(29):
            key[pos] = v
            m = la.Model(cwords, la.tables(train, key))
            m.C = {k: c for k, c in m.C.items() if k <= pos + 1}
            sc.append(float(m.score(S)[0]))
        key[pos] = int(np.argmax(sc))
        log('    clé position %d : %d (score %.0f, second %.0f)' % (pos, key[pos], max(sc), sorted(sc)[-2]))
    return key


def decode(cwords, train, h, key, nshow=40):
    """Mot par mot : le (a, b) qui donne le mot le plus probable du dictionnaire (5 premières runes pour la clé)."""
    from collections import Counter
    cnt = Counter(tuple(w) for w in train)
    out = []
    for w in cwords[:nshow]:
        hh = h[np.array(w)]; best = (0, None)
        for a in range(1, 29):
            ia = int(INV[a])
            for b in range(29):
                p = tuple(int((ia * (x - b) - (key[j] if j < 6 else 0)) % 29) for j, x in enumerate(hh))
                c = cnt.get(p, 0)
                if c > best[0]:
                    best = (c, p)
        out.append(spell.letters(np.array(best[1]), 'R') if best[1] else '?' * len(w))
    return ' '.join(out)


def run(cwords, train, T, chains, log, truth=None, seed=1):
    best, state, nw = stage_a(cwords, T, chains, log, seed=seed)
    o = np.argsort(-best); med = float(np.median(best)); sd = float(best.std())
    res = dict(mots3=nw, mediane=med, meilleur=float(best[o[0]]), ecart=float(best[o[0]] - med), cle=int(o[0]))
    log('  étape A : meilleur %.0f (clé k1=%d k2=%d) ; médiane des clés %.0f ; écart %.0f' % (best[o[0]], o[0] // 29, o[0] % 29, med, best[o[0]] - med))
    if truth is not None:
        inv, key = truth
        res['runes_justes'] = la.affine_match(state[o[0]].astype(np.int64), inv)
        res['cle_juste'] = bool(o[0] == int(key[1] - key[0]) % 29 * 29 + int(key[2] - key[0]) % 29)
        log('  contrôle : runes justes à une affine près %d / 29 ; clé juste : %s' % (res['runes_justes'], res['cle_juste']))
    res["par_cle"] = [round(float(x), 1) for x in best]
    if best[o[0]] - med > THR:
        h = state[o[0]].astype(np.int64)
        key = stage_b(cwords, train, h, int(o[0]), log)
        txt = decode(cwords, train, h, key)
        res['cle_complete'] = key.tolist(); res['sigma_inv'] = h.tolist(); res['debut'] = txt
        log('  étape B : clé %s' % key.tolist()); log('  début déchiffré : ' + txt[:300])
    return res


def main():
    import layout, randomness
    model = sys.argv[sys.argv.index('--spell') + 1] if '--spell' in sys.argv else 'R'
    chains = int(sys.argv[sys.argv.index('--chains') + 1]) if '--chains' in sys.argv else 4096
    logf = open(os.path.join(OUT, 'lot2_stage.log'), 'a', encoding='utf-8')
    def log(msg):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
        print(line, flush=True); logf.write(line + '\n'); logf.flush()
    ws = dict3(model); half = len(ws) // 2
    train = [w for w in ws[:half] if len(w) >= 3]
    T = tables3(train)
    rng = np.random.default_rng(404); res = {}
    if '--controls' in sys.argv:
        for r in range(int(sys.argv[sys.argv.index('--controls') + 1])):
            o = half + int(rng.integers(0, len(ws) - half - 2900)); plain = ws[o:o + 2900]
            sigma = rng.permutation(29); key = rng.integers(0, 29, 6); cw = []
            for w in plain:
                a = int(rng.integers(1, 29)); b = int(rng.integers(29))
                cw.append([int(sigma[(a * (x + key[j % 6]) + b) % 29]) for j, x in enumerate(w)])
            log('CONTRÔLE planté %d (orthographe %s)' % (r, model))
            res['plante%d' % r] = run(cw, train, T, chains, log, truth=(np.argsort(sigma), key), seed=10 + r)
            log('  clair réel : ' + ' '.join(spell.letters(np.array(w), model) for w in plain[:40])[:300])
    L = layout.layout(); c = L['c']; wst = L['wst']; n = len(c)
    words_of = lambda cc: [cc[a:b].tolist() for a, b in zip(wst, np.r_[wst[1:], n])]
    if '--null' in sys.argv:
        secs = randomness.sections()
        for r in range(int(sys.argv[sys.argv.index('--null') + 1])):
            cc = np.concatenate(randomness.synth(secs, 86 / (n - 9), rng))
            log('NUL %d (texte au hasard, mise en page du Liber Primus)' % r)
            res['nul%d' % r] = run(words_of(cc), train, T, chains, log, seed=50 + r)
    if '--real' in sys.argv:
        log('LIBER PRIMUS (orthographe %s, %d chaînes par clé)' % (model, chains))
        res['reel'] = run(words_of(c), train, T, chains, log, seed=99)
    p = os.path.join(OUT, 'lot2_stage_%s.json' % model)
    old = json.load(open(p)) if os.path.exists(p) else {}
    old.update(res); json.dump(old, open(p, 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
