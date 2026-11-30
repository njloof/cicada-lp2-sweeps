# -*- coding: utf-8 -*-
"""Piste 4 : clés fabriquées par HACHAGE à partir des phrases de Cicada.

Graines (lues comme données) : les mots probables (cribs2.PHRASES), les phrases et mots des pages résolues, quelques
chaînes spéciales (3301, le hachage de la dernière page…), et les entiers 0..3301. Formes : telle quelle, MAJUSCULES,
minuscules, majuscules sans espaces.
Fonctions : md5, sha1, sha224, sha256, sha384, sha512, sha512_256, sha3_256, sha3_512, blake2b, blake2s, ripemd160
(+ shake_128 / shake_256 en sortie longue). Whirlpool n'est pas disponible ici (non testé).
Flux de clé (16 384 octets) : itéré sur les octets h(i+1) = H(h(i)) ; itéré sur l'hexadécimal ; compteur H(graine + "i").
Symboles : octet mod 29, octet mod 28, chiffres hexadécimaux (alphabet quelconque : IoC conditionnel).
Détecteur : celui de la campagne 7 (blocs de 300, glissement ±1), mais seulement pour une clé qui commence
au début du texte ou de la section : décalages 0..1023 (W). C'est l'usage naturel d'un flux haché.
Usage : python hashkeys.py [--controls]
"""
import os, sys, json, time, hashlib, itertools
import numpy as np
import cupy as cp
import gp, keyscan, blockscan

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'campaign')
LK = 16384                       # longueur d'un flux (symboles)
W = 1024                         # décalages testés par clé
BB = 300
HASHES = ['md5', 'sha1', 'sha224', 'sha256', 'sha384', 'sha512', 'sha512_256', 'sha3_256', 'sha3_512', 'blake2b',
          'blake2s', 'ripemd160']
XOF = ['shake_128', 'shake_256']
LPHASH = ('36367763ab73783c7af284446c59466b4cd653239a311cb7116d4618dee09a8425893dc7500b464fdaf1672d7bef5e891c'
          '6e2274568926a49fb4f45132c2a8b4')


# ---------------------------------------------------------------- graines et flux
def seeds():
    from cribs2 import PHRASES
    txt = set(PHRASES)
    for nm in ['0_koan_1', '0_loss_of_divinity', '0_warning', '0_welcome', '0_wisdom', 'jpg107-167', 'jpg229',
               'p56_an_end', 'p57_parable']:
        p = os.path.join(gp.PAGES, 'solved_%s.txt' % nm)
        if not os.path.exists(p):
            continue
        toks = gp.parse(open(p, encoding='utf-8').read())
        words, sent, cur = [], [], []
        for k, v in toks:
            if k == 'r':
                cur.append(v)
            else:
                if cur:
                    w = gp.idx_to_latin(cur); words.append(w); sent.append(w); cur = []
                if k == 'w' and v in '.#' and sent:
                    txt.add(' '.join(sent)); sent = []
        if cur:
            words.append(gp.idx_to_latin(cur)); sent.append(words[-1])
        if sent:
            txt.add(' '.join(sent))
        txt.update(words)
        txt.add(' '.join(words))
    txt.update(['3301', '1033', 'CICADA', 'CICADA 3301', 'CICADA3301', 'LIBER PRIMUS', 'LIBERPRIMUS', 'INSTAR',
                'INSTAR EMERGENCE', 'DIVINITY', 'FIRFUMFERENFE', 'CIRCUMFERENCE', 'PARABLE', 'KOAN', 'WELCOME', 'AN END',
                'PRIMES', 'TOTIENT', 'GEMATRIA PRIMUS', LPHASH, LPHASH.upper(), 'SELF RELIANCE', 'EMERSON', 'CROWLEY',
                'LIBER AL VEL LEGIS', 'THE BOOK OF THE LAW', 'MABINOGION', 'AGRIPPA', 'THE MAGNA CARTA'])
    out = set()
    for t in txt:
        t = t.strip()
        if not t:
            continue
        out.update([t, t.upper(), t.lower(), t.upper().replace(' ', '')])
    out = sorted(out)
    out += [str(i) for i in range(3302)]
    return list(dict.fromkeys(out))


def stream(seed, h, mode):
    s = seed.encode('utf-8')
    if h in XOF:
        return getattr(hashlib, h)(s).digest(LK)
    H = lambda b: hashlib.new(h, b).digest()
    buf, n = [], 0
    if mode == 'iter':
        x = H(s)
        while n < LK:
            buf.append(x); n += len(x); x = H(x)
    elif mode == 'hex':
        x = H(s)
        while n < LK:
            buf.append(x); n += len(x); x = H(x.hex().encode())
    else:
        i = 0
        while n < LK:
            x = H(s + str(i).encode()); buf.append(x); n += len(x); i += 1
    return b''.join(buf)[:LK]


def jobs():
    for sd in seeds():
        for h in HASHES:
            for mode in ('iter', 'hex', 'ctr'):
                yield sd, h, mode
        for h in XOF:
            yield sd, h, 'xof'


def derive(raw):
    b = np.frombuffer(raw, np.uint8)
    nib = np.empty(2 * len(b), np.uint8); nib[0::2] = b >> 4; nib[1::2] = b & 15
    return {'b29': (b % 29).astype(np.uint8), 'b28': (b % 28).astype(np.uint8), 'nib': nib[:LK]}


def _gen(batch):
    out = []
    for sd, h, mode in batch:
        for der, k in derive(stream(sd, h, mode)).items():
            out.append(('%s|%s|%s|%s' % (h, mode, der, sd), k))
    return out


# ---------------------------------------------------------------- noyau : clés en lots, décalages 0..W-1
_SRC = r'''
extern "C" __global__
void scanw(const unsigned char* key, long long stride, int w, int nkeys, const unsigned int* pk_all,
           const int* cfg_start, const int* cfg_n, const int* cfg_nsym, const int* cfg_base, float* out)
{
    extern __shared__ unsigned int sh[];
    const int lane = threadIdx.x & 31, warp = threadIdx.x >> 5, wpb = blockDim.x >> 5;
    const long long gw = (long long)blockIdx.x * wpb + warp;
    const int cfg = blockIdx.y;
    const long long n_off = (long long)nkeys * w;
    if (gw >= n_off) return;
    unsigned int* h = sh + warp * 841;
    const long long kk = gw / w;
    const long long off = kk * stride + cfg_base[cfg] + (gw % w);
    const long long seg_end = (kk + 1) * stride;
    const int st = cfg_start[cfg], n = cfg_n[cfg], ns = cfg_nsym[cfg];
    const unsigned int* pk = pk_all + st;
    float res = 0.0f;
    if (off + (pk[n - 1] >> 8) < seg_end) {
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
'''
_K = cp.RawKernel(_SRC, 'scanw')


class Scanner:
    """Prépare les blocs (comme blockscan.build) et note des lots de clés : pour chaque clé et chaque groupe
    (9 sections × 3 formes, 3 « tout »), le meilleur zT sur les décalages 0..W-1."""

    def __init__(self, secs):
        prep, groups, span = blockscan.build(secs, BB)
        self.pk, self.st, self.nn, self.nsy, self.ncfg, self.kf, self.kl = prep
        self.groups = groups
        # deux fenêtres : base 0 (sections) et base = décalage de la section (groupes « tout »)
        base_t = np.zeros(self.ncfg, np.int32)
        for name, ids in groups:
            if name.startswith('tout'):
                for i, sh in ids:
                    base_t[i] = sh
        self.base0 = cp.zeros(self.ncfg, cp.int32); self.baset = cp.asarray(base_t)

    def _z(self, key, nkeys, base):
        n_off = nkeys * W
        out = cp.zeros((self.ncfg, n_off), cp.float32)
        wpb = 4
        _K(((n_off + wpb - 1) // wpb, self.ncfg), (32 * wpb,), (key, np.int64(LK), np.int32(W), np.int32(nkeys), self.pk,
                                                               self.st, self.nn, self.nsy, base, out), shared_mem=wpb * 841 * 4)
        valid = out > 0
        cnt = cp.maximum(valid.sum(1, keepdims=True), 1)
        mu = out.sum(1, keepdims=True) / cnt
        sd = cp.sqrt(cp.maximum((out * out).sum(1, keepdims=True) / cnt - mu * mu, 1e-12))
        z = cp.where(valid, (out - mu) / sd, 0).reshape(self.ncfg, nkeys, W)
        return z, valid.reshape(self.ncfg, nkeys, W)

    def score(self, keys):
        nk = len(keys)
        key = cp.asarray(np.concatenate([np.ascontiguousarray(k[:LK]) for k in keys]))
        z0, v0 = self._z(key, nk, self.base0)
        zt, vt = self._z(key, nk, self.baset)
        res = {}
        for name, ids in self.groups:
            z, v = (zt, vt) if name.startswith('tout') else (z0, v0)
            Wd = z[ids[0][0]].copy(); ok = v[ids[0][0]] & v[ids[-1][0]]
            for i, _ in ids[1:]:
                M = Wd.copy()
                M[:, 1:] = cp.maximum(M[:, 1:], Wd[:, :-1]); M[:, :-1] = cp.maximum(M[:, :-1], Wd[:, 1:])
                Wd = z[i] + M
            n = ok.sum()
            mu = cp.where(ok, Wd, 0).sum() / cp.maximum(n, 1)
            sd = cp.sqrt(cp.maximum(cp.where(ok, Wd * Wd, 0).sum() / cp.maximum(n, 1) - mu * mu, 1e-12))
            T = cp.where(ok, (Wd - mu) / sd, -99)
            res[name] = (cp.asnumpy(T.max(1)), cp.asnumpy(T.argmax(1)))
        return res


def summarize(res, nk):
    """-> par clé : tout[forme] (z, décalage), somme[forme]."""
    forms = ['chain|skip', 'chain|consume', 'z29|skip']
    tout = {f: res['tout|' + f] for f in forms}
    somme = {f: sum(res['%s|%s' % (s, f)][0] for s in gp.UNSOLVED) for f in forms}
    return tout, somme


# ---------------------------------------------------------------- campagne
def main(nb=384):
    from multiprocessing import Pool
    t0 = time.time()
    corp = gp.unsolved_corpus(); secs = {s: corp[s][1] for s in gp.UNSOLVED}
    sc = Scanner(secs)
    J = list(jobs())
    logf = open(os.path.join(OUT, 'hashkeys.log'), 'a', encoding='utf-8')
    def log(msg):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
        print(line, flush=True); logf.write(line + '\n'); logf.flush()
    log('départ : %d graines, %d flux, %d clés (3 alphabets), décalages 0..%d' % (len(seeds()), len(J), 3 * len(J), W - 1))
    batches = [J[i:i + nb // 3] for i in range(0, len(J), nb // 3)]
    names, T, S = [], [], []
    with Pool(5) as pool:
        for bi, kl in enumerate(pool.imap(_gen, batches, chunksize=1)):
            nm = [n for n, _ in kl]; ks = [k for _, k in kl]
            tout, somme = summarize(sc.score(ks), len(ks))
            names += nm
            T.append(np.stack([tout[f][0] for f in tout], 1)); S.append(np.stack([somme[f] for f in somme], 1))
            if bi % 200 == 0:
                log('  %d / %d lots | %.0f s' % (bi, len(batches), time.time() - t0))
    T = np.concatenate(T); S = np.concatenate(S)
    forms = ['chain|skip', 'chain|consume', 'z29|skip']
    rep = dict(cles=len(names), tout={}, somme={})
    for j, f in enumerate(forms):
        o = np.argsort(-T[:, j])[:10]
        rep['tout'][f] = dict(max=float(T[o[0], j]), moyenne=float(T[:, j].mean()), ecart=float(T[:, j].std()),
                              top=[(float(T[i, j]), names[i]) for i in o])
        a = S[:, j]; o = np.argsort(-a)[:10]
        rep['somme'][f] = dict(max=float(a[o[0]]), moyenne=float(a.mean()), ecart=float(a.std()),
                               z_max=float((a[o[0]] - a.mean()) / a.std()), top=[(float(a[i]), names[i]) for i in o])
        log('%s : tout z max %.2f | somme max %.1f (moyenne %.1f ± %.1f, z = %.1f)' % (
            f, rep['tout'][f]['max'], rep['somme'][f]['max'], a.mean(), a.std(), rep['somme'][f]['z_max']))
    rep['duree_s'] = round(time.time() - t0, 1)
    json.dump(rep, open(os.path.join(OUT, 'hashkeys_results.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    log('fini en %.0f s' % (time.time() - t0))


def controls():
    """Faux Liber Primus (clair anglais, mêmes longueurs de sections) chiffré avec UN flux haché, avec ou sans
    interruptions, clé continue ou qui recommence à chaque section ; caché parmi 383 autres clés."""
    import lm
    rng = np.random.default_rng(44)
    X = lm.training_indices()
    lens = {s: len(gp.unsolved_corpus()[s][1]) for s in gp.UNSOLVED}
    J = list(itertools.islice(jobs(), 0, 200000, 97))
    rows = []
    for r, (rate, mode) in enumerate([(0, 'continu'), (0, 'section'), (1 / 600, 'continu'), (1 / 600, 'section'),
                                       (1 / 300, 'continu'), (1 / 300, 'section')]):
        kl = _gen(J[r * 128:(r + 1) * 128])
        ti = int(rng.integers(len(kl))); key = kl[ti][1]
        sig = list(rng.permutation(28)) + [0]; tau = list(rng.permutation(29) % 28)
        off = int(rng.integers(0, 600)); secs = {}; pos = off
        for s, L in lens.items():
            p = X[rng.integers(0, len(X) - L):][:L].tolist()
            o = pos if mode == 'continu' else off
            c, _ = blockscan.chain_encrypt_slips(p, key[o:].tolist() + [0] * 2000, sig, tau, int(rng.integers(29)), rate, rng)
            secs[s] = c; pos += L - sum(x == 28 for x in p)
        sc = Scanner(secs)
        tout, somme = summarize(sc.score([k for _, k in kl]), len(kl))
        f = 'chain|skip'
        val = tout[f][0] if mode == 'continu' else somme[f]
        rank = int((val > val[ti]).sum())
        rows.append(dict(taux=rate, mode=mode, rang=rank, vraie=round(float(val[ti]), 2),
                         max_autres=round(float(np.max(np.delete(val, ti))), 2)))
        print(rows[-1], flush=True)
    json.dump(rows, open(os.path.join(OUT, 'hashkeys_controls.json'), 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    controls() if '--controls' in sys.argv else main()
