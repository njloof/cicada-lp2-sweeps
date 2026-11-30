# -*- coding: utf-8 -*-
"""Idée 2A : clé = suite de nombres, alphabet de la famille Gematria, AVEC interruptions de clé.

Les pages résolues à clé (DIVINITY, FIRFUMFERENFE, totient des premiers) ont toutes des interruptions : par
endroits la clé n'avance pas. Les tests précédents supposaient qu'il n'y en avait aucune.
Ici, pour chaque suite (seqlib : 38 suites), chaque décalage de départ (0 … NOFF-1), chaque variante
(a, b = ±1, tout s ; z29, chaînée « doublons sautés », chaînée « doublons consommés ») et chaque orthographe
du clair, un calcul de Viterbi trouve le MEILLEUR placement des interruptions (la clé peut caler ou sauter d'un
cran, jusqu'à ±D crans de dérive) sur les N premiers symboles de chaque section.
Score : fréquences des lettres de l'anglais (log10), pénalité PEN par interruption.
Les meilleurs candidats sont ensuite déchiffrés sur toute la section et notés en quadrigrammes.

Noyau CUDA : un fil par (décalage, variante) ; l'état de Viterbi (modèles × dérives) tient dans les registres.
Usage : python seqslip.py [--controls] [--noff 16384]
"""
import os, sys, re, json, time
import numpy as np
import cupy as cp
import gp, spell, seqlib
from autokey import increments

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'campaign')
MODELS = ('R', 'L', 'T', 'A')
NM = len(MODELS)
D = 4                             # dérive maximale de la clé (crans) sur le préfixe
NS = 2 * D + 1
NPRE = 256                        # symboles du préfixe
PEN = 2.0                         # coût d'une interruption (log10)
FLOOR = -3.5
CHUNK = 65536

_SRC = r'''
#define NM %(NM)d
#define NS %(NS)d
#define DD %(D)d
extern "C" __global__
void slip(const signed char* x, int n, const unsigned char* key, int M, const float* lu,
          int nvar, long long ntot, float pen, float* out)
{
    long long g = (long long)blockIdx.x * blockDim.x + threadIdx.x;
    if (g >= ntot) return;
    int var = (int)(g %% nvar); long long o = g / nvar;
    int s = var %% M, ab = var / M;
    int a = (ab >> 1) ? -1 : 1, b = (ab & 1) ? -1 : 1;
    float V[NM][NS], W[NM][NS];
    for (int m = 0; m < NM; m++) for (int d = 0; d < NS; d++) V[m][d] = (d == DD) ? 0.f : -1e9f;
    const unsigned char* kp = key + o;            // key est precede de DD cases : kp[i + d] = cle a l'indice o + i + (d - DD)
    for (int i = 0; i < n; i++) {
        int xi = x[i];
        for (int d = 0; d < NS; d++) {
            int p = -1;
            if (xi >= 0) {
                int t = xi - b * (int)kp[i + d] - s;
                t %%= M; if (t < 0) t += M;
                p = (a == 1) ? t : (t ? M - t : 0);
            }
            for (int m = 0; m < NM; m++) {
                float best = V[m][d];
                if (d > 0)      { float y = V[m][d - 1] - pen; if (y > best) best = y; }
                if (d < NS - 1) { float y = V[m][d + 1] - pen; if (y > best) best = y; }
                W[m][d] = best + (p >= 0 ? lu[m * 29 + p] : 0.f);
            }
        }
        for (int m = 0; m < NM; m++) for (int d = 0; d < NS; d++) V[m][d] = W[m][d];
    }
    for (int m = 0; m < NM; m++) {
        float best = V[m][0];
        for (int d = 1; d < NS; d++) if (V[m][d] > best) best = V[m][d];
        out[g * NM + m] = best;
    }
}
''' % dict(NM=NM, NS=NS, D=D)
_K = cp.RawKernel(_SRC, 'slip')

_LU = None


def lu_tables():
    global _LU
    if _LU is None:
        _LU = np.stack([np.maximum(spell.tables(m)[1], FLOOR) for m in MODELS]).astype(np.float32)
    return _LU


def streams(c):
    """z29 : runes ; chain_skip : incréments sans les doublons ; chain_cons : incréments, doublon = -1 (consomme la clé)."""
    u = increments(c)[1:]
    return {'z29': (np.asarray(c, np.int8), 29),
            'chain_skip': (u[u >= 0].astype(np.int8), 28),
            'chain_cons': (u.astype(np.int8), 28)}


def scan(x, M, key_mod, noff, pen=PEN):
    """Scores (noff, nvar, NM) pour le préfixe x et la clé key_mod (uint8, déjà réduite mod M)."""
    nvar = 4 * M
    n = len(x)
    assert len(key_mod) >= noff + n + D + 1
    kg = cp.asarray(np.concatenate([np.zeros(D, np.uint8), key_mod[:noff + n + D + 1]]))   # D cases avant : dérive négative
    ntot = noff * nvar
    out = cp.empty(ntot * NM, cp.float32)
    _K(((ntot + 127) // 128,), (128,), (cp.asarray(x), np.int32(n), kg, np.int32(M), cp.asarray(lu_tables()),
                                        np.int32(nvar), np.int64(ntot), np.float32(pen), out))
    return out.reshape(noff, nvar, NM)


def viterbi_full(x, M, key_mod, o, var, model, Dmax=12, pen=PEN):
    """Déchiffrement complet d'une section avec le meilleur placement des interruptions (CPU). Renvoie (clair, nb d'interruptions)."""
    lu = np.maximum(spell.tables(model)[1], FLOOR)
    s = var % M; ab = var // M; a = -1 if ab >> 1 else 1; b = -1 if ab & 1 else 1
    n = len(x); ns = 2 * Dmax + 1
    x = np.asarray(x, np.int64)
    idx = o + np.arange(n)[:, None] + (np.arange(ns) - Dmax)[None, :]
    ok = (idx >= 0) & (idx < len(key_mod))
    k = key_mod[np.clip(idx, 0, len(key_mod) - 1)].astype(np.int64)
    t = (x[:, None] - b * k - s) % M
    P = np.where(a == 1, t, (M - t) % M)
    E = np.where(x[:, None] >= 0, lu[P], 0.0); E[~ok] = -50
    V = np.full(ns, -1e9); V[Dmax] = 0
    back = np.zeros((n, ns), np.int8)
    for i in range(n):
        c = np.stack([V, np.concatenate([[-1e9], V[:-1]]) - pen, np.concatenate([V[1:], [-1e9]]) - pen])
        j = c.argmax(axis=0); back[i] = j
        V = c[j, np.arange(ns)] + E[i]
    d = int(V.argmax()); path = []
    for i in range(n - 1, -1, -1):
        path.append(d); j = back[i, d]
        d = d - 1 if j == 1 else d + 1 if j == 2 else d
    path = path[::-1]
    plain = [int(P[i, path[i]]) for i in range(n) if x[i] >= 0]
    return plain, int(sum(path[i] != path[i - 1] for i in range(1, n)))


def run(units, seqs, noff, topk=48, log=print):
    """units : dict nom -> runes. Renvoie la liste des candidats (z le plus fort par lancement)."""
    cands = []
    t0 = time.time(); nl = 0
    for sname, sv in seqs.items():
        kmod = {M: (sv.astype(np.int64) % M).astype(np.uint8) for M in (29, 28)}
        for unit, c in units.items():
            for form, (x, M) in streams(c).items():
                xp = x[:NPRE]
                for o0 in range(0, noff, CHUNK):
                    nb = min(CHUNK, noff - o0)
                    sc = scan(xp, M, kmod[M][o0:], nb)
                    mu = sc.mean(axis=(0, 1)); sd = sc.std(axis=(0, 1))
                    z = (sc - mu) / sd
                    flat = z.reshape(-1)
                    top = cp.argpartition(flat, flat.size - topk)[-topk:]
                    tv = cp.asnumpy(flat[top]); top = cp.asnumpy(top)
                    for f, v in zip(top, tv):
                        o, r = divmod(int(f), 4 * M * NM); var, m = divmod(r, NM)
                        cands.append((float(v), sname, unit, form, o0 + o, var, MODELS[m]))
                    del sc, z, flat
                nl += 1
        log('%-26s fait | %d lancements, %.0f s' % (sname, nl, time.time() - t0))
    return cands


def verify(units, seqs, cands, nbest=200):
    """Déchiffre toute la section pour les meilleurs candidats ; quadrigrammes du clair obtenu."""
    out = []
    for v, sname, unit, form, o, var, model in sorted(cands, key=lambda t: -t[0])[:nbest]:
        x, M = streams(units[unit])[form]
        km = (seqs[sname].astype(np.int64) % M).astype(np.uint8)
        plain, nint = viterbi_full(x, M, km, o, var, model)
        out.append(dict(z=round(v, 2), suite=sname, section=unit, forme=form, decalage=o, var=var, modele=model,
                        quad=round(spell.quad(plain, model), 3), interruptions=nint, debut=spell.letters(plain[:50], model)))
    return out


def encrypt(p, key_mod, o, form, var, rng, rate=0.02):
    """Contrôle : clé = suite à partir de o, avec des interruptions (la clé cale ou saute) au taux `rate`."""
    M = 29 if form == 'z29' else 28
    s = var % M; ab = var // M; a = -1 if ab >> 1 else 1; b = -1 if ab & 1 else 1
    c = [int(rng.integers(29))] if form != 'z29' else []
    j = o; nint = 0
    for i, xx in enumerate(p):
        if i > 5 and rng.random() < rate:
            j += int(rng.choice([-1, 1])); nint += 1
        if form == 'z29':
            c.append(int((a * xx + b * int(key_mod[j]) + s) % 29)); j += 1
        else:
            if rng.random() < 0.0066:                       # doublon
                c.append(c[-1])
                if form == 'chain_cons':
                    j += 1
                continue
            c.append((c[-1] + 1 + (a * (xx % 28) + b * int(key_mod[j]) + s) % 28) % 29); j += 1
    return c, nint


def controls(noff=4096):
    rng = np.random.default_rng(12)
    S = seqlib.sequences(); names = list(S)
    rows = []
    for t in range(12):
        model = MODELS[t % 4]; form = ('z29', 'chain_skip', 'chain_cons')[t % 3 if t < 6 else (t + 1) % 3]
        rate = (0.0, 0.01, 0.02, 0.04)[t % 4]
        nm = names[int(rng.integers(len(names)))]
        M = 29 if form == 'z29' else 28
        km = (S[nm].astype(np.int64) % M).astype(np.uint8)
        o = int(rng.integers(0, noff)); var = int(rng.integers(0, 4 * M))
        X = spell.tables(model)[0]; L = 1145
        p = X[rng.integers(0, len(X) - L):][:L].tolist()
        if form != 'z29':
            p = [v % 28 for v in p]
        c, nint = encrypt(p, km, o, form, var, rng, rate)
        cands = run({'ctl': c}, {nm: S[nm]}, noff, log=lambda *a: None)
        cands = [x for x in cands if x[3] == form]
        ver = verify({'ctl': c}, S, cands, nbest=5)
        best = max(ver, key=lambda r: r['quad'])
        rows.append(dict(modele=model, forme=form, suite=nm, taux=rate, interruptions=nint, decalage=o, var=var,
                         z=best['z'], decalage_trouve=best['decalage'], var_trouvee=best['var'], quad=best['quad'],
                         interruptions_trouvees=best['interruptions'], debut=best['debut'][:40], vrai=spell.letters(p[:40], model)))
        print(rows[-1], flush=True)
    # nul : chiffré au hasard, toutes les suites
    c = list(rng.integers(0, 29, 1145))
    cands = run({'nul': c}, {k: S[k] for k in names[:6]}, noff, log=lambda *a: None)
    ver = verify({'nul': c}, S, cands, nbest=30)
    rows.append(dict(test='nul', z_max=max(r['z'] for r in ver), quad_max=max(r['quad'] for r in ver)))
    print(rows[-1], flush=True)
    json.dump(rows, open(os.path.join(OUT, 'seqslip_controls.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)


def main():
    if '--controls' in sys.argv:
        return controls()
    noff = int(sys.argv[sys.argv.index('--noff') + 1]) if '--noff' in sys.argv else 1_000_000
    corp = gp.unsolved_corpus(); units = {s: corp[s][1] for s in gp.UNSOLVED}
    S = seqlib.sequences(noff + 4096)
    only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None   # une seule suite (relance ciblée)
    if only:
        S = {only: S[only]}
    resf = 'seqslip_results%s.json' % ('_' + re.sub(r'\W', '_', only) if only else '')
    logf = open(os.path.join(OUT, 'seqslip.log'), 'a', encoding='utf-8')

    def log(msg):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
        print(line, flush=True); logf.write(line + '\n'); logf.flush()
    log('départ : %d suites, %d décalages, préfixe %d, dérive ±%d' % (len(S), noff, NPRE, D))
    cands = run(units, S, noff, log=log)
    ver = verify(units, S, cands, nbest=20000)
    ver.sort(key=lambda r: -r['quad'])
    json.dump(dict(noff=noff, n_candidats=len(cands), z_max=max(c[0] for c in cands), verifies=ver),
              open(os.path.join(OUT, resf), 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)
    log('fini : z max %.2f | meilleur quad %.3f (anglais ≈ -0.8, hasard ≈ -1.5)' % (max(c[0] for c in cands), ver[0]['quad']))
    for r in ver[:5]:
        log(str(r))


if __name__ == '__main__':
    main()
