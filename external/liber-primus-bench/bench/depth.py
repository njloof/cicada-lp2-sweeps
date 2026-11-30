# -*- coding: utf-8 -*-
"""Piste 1 : la même clé a-t-elle servi deux fois (« chiffré en profondeur ») ?

Idée : si deux passages A et B ont été chiffrés avec le MÊME morceau de clé, alors à chaque position
alignée, le symbole « nettoyé » est égal dès que les deux clairs ont la même lettre :
  - forme chaînée  : u = (σ(p) + τ(k)) mod 28 ; u_A = u_B  <=>  p_A = p_B   (σ, τ quelconques)
  - forme z29      : c = π1(p) + π2(k) mod 29 ; c_A = c_B  <=>  p_A = p_B   (π1, π2 quelconques)
En anglais, deux lettres prises au hasard sont égales 6,0 % du temps ; avec des clés différentes, 3,6 %.
Le test ne dépend d'aucun livre ni d'aucun alphabet : il couvre toute clé, pourvu qu'un morceau soit réutilisé.

On balaie TOUTES les paires de positions (a, b), a < b, du texte entier (12 956 runes, 9 sections bout à bout) :
  - « fwd » : la clé est relue dans le même sens   -> diagonales b - a = d ;
  - « rev » : la clé est relue à l'envers           -> anti-diagonales a + b = s.
Sur chaque diagonale, on calcule le z des coïncidences dans toutes les fenêtres de W positions
(W = 100 … 6400) et sur la diagonale entière (clé périodique de période d, quel que soit l'alphabet).
Calcul sur GPU (cupy), par paquets de diagonales.

Flux testés :
  inc_skip    : incréments chaînés, doublons retirés (la clé n'avance pas sur un doublon)
  inc_consume : incréments chaînés, doublons = trous (la clé avance)
  raw         : runes du chiffré (forme z29 / Vigenère à alphabets quelconques)

Usage : python depth.py [--null 200] [--controls] [--solved]
"""
import os, sys, json, time
import numpy as np
import cupy as cp
import gp

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'campaign')
WS = [100, 200, 400, 800, 1600, 3200, 6400]
BATCH = 1024


# ---------------------------------------------------------------- flux
def streams_from_sections(secs):
    """secs: liste de listes d'indices de runes. Renvoie dict nom -> np.int8 (-1 = position sans symbole)."""
    out = {'inc_skip': [], 'inc_consume': [], 'raw': []}
    for c in secs:
        sk, co = [], []
        for i in range(1, len(c)):
            d = (c[i] - c[i - 1]) % 29
            if d == 0:
                co.append(-1)
            else:
                sk.append(d - 1); co.append(d - 1)
        out['inc_skip'] += sk + [-1]
        out['inc_consume'] += co + [-1]
        out['raw'] += list(c) + [-1]
    return {k: np.array(v, np.int8) for k, v in out.items()}


def lp_streams():
    corp = gp.unsolved_corpus()
    return streams_from_sections([corp[s][1] for s in gp.UNSOLVED])


# ---------------------------------------------------------------- balayage GPU
def _scan_batch(u, idx_b, n, p0, ws):
    """u : cupy int8 (n,). idx_b : cupy int32 (B, n) = position b associée à a = t (ou -1).
    Renvoie (zmax_w (len(ws), B), argmax_w, z_full (B,), S_full, V_full)."""
    t = cp.arange(n, dtype=cp.int32)[None, :]
    ok = (idx_b >= 0) & (idx_b < n)
    ub = u[cp.clip(idx_b, 0, n - 1)]
    ua = u[t]
    v = ok & (ua >= 0) & (ub >= 0)
    m = v & (ua == ub)
    Cm = cp.zeros((idx_b.shape[0], n + 1), cp.int32); Cm[:, 1:] = cp.cumsum(m, axis=1, dtype=cp.int32)
    Cv = cp.zeros_like(Cm); Cv[:, 1:] = cp.cumsum(v, axis=1, dtype=cp.int32)
    q = p0 * (1 - p0)
    zm, am = [], []
    for W in ws:
        if W >= n:
            zm.append(cp.full(idx_b.shape[0], -99, cp.float32)); am.append(cp.zeros(idx_b.shape[0], cp.int32)); continue
        S = (Cm[:, W:] - Cm[:, :-W]).astype(cp.float32)
        V = (Cv[:, W:] - Cv[:, :-W]).astype(cp.float32)
        z = cp.where(V >= W * 0.5, (S - V * p0) / cp.sqrt(cp.maximum(V, 1) * q), -99)
        zm.append(z.max(axis=1)); am.append(z.argmax(axis=1).astype(cp.int32))
    S = Cm[:, -1].astype(cp.float32); V = Cv[:, -1].astype(cp.float32)
    zf = cp.where(V >= 50, (S - V * p0) / cp.sqrt(cp.maximum(V, 1) * q), -99)
    return cp.stack(zm), cp.stack(am), zf, S, V


def scan(u_np, ws=WS, p0=None, keep=0):
    """Balaie toutes les diagonales (fwd) et anti-diagonales (rev).
    Renvoie dict : par mode, zmax par W (max global), z_full max, et (si keep) les `keep` meilleures cases."""
    u = cp.asarray(u_np)
    n = len(u_np)
    if p0 is None:  # taux de coïncidence attendu sans réutilisation : sum f^2 du flux lui-même
        f = np.bincount(u_np[u_np >= 0], minlength=29).astype(np.float64)
        f /= f.sum()
        p0 = float((f ** 2).sum())
    res = {'p0': p0, 'n': n}
    t = cp.arange(n, dtype=cp.int32)[None, :]
    for mode in ('fwd', 'rev'):
        if mode == 'fwd':
            keys = np.arange(1, n, dtype=np.int32)            # d = b - a
        else:
            keys = np.arange(1, 2 * n - 2, dtype=np.int32)    # s = a + b
        best_w = np.full(len(ws), -99.0); best_f = -99.0
        cand = []
        for i in range(0, len(keys), BATCH):
            kb = cp.asarray(keys[i:i + BATCH])[:, None]
            if mode == 'fwd':
                idx_b = t + kb
            else:
                idx_b = kb - t
                idx_b = cp.where(idx_b > t, idx_b, -1)
            zm, am, zf, S, V = _scan_batch(u, idx_b, n, p0, ws)
            zm_h = cp.asnumpy(zm); zf_h = cp.asnumpy(zf)
            best_w = np.maximum(best_w, zm_h.max(axis=1))
            best_f = max(best_f, float(zf_h.max()))
            if keep:
                am_h = cp.asnumpy(am); S_h = cp.asnumpy(S); V_h = cp.asnumpy(V)
                for wi, W in enumerate(ws):
                    top = np.argsort(-zm_h[wi])[:keep]
                    for j in top:
                        cand.append((float(zm_h[wi, j]), mode, int(keys[i + j]), W, int(am_h[wi, j])))
                top = np.argsort(-zf_h)[:keep]
                for j in top:
                    cand.append((float(zf_h[j]), mode, int(keys[i + j]), 'full', int(S_h[j]), int(V_h[j])))
        res[mode] = {'zmax_w': dict(zip([str(w) for w in ws], best_w.tolist())), 'zmax_full': best_f}
        if keep:
            res[mode]['top'] = sorted(cand, key=lambda x: -x[0])[:keep * 3]
    return res


def gmax(r):
    """Max global de z sur tous les W et les deux modes (pour la valeur p de la famille)."""
    return max(max(r[m]['zmax_w'].values()) for m in ('fwd', 'rev'))


# ---------------------------------------------------------------- contrôles
def synth(rng, X, key_src, L, mode, form, i_pos=None, j_pos=None):
    """Faux Liber Primus (mêmes longueurs de sections), clair anglais, clé = un livre, σ, τ au hasard,
    avec un morceau de clé de longueur L réutilisé (positions de clé i -> j). Renvoie (sections, i, j)."""
    lens = [len(gp.unsolved_corpus()[s][1]) for s in gp.UNSOLVED]
    tot = sum(lens)
    p = X[rng.integers(0, len(X) - tot):][:tot].tolist()
    nk = tot + 10
    o = int(rng.integers(0, len(key_src) - nk))
    K = key_src[o:o + nk].tolist()
    nkey = sum(1 for x in p if x != 28) if form == 'chain' else tot
    if L:
        i = int(rng.integers(0, nkey // 2 - L)) if i_pos is None else i_pos
        j = int(rng.integers(i + L, nkey - L)) if j_pos is None else j_pos
        seg = K[i:i + L]
        K[j:j + L] = seg if mode == 'fwd' else seg[::-1]
    else:
        i = j = None
    secs, pos = [], 0
    if form == 'chain':
        sig = list(rng.permutation(28)) + [0]; tau = list(rng.permutation(29) % 28)
        # chiffrement global (la clé court sur tout le texte), puis découpe en sections
        c = chain_encrypt_skip(p, K, sig, tau, int(rng.integers(29)))
    else:
        pi1, pi2 = rng.permutation(29), rng.permutation(29)
        c = [int((pi1[a] + pi2[b]) % 29) for a, b in zip(p, K)]
    for Ls in lens:
        secs.append(c[pos:pos + Ls]); pos += Ls
    return secs, i, j


def chain_encrypt_skip(p, k, sigma, tau, c0):
    out, prev, j = [], c0, 0
    for x in p:
        if x == 28:
            s = 0
        else:
            s = 1 + ((sigma[x] + tau[k[j]]) % 28); j += 1
        prev = (prev + s) % 29
        out.append(prev)
    return out


def solved():
    """Contrôle sur de VRAIES pages résolues : clé courte répétée (DIVINITY, période 8 ; FIRFUMFERENFE, période 13).
    Une clé périodique = la même clé réutilisée tous les P runes : la diagonale d = P (et ses multiples) doit ressortir."""
    for name, P in (('0_welcome', 8), ('jpg107-167', 13)):
        _, c = gp.load_page(name)
        u = streams_from_sections([c])['raw']
        res = scan(u, ws=[50, 100], keep=5)
        top_full = [x for x in res['fwd']['top'] if x[3] == 'full'][:5]
        print(name, 'runes', len(c), 'période attendue', P, '| meilleures diagonales entières :',
              [(round(x[0], 1), x[2]) for x in top_full])


# ---------------------------------------------------------------- noyau CUDA dédié (mêmes résultats, ~50x plus rapide)
_DKERNEL = cp.RawKernel(r'''
extern "C" __global__
void diag(const signed char* u, int n, int mode, const int* keys, int nkeys,
          const int* Ws, int nW, float p0, float* zout, int* aout, int* Sf, int* Vf)
{
    extern __shared__ unsigned short sh[];
    int bi = blockIdx.x;
    if (bi >= nkeys) return;
    int K = keys[bi];
    int tlo, thi;                       // t dans [tlo, thi)
    if (mode == 0) { tlo = 0; thi = n - K; }
    else { tlo = K - n + 1; if (tlo < 0) tlo = 0; thi = (K - 1) / 2 + 1; if (thi > n) thi = n; }
    int len = thi - tlo; if (len < 0) len = 0;
    unsigned short* Pm = sh;
    unsigned short* Pv = sh + (len + 1);
    __shared__ int cm[256], cv[256];
    int nt = blockDim.x, ti = threadIdx.x;
    int ch = (len + nt - 1) / nt;
    int a0 = ti * ch, a1 = min(a0 + ch, len);
    int sm = 0, sv = 0;
    for (int s = a0; s < a1; s++) {
        int t = tlo + s, b = (mode == 0) ? t + K : K - t;
        signed char x = u[t], y = u[b];
        int v = (x >= 0) && (y >= 0);
        sv += v; sm += v && (x == y);
    }
    cm[ti] = sm; cv[ti] = sv;
    __syncthreads();
    if (ti == 0) {
        int am = 0, av = 0;
        for (int i = 0; i < nt; i++) { int a = cm[i], b = cv[i]; cm[i] = am; cv[i] = av; am += a; av += b; }
        Pm[0] = 0; Pv[0] = 0;
    }
    __syncthreads();
    sm = cm[ti]; sv = cv[ti];
    for (int s = a0; s < a1; s++) {
        int t = tlo + s, b = (mode == 0) ? t + K : K - t;
        signed char x = u[t], y = u[b];
        int v = (x >= 0) && (y >= 0);
        sv += v; sm += v && (x == y);
        Pm[s + 1] = (unsigned short)sm; Pv[s + 1] = (unsigned short)sv;
    }
    __syncthreads();
    float q = p0 * (1.0f - p0);
    __shared__ float rz[256]; __shared__ int ra[256];
    for (int w = 0; w < nW; w++) {
        int W = Ws[w];
        float best = -99.0f; int barg = 0;
        if (W < len) {
            for (int s = ti; s + W <= len; s += nt) {
                float S = (float)(Pm[s + W] - Pm[s]), V = (float)(Pv[s + W] - Pv[s]);
                if (V >= 0.5f * W) {
                    float z = (S - V * p0) * rsqrtf(V * q);
                    if (z > best) { best = z; barg = tlo + s; }
                }
            }
        }
        rz[ti] = best; ra[ti] = barg;
        __syncthreads();
        for (int o = nt / 2; o > 0; o >>= 1) {
            if (ti < o && rz[ti + o] > rz[ti]) { rz[ti] = rz[ti + o]; ra[ti] = ra[ti + o]; }
            __syncthreads();
        }
        if (ti == 0) { zout[(long long)bi * (nW + 1) + w] = rz[0]; aout[(long long)bi * nW + w] = ra[0]; }
        __syncthreads();
    }
    if (ti == 0) {
        int S = Pm[len], V = Pv[len];
        Sf[bi] = S; Vf[bi] = V;
        zout[(long long)bi * (nW + 1) + nW] = (V >= 50) ? (S - V * p0) * rsqrtf(V * q) : -99.0f;
    }
}
''', 'diag')
_DKERNEL.max_dynamic_shared_size_bytes = 64 * 1024


def scan_fast(u_np, ws=WS, p0=None, keep=0):
    """Même interface et mêmes résultats que scan(), via le noyau dédié."""
    n = len(u_np)
    if p0 is None:
        f = np.bincount(u_np[u_np >= 0], minlength=29).astype(np.float64); f /= f.sum()
        p0 = float((f ** 2).sum())
    u = cp.asarray(u_np)
    Wg = cp.asarray(np.array(ws, np.int32)); nW = len(ws)
    res = {'p0': p0, 'n': n}
    for mode, keys in (('fwd', np.arange(1, n, dtype=np.int32)), ('rev', np.arange(1, 2 * n - 2, dtype=np.int32))):
        kg = cp.asarray(keys); nk = len(keys)
        z = cp.empty(nk * (nW + 1), cp.float32); a = cp.empty(nk * nW, cp.int32)
        S = cp.empty(nk, cp.int32); V = cp.empty(nk, cp.int32)
        _DKERNEL((nk,), (256,), (u, np.int32(n), np.int32(mode == 'rev'), kg, np.int32(nk), Wg, np.int32(nW),
                                 np.float32(p0), z, a, S, V), shared_mem=4 * (n + 1))
        z = z.reshape(nk, nW + 1)
        zh = cp.asnumpy(z)
        res[mode] = {'zmax_w': dict(zip([str(w) for w in ws], zh[:, :nW].max(axis=0).tolist())),
                     'zmax_full': float(zh[:, nW].max())}
        if keep:
            ah = cp.asnumpy(a).reshape(nk, nW); Sh = cp.asnumpy(S); Vh = cp.asnumpy(V)
            cand = []
            for wi, W in enumerate(ws):
                for j in np.argsort(-zh[:, wi])[:keep]:
                    cand.append((float(zh[j, wi]), mode, int(keys[j]), W, int(ah[j, wi])))
            for j in np.argsort(-zh[:, nW])[:keep]:
                cand.append((float(zh[j, nW]), mode, int(keys[j]), 'full', int(Sh[j]), int(Vh[j])))
            res[mode]['top'] = sorted(cand, key=lambda x: -x[0])[:keep * 3]
    return res


scan_slow = scan
scan = scan_fast


# ---------------------------------------------------------------- statistiques (Gumbel sur les maxima du nul)
def gumbel_p(x, null):
    """Valeur p d'un maximum x, d'après la loi de Gumbel ajustée (moments) aux maxima du nul."""
    m, s = float(np.mean(null)), float(np.std(null)) + 1e-9
    beta = s * np.sqrt(6) / np.pi; mu = m - 0.5772 * beta
    return float(-np.expm1(-np.exp(-(x - mu) / beta)))


def keys_of(r):
    return [(m, W) for m in ('fwd', 'rev') for W in list(r[m]['zmax_w']) + ['full']]


def val(r, m, W):
    return r[m]['zmax_full'] if W == 'full' else r[m]['zmax_w'][W]


def null_runs(u, nnull, seed, p0=None):
    rng = np.random.default_rng(seed)
    valid = u >= 0; out = []
    for _ in range(nnull):
        v = u.copy(); vals = v[valid]; rng.shuffle(vals); v[valid] = vals
        out.append(scan(v, p0=p0))
    return out


def family_p(r, nulls):
    """p par (mode, W) puis correction de Bonferroni sur les 16 cases."""
    ks = keys_of(r)
    ps = {'%s_%s' % k: gumbel_p(val(r, *k), [val(x, *k) for x in nulls]) for k in ks}
    best = min(ps, key=ps.get)
    return min(1.0, ps[best] * len(ks)), best, ps


# ---------------------------------------------------------------- pages (transcription cicada-solvers, lue comme donnée)
def page_starts():
    """Positions de début des 56 pages (p0 … p55) dans le flux des 12 956 runes. Les sauts de page (%)
    viennent de untrusted/cicada-solvers_cicada-library/cicada/liber_primus.txt ; chaque page doit être retrouvée
    telle quelle, à la suite, dans notre transcription (sinon : erreur)."""
    raw = open(os.path.join(gp.UNTRUSTED, 'cicada-solvers_cicada-library', 'cicada', 'liber_primus.txt'),
               encoding='utf-8').read()
    U = ''.join(gp.idx_to_runes(gp.unsolved_corpus()[s][1]) for s in gp.UNSOLVED)
    starts, pos = [], 0
    for p in raw.split('%'):
        r = gp.idx_to_runes(gp.runes_to_idx(p))
        if r and U.startswith(r, pos):
            starts.append(pos); pos += len(r)
    assert pos == len(U), 'pages non alignées'
    return starts


def section_starts():
    out, pos = [], 0
    for s in gp.UNSOLVED:
        out.append(pos); pos += len(gp.unsolved_corpus()[s][1])
    return out


def unit_matrix(runes_by_sec, starts, kind):
    """Une ligne par unité (page ou section) : le flux de l'unité, indexé par la position de clé depuis son début.
    raw : runes ; inc_consume : incréments (doublon = -1) ; inc_skip : incréments, doublons retirés.
    Le premier incrément d'une section est inconnu (-1)."""
    flat, sec_first = [], set()
    for c in runes_by_sec:
        sec_first.add(len(flat)); flat += list(c)
    bounds = list(starts) + [len(flat)]
    rows = []
    for a, b in zip(bounds, bounds[1:]):
        row = []
        for i in range(a, b):
            if kind == 'raw':
                row.append(flat[i]); continue
            if i in sec_first:
                row.append(-1); continue
            d = (flat[i] - flat[i - 1]) % 29
            if d == 0:
                if kind == 'inc_consume':
                    row.append(-1)
                continue
            row.append(d - 1)
        rows.append(row)
    L = max(map(len, rows))
    M = np.full((len(rows), L), -1, np.int8)
    for i, r in enumerate(rows):
        M[i, :len(r)] = r
    return M


def restart_stat(M, p0, deltas=range(-3, 4)):
    """Toutes les unités recommencent la même clé : on compare l'unité A à la position t avec l'unité B à t + δ.
    Renvoie {δ: (z global, z max d'une paire, paire)}."""
    G = cp.asarray(M)
    nU, L = M.shape
    iu = cp.triu(cp.ones((nU, nU), dtype=bool), 1)
    q = p0 * (1 - p0); out = {}
    oh = [(G == x).astype(cp.float32) for x in range(29)]
    vv = (G >= 0).astype(cp.float32)
    for d in deltas:
        def A_(X):
            return X[:, :L - d] if d >= 0 else X[:, -d:]
        def B_(X):
            return X[:, d:] if d >= 0 else X[:, :L + d]
        V = A_(vv) @ B_(vv).T
        S = cp.zeros_like(V)
        for x in range(29):
            S += A_(oh[x]) @ B_(oh[x]).T
        msk = iu if d == 0 else ~cp.eye(nU, dtype=bool)
        Ss, Vs = float(S[msk].sum()), float(V[msk].sum())
        zp = cp.where(msk & (V >= 20), (S - V * p0) / cp.sqrt(cp.maximum(V, 1) * q), -99)
        k = int(zp.argmax())
        out[d] = ((Ss - Vs * p0) / np.sqrt(Vs * q), float(zp.max()), divmod(k, nU))
    return out


def restart_test(runes_by_sec, starts, nnull=1000, seed=7, kinds=('inc_skip', 'inc_consume', 'raw')):
    res = {}
    for kind in kinds:
        M = unit_matrix(runes_by_sec, starts, kind)
        v = M[M >= 0]; f = np.bincount(v, minlength=29) / len(v); p0 = float((f ** 2).sum())
        obs = restart_stat(M, p0)
        rng = np.random.default_rng(seed)
        nz, nzp = [], []
        msk = M >= 0
        for _ in range(nnull):
            Mn = M.copy(); vals = Mn[msk]; rng.shuffle(vals); Mn[msk] = vals
            o = restart_stat(Mn, p0)
            nz.append(max(x[0] for x in o.values())); nzp.append(max(x[1] for x in o.values()))
        g = max(x[0] for x in obs.values()); gp_ = max(x[1] for x in obs.values())
        res[kind] = dict(p0=p0, units=int(M.shape[0]),
                         z_par_delta={int(d): round(x[0], 2) for d, x in obs.items()},
                         z_global_max=round(g, 2), z_global_null_max=round(max(nz), 2),
                         p_global=round(gumbel_p(g, nz), 6),
                         z_paire_max=round(gp_, 2), z_paire_null_max=round(max(nzp), 2),
                         p_paire=round(gumbel_p(gp_, nzp), 6),
                         meilleure_paire={int(d): [round(x[1], 2), list(x[2])] for d, x in obs.items()})
    return res


# ---------------------------------------------------------------- contrôles
def controls(nrep=4, nnull=300):
    import lm, campaign4
    from campaign import list_books
    rng = np.random.default_rng(301)
    X = lm.training_indices()
    path = [p for c, p in list_books() if c == 'lot1'][7]
    key = np.asarray(campaign4.load(path)['gp'][1])
    rows = []
    nul = {}
    for form, stream in (('chain', 'inc_skip'), ('z29', 'raw')):
        secs, _, _ = synth(rng, X, key, 0, 'fwd', form)
        base = streams_from_sections(secs)[stream]
        nul[form] = null_runs(base, nnull, 11)
        for r in range(nrep):
            secs, _, _ = synth(rng, X, key, 0, 'fwd', form)
            res = scan(streams_from_sections(secs)[stream])
            fp, best, _ = family_p(res, nul[form])
            rows.append(dict(test='diag', form=form, mode='aucune', L=0, rep=r, p_famille=fp, case=best))
            print(rows[-1], flush=True)
        for mode in ('fwd', 'rev'):
            for L in (500, 1000, 1500, 2000, 3000):
                for r in range(nrep):
                    secs, i, j = synth(rng, X, key, L, mode, form)
                    res = scan(streams_from_sections(secs)[stream], keep=3)
                    fp, best, _ = family_p(res, nul[form])
                    top = res[mode]['top'][0]
                    want = (j - i) if mode == 'fwd' else (i + j + L - 1)
                    rows.append(dict(test='diag', form=form, mode=mode, L=L, rep=r, p_famille=fp, case=best,
                                     bonne_diagonale=bool(abs(top[2] - want) <= 10)))
                    print(rows[-1], flush=True)
    # clé périodique de période P (n'importe quel alphabet) : diagonale entière
    for P in (50, 500, 2000, 5000, 8000):
        secs, _, _ = synth(rng, X, np.tile(key[:P], 12956 // P + 3), 0, 'fwd', 'chain')
        res = scan(streams_from_sections(secs)['inc_skip'], keep=3)
        fp, best, _ = family_p(res, nul['chain'])
        rows.append(dict(test='periode', P=P, p_famille=fp, case=best)); print(rows[-1], flush=True)
    # la même clé recommence à chaque page (chaînée, σ τ quelconques), pour une fraction des pages
    starts = page_starts()
    lens = np.diff(starts + [12956])
    lp_lens = [len(gp.unsolved_corpus()[s][1]) for s in gp.UNSOLVED]
    for frac in (1.0, 0.3, 0.1, 0.0):
        sig = list(rng.permutation(28)) + [0]; tau = list(rng.permutation(29) % 28)
        o = int(rng.integers(0, len(key) - 400)); K = key[o:o + 400].tolist()
        p = X[rng.integers(0, len(X) - 13000):][:12956].tolist()
        c, pos = [], 0
        share = rng.random(len(lens)) < frac
        for L, sh in zip(lens, share):
            KK = K if sh else key[int(rng.integers(0, len(key) - 400)):][:400].tolist()
            c += chain_encrypt_skip(p[pos:pos + L], KK, sig, tau, c[-1] if c else 0)
            pos += L
        secs, q = [], 0
        for L in lp_lens:
            secs.append(c[q:q + L]); q += L
        rt = restart_test(secs, starts, nnull=200, kinds=('inc_skip',))['inc_skip']
        rows.append(dict(test='redemarrage_pages', part=frac, pages_partagees=int(share.sum()), p_global=rt['p_global'],
                         z=rt['z_global_max'], p_paire=rt['p_paire'])); print(rows[-1], flush=True)
    with open(os.path.join(OUT, 'depth_controls.json'), 'w', encoding='utf-8') as f:
        json.dump(rows, f, indent=1, ensure_ascii=False)


# ---------------------------------------------------------------- campagne
def main():
    if '--solved' in sys.argv:
        return solved()
    if '--controls' in sys.argv:
        return controls()
    nnull = int(sys.argv[sys.argv.index('--null') + 1]) if '--null' in sys.argv else 1000
    st = lp_streams()
    report = {'diagonales': {}, 'redemarrage': {}}
    for name, u in st.items():
        t0 = time.time()
        res = scan(u, keep=10)
        nulls = null_runs(u, nnull, 3301, p0=res['p0'])
        fp, best, ps = family_p(res, nulls)
        report['diagonales'][name] = dict(p_famille=fp, case=best, p_par_case={k: round(v, 5) for k, v in ps.items()},
                                         z_obs={'%s_%s' % k: round(val(res, *k), 2) for k in keys_of(res)},
                                         z_nul_max={'%s_%s' % k: round(max(val(x, *k) for x in nulls), 2) for k in keys_of(res)},
                                         top=res['fwd']['top'][:10] + res['rev']['top'][:10],
                                         secondes=round(time.time() - t0, 1))
        print(name, 'p_famille', fp, best, flush=True)
    corp = gp.unsolved_corpus(); secs = [corp[s][1] for s in gp.UNSOLVED]
    for unit, starts in (('pages', page_starts()), ('sections', section_starts())):
        report['redemarrage'][unit] = restart_test(secs, starts, nnull=nnull)
        print(unit, json.dumps({k: (v['p_global'], v['p_paire']) for k, v in report['redemarrage'][unit].items()}), flush=True)
    with open(os.path.join(OUT, 'depth_results.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
