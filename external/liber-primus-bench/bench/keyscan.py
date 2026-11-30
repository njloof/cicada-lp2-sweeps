# -*- coding: utf-8 -*-
"""GPU running-key scan, invariant to every letter bijection (keyed alphabets included).

Family tested (chain form, the only family matching the doublet fingerprint):
    c_i = c_{i-1} + 1 + ((sigma(p_i) + tau(k_j)) mod 28)  (mod 29)
with k = a natural-language text (transliterated to runes) read from offset o, and sigma, tau
ARBITRARY permutations (covers Gematria order, atbash, Beaufort sign, any keyword alphabet).
Non-chain form also available:  c_i = pi1(p_i) + pi2(k_j) mod 29   (keyed Vigenere/Beaufort).

Detector: for the correct offset, all positions sharing a key letter form a monoalphabetic
substitution of English, so the IoC of the cipher symbol *conditional on the key letter* jumps
from 1.0 (wrong offset) to about 1.7 (Runeglish). This needs no knowledge of sigma/tau.
Score = 28 * sum_{k,u} n_ku (n_ku - 1) / sum_k m_k (m_k - 1), reported as z vs a null.

Doublet (s=0) conventions:  'skip'    doublet passes through, key NOT consumed
                            'consume' doublet consumes a key letter (excluded from counts)
"""
import numpy as np
import cupy as cp
import gp

_KERNEL = cp.RawKernel(r'''
extern "C" __global__
void scan(const unsigned char* key, long long key_len,
          const int* kidx, const unsigned char* sym, int n, int nsym,
          long long off0, float* out)
{
    // one block per offset; histogram of (key letter, symbol) in shared memory
    __shared__ unsigned int h[29 * 29];
    __shared__ unsigned int m[29];
    long long off = off0 + blockIdx.x;
    for (int t = threadIdx.x; t < 29 * 29; t += blockDim.x) h[t] = 0;
    for (int t = threadIdx.x; t < 29; t += blockDim.x) m[t] = 0;
    __syncthreads();
    if (off + kidx[n - 1] < key_len) {
        for (int j = threadIdx.x; j < n; j += blockDim.x) {
            unsigned char k = key[off + kidx[j]];
            atomicAdd(&h[k * nsym + sym[j]], 1u);
            atomicAdd(&m[k], 1u);
        }
    }
    __syncthreads();
    if (threadIdx.x == 0) {
        double num = 0, den = 0;
        for (int t = 0; t < 29 * nsym; t++) num += (double)h[t] * (h[t] - 1.0);
        for (int t = 0; t < 29; t++) den += (double)m[t] * (m[t] - 1.0);
        out[blockIdx.x] = (off + kidx[n - 1] < key_len && den > 0) ? (float)(nsym * num / den) : 0.0f;
    }
}
''', 'scan')


def prepare(c, form='chain', doublets='skip'):
    """Return (kidx, sym, nsym) for ciphertext indices c."""
    c = list(c)
    if form == 'chain':
        kidx, sym, j = [], [], 0
        for i in range(1, len(c)):
            d = (c[i] - c[i - 1]) % 29
            if d == 0:
                if doublets == 'consume':
                    j += 1
                continue
            kidx.append(j); sym.append(d - 1); j += 1
        return np.array(kidx, np.int32), np.array(sym, np.uint8), 28
    else:
        return np.arange(len(c), dtype=np.int32), np.array(c, np.uint8), 29


def scan(key_gpu, c, form='chain', doublets='skip', batch=1 << 20, threads=128):
    """IoC-conditional score for every offset of key_gpu (cupy uint8 array). Returns cupy float32.
    Forme chaînée : noyau v2 (scores identiques, vérifié). Sinon : noyau de référence."""
    if form in ('chain', 'z29'):
        return scan_multi(key_gpu, prepare_multi([(c, doublets, form)]))[0]
    return scan_ref(key_gpu, c, form, doublets, batch, threads)


def scan_ref(key_gpu, c, form='chain', doublets='skip', batch=1 << 20, threads=128):
    """Noyau d'origine (référence)."""
    kidx, sym, nsym = prepare(c, form, doublets)
    kidx_g, sym_g = cp.asarray(kidx), cp.asarray(sym)
    n_off = int(key_gpu.size)
    out = cp.zeros(n_off, dtype=cp.float32)
    for o in range(0, n_off, batch):
        nb = min(batch, n_off - o)
        _KERNEL((nb,), (threads,), (key_gpu, np.int64(key_gpu.size), kidx_g, sym_g,
                                     np.int32(len(kidx)), np.int32(nsym), np.int64(o), out[o:o + nb]))
    return out


def chain_encrypt_perm(p, k, sigma, tau, c0, ea_repeat=True, doublets='skip'):
    """Encrypt for controls. EA -> doublet (s=0) when ea_repeat."""
    out, prev, j = [], c0, 0
    for x in p:
        if ea_repeat and x == 28:
            s = 0
            if doublets == 'consume':
                j += 1
        else:
            s = 1 + ((sigma[x] + tau[k[j]]) % 28); j += 1
        prev = (prev + s) % 29
        out.append(prev)
    return out


# ---------------------------------------------------------------- version optimisée (v2)
# Mêmes scores que _KERNEL (forme chaînée), mais :
#  - un warp (32 fils) par décalage au lieu d'un bloc : pas de __syncthreads, plus de décalages en vol ;
#  - histogramme 29 x 28 seul (les m_k sont recalculés en sommant les lignes, plus d'atomiques en double) ;
#  - réduction finale en entiers, parallèle sur 29 fils + shuffles (l'ancienne : 841 opérations
#    double précision faites par un seul fil, très lent sur une carte grand public) ;
#  - toutes les sections et conventions de doublon d'une clé dans un seul lancement (axe y de la grille).
_KERNEL2 = cp.RawKernel(r'''
extern "C" __global__
void scan2(const unsigned char* key, long long key_len,
           const int* kidx_all, const unsigned char* sym_all,
           const int* cfg_start, const int* cfg_n, const int* cfg_nsym,
           long long off0, long long n_off, float* out)
{
    extern __shared__ unsigned int sh[];
    const int lane = threadIdx.x & 31, warp = threadIdx.x >> 5, wpb = blockDim.x >> 5;
    const long long gw = (long long)blockIdx.x * wpb + warp;
    const int cfg = blockIdx.y;
    if (gw >= n_off) return;
    unsigned int* h = sh + warp * 841;
    const long long off = off0 + gw;
    const int st = cfg_start[cfg], n = cfg_n[cfg], ns = cfg_nsym[cfg];
    const int* kidx = kidx_all + st;
    const unsigned char* sym = sym_all + st;
    float res = 0.0f;
    if (off + kidx[n - 1] < key_len) {
        for (int t = lane; t < 29 * ns; t += 32) h[t] = 0;
        __syncwarp();
        const unsigned char* kp = key + off;
        for (int j = lane; j < n; j += 32)
            atomicAdd(&h[kp[kidx[j]] * ns + sym[j]], 1u);
        __syncwarp();
        unsigned long long num = 0, den = 0;
        if (lane < 29) {
            unsigned int m = 0;
            for (int u = 0; u < ns; u++) {
                unsigned int x = h[lane * ns + u];
                num += (unsigned long long)x * (x - 1u);
                m += x;
            }
            den = (unsigned long long)m * (m - 1u);
        }
        for (int s = 16; s > 0; s >>= 1) {
            num += __shfl_down_sync(0xffffffffu, num, s);
            den += __shfl_down_sync(0xffffffffu, den, s);
        }
        if (lane == 0 && den > 0) res = (float)((double)ns * (double)num / (double)den);
    }
    if (lane == 0) out[(long long)cfg * n_off + gw] = res;
}
''', 'scan2')

WARPS_PER_BLOCK = 8


def prepare_multi(cs):
    """cs = liste de (ciphertext, doublets[, forme[, pas]]). forme 'chain' (défaut) ou 'z29' ;
    pas s = clé décimée (une lettre sur s : key[o + s*j]). Renvoie les tableaux GPU concaténés."""
    ks, ss, st, nn, ns, p = [], [], [], [], [], 0
    for item in cs:
        c, dbl = item[0], item[1]
        form = item[2] if len(item) > 2 else 'chain'
        step = item[3] if len(item) > 3 else 1
        kidx, sym, nsym = prepare(c, form, dbl)
        ks.append(kidx * step); ss.append(sym); st.append(p); nn.append(len(kidx)); ns.append(nsym)
        p += len(kidx)
    kall, sall = np.concatenate(ks).astype(np.int64), np.concatenate(ss)
    assert kall.max() < (1 << 24)
    packed = ((kall << 8) | sall).astype(np.uint32)       # position de clé et symbole dans un seul entier (v3)
    return (cp.asarray(kall.astype(np.int32)), cp.asarray(sall),
            cp.asarray(np.array(st, np.int32)), cp.asarray(np.array(nn, np.int32)),
            cp.asarray(np.array(ns, np.int32)), len(cs), cp.asarray(packed))


# Noyau v3 (18/11) : même calcul que v2, résultats identiques au bit près, ~25 % plus rapide :
#  - position de clé et symbole lus en une seule fois (un entier : kidx << 8 | sym) ;
#  - lignes de l'histogramme espacées de 29 mots (impair) : plus de conflits de banques mémoire ;
#  - boucle déroulée, 4 warps par bloc.
_KERNEL3 = cp.RawKernel(r'''
extern "C" __global__
void scan3(const unsigned char* key, long long key_len, const unsigned int* pk_all,
           const int* cfg_start, const int* cfg_n, const int* cfg_nsym,
           long long off0, long long n_off, float* out)
{
    extern __shared__ unsigned int sh[];
    const int lane = threadIdx.x & 31, warp = threadIdx.x >> 5, wpb = blockDim.x >> 5;
    const long long gw = (long long)blockIdx.x * wpb + warp;
    const int cfg = blockIdx.y;
    if (gw >= n_off) return;
    unsigned int* h = sh + warp * 841;
    const long long off = off0 + gw;
    const int st = cfg_start[cfg], n = cfg_n[cfg], ns = cfg_nsym[cfg];
    const unsigned int* pk = pk_all + st;
    float res = 0.0f;
    if (off + (pk[n - 1] >> 8) < key_len) {
        for (int t = lane; t < 841; t += 32) h[t] = 0;
        __syncwarp();
        const unsigned char* kp = key + off;
        #pragma unroll 4
        for (int j = lane; j < n; j += 32) {
            const unsigned int v = pk[j];
            atomicAdd(&h[kp[v >> 8] * 29 + (v & 255u)], 1u);
        }
        __syncwarp();
        unsigned long long num = 0, den = 0;
        if (lane < 29) {
            unsigned int m = 0;
            for (int u = 0; u < ns; u++) {
                unsigned int x = h[lane * 29 + u];
                num += (unsigned long long)x * (x - 1u);
                m += x;
            }
            den = (unsigned long long)m * (m - 1u);
        }
        for (int s = 16; s > 0; s >>= 1) {
            num += __shfl_down_sync(0xffffffffu, num, s);
            den += __shfl_down_sync(0xffffffffu, den, s);
        }
        if (lane == 0 && den > 0) res = (float)((double)ns * (double)num / (double)den);
    }
    if (lane == 0) out[(long long)cfg * n_off + gw] = res;
}
''', 'scan3')


def scan_multi(key_gpu, prep, wpb=4):
    """Scores (n_cfg x n_offsets, cupy float32) pour toutes les configurations d'un coup (noyau v3)."""
    kidx, sym, st, nn, nsy, ncfg, pk = prep
    n_off = int(key_gpu.size)
    out = cp.zeros((ncfg, n_off), dtype=cp.float32)
    grid = ((n_off + wpb - 1) // wpb, ncfg)
    _KERNEL3(grid, (32 * wpb,), (key_gpu, np.int64(n_off), pk, st, nn, nsy,
                                 np.int64(0), np.int64(n_off), out), shared_mem=wpb * 841 * 4)
    return out


def scan_multi_v2(key_gpu, prep, wpb=None):
    """Ancien noyau v2, gardé comme référence."""
    wpb = wpb or WARPS_PER_BLOCK
    kidx, sym, st, nn, nsy, ncfg = prep[:6]
    n_off = int(key_gpu.size)
    out = cp.zeros((ncfg, n_off), dtype=cp.float32)
    grid = ((n_off + wpb - 1) // wpb, ncfg)
    _KERNEL2(grid, (32 * wpb,), (key_gpu, np.int64(key_gpu.size), kidx, sym, st, nn, nsy,
                                 np.int64(0), np.int64(n_off), out), shared_mem=wpb * 841 * 4)
    return out


_SUMSQ = cp.ReductionKernel('float32 x', 'float64 y', '(double)x * (double)x', 'a + b', 'y = a', '0', 'sumsq64')


def summarize(scores, k=5):
    """Par configuration : (n_offsets, mu, sd, top-k [(décalage, z)]), calculé sur le GPU.
    Les décalages invalides valent exactement 0 : ils ne comptent ni dans les sommes ni dans le top."""
    cnt = (scores > 0).sum(axis=1)
    n = cp.maximum(cnt, 1).astype(cp.float64)
    mu = scores.sum(axis=1, dtype=cp.float64) / n
    sd = cp.sqrt(cp.maximum(_SUMSQ(scores, axis=1) / n - mu * mu, 0))
    work = scores.copy()
    rows = cp.arange(scores.shape[0])
    tops, vals = [], []
    for _ in range(k):                      # k passes d'argmax au lieu d'un tri complet
        i = work.argmax(axis=1)
        tops.append(i); vals.append(work[rows, i])
        work[rows, i] = -1.0
    top, topv = cp.stack(tops, 1).get(), cp.stack(vals, 1).get()
    cnt, mu, sd = cnt.get(), mu.get(), sd.get()
    out = []
    for r in range(scores.shape[0]):
        out.append((int(cnt[r]), float(mu[r]), float(sd[r]),
                    [[int(o), round((float(v) - mu[r]) / sd[r], 2) if sd[r] > 0 else 0.0]
                     for o, v in zip(top[r], topv[r])]))
    return out


def scan_summarize(key_gpu, prep, k=5, max_cells=1 << 27, wpb=4):
    """summarize(scan_multi(...)), mais par paquets de décalages si la clé est très longue (pas de
    débordement de la mémoire GPU). Statistiques fusionnées exactement (sommes, top-k)."""
    kidx, sym, st, nn, nsy, ncfg, pk = prep
    n_tot = int(key_gpu.size)
    if ncfg * n_tot <= max_cells:
        return summarize(scan_multi(key_gpu, prep, wpb), k)
    nb_max = max(1, max_cells // ncfg)
    cnt = np.zeros(ncfg, np.int64); S = np.zeros(ncfg); Q = np.zeros(ncfg)
    cand = [[] for _ in range(ncfg)]
    rows = cp.arange(ncfg)
    for off0 in range(0, n_tot, nb_max):
        nb = min(nb_max, n_tot - off0)
        out = cp.zeros((ncfg, nb), dtype=cp.float32)
        _KERNEL3(((nb + wpb - 1) // wpb, ncfg), (32 * wpb,), (key_gpu, np.int64(n_tot), pk, st, nn, nsy,
                                                             np.int64(off0), np.int64(nb), out), shared_mem=wpb * 841 * 4)
        cnt += (out > 0).sum(axis=1).get()
        S += out.sum(axis=1, dtype=cp.float64).get()
        Q += _SUMSQ(out, axis=1).get()
        work = out.copy()
        for _ in range(k):
            i = work.argmax(axis=1); v = work[rows, i]
            for r, (ii, vv) in enumerate(zip(i.get(), v.get())):
                cand[r].append((float(vv), off0 + int(ii)))
            work[rows, i] = -1.0
        del out, work
    res = []
    for r in range(ncfg):
        n = max(cnt[r], 1); mu = S[r] / n; sd = float(np.sqrt(max(Q[r] / n - mu * mu, 0)))
        top = sorted(cand[r], key=lambda t: (-t[0], t[1]))[:k]
        res.append((int(cnt[r]), float(mu), sd,
                    [[o, round((v - mu) / sd, 2) if sd > 0 else 0.0] for v, o in top]))
    return res
