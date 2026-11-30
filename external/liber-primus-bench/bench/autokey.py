# -*- coding: utf-8 -*-
"""Piste 2 : le message se chiffre lui-même (autoclé).

2a. Autoclé sur le CHIFFRÉ, alphabets quelconques :
      clé de la rune i = une rune déjà chiffrée, d positions plus tôt (c_{i-d}) ou son incrément (u_{i-d}).
      chaînée : u_i = σ(p_i) + τ(clé_i) mod 28 ;  z29 : c_i = π1(p_i) + π2(clé_i) mod 29.
    Détecteur : le même que les campagnes (IoC conditionnel à la clé), qui ne dépend pas de σ, τ, π1, π2.
    Toutes les distances d = 1 … 2000, chaque section seule (la clé recommence) et le texte entier.

2b. Autoclé sur le CLAIR (clé = lettre claire d positions plus tôt), alphabets de la famille Gematria :
      z29     : c_i = a·p_i + b·p_{i-d} + s (mod 29)
      chaînée : u_i = a·p_i + b·(p_{i-d} mod 28) + s (mod 28), EA -> doublon (comme dans le banc)
    a, b = ±1 (Vigenère, Beaufort, Vigenère inverse, atbash), s = tout décalage, d = 1 … D.
    L'amorce (les d premières lettres de clé) est inconnue, mais elle se découpe : les positions r, r+d, r+2d…
    ne dépendent que de la première lettre de leur classe. On essaie donc les 29 valeurs pour CHAQUE classe :
    c'est exhaustif sur toutes les amorces (29^d), sans en sauter aucune.
    Score : fréquences de l'anglais (unigrammes) par classe, puis texte entier rescoré en quadrigrammes.

Calcul sur GPU (cupy, noyau CUDA dédié pour 2b).
Usage : python autokey.py [--controls]
"""
import os, sys, json, time
import numpy as np
import cupy as cp
import gp, lm, keyscan

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'campaign')
SECS = gp.UNSOLVED


def increments(c):
    """u_i (rune i) = c_i - c_{i-1} - 1 mod 29 dans 0..27, -1 pour un doublon ; u_0 = -2 (inconnu)."""
    u = [-2]
    for i in range(1, len(c)):
        d = (c[i] - c[i - 1]) % 29
        u.append(-1 if d == 0 else d - 1)
    return np.array(u, np.int16)


# ================================================================ 2a : autoclé sur le chiffré (IoC conditionnel)
def cond_ioc_all_d(sym, key, nsym, dmax):
    """sym, key : np.int16 de même longueur (-1/-2 = invalide). Pour chaque d, score = nsym·Σ n_ku(n_ku-1) / Σ m_k(m_k-1)
    avec u = sym_i et k = key_{i-d}. Renvoie np.float64 (dmax+1,) (indice 0 inutilisé)."""
    s = cp.asarray(sym.astype(np.int32)); k = cp.asarray(key.astype(np.int32))
    n = len(sym)
    out = np.zeros(dmax + 1)
    ds = np.arange(1, min(dmax, n - 2) + 1)
    B = 256
    for i in range(0, len(ds), B):
        db = cp.asarray(ds[i:i + B])[:, None]
        t = cp.arange(n, dtype=cp.int32)[None, :]
        kk = cp.where(t - db >= 0, k[cp.clip(t - db, 0, n - 1)], -1)
        ss = cp.broadcast_to(s[None, :], kk.shape)
        ok = (kk >= 0) & (ss >= 0)
        code = cp.where(ok, kk * nsym + ss, 29 * nsym)
        rows = cp.arange(len(db), dtype=cp.int32)[:, None] * (29 * nsym + 1)
        h = cp.bincount((code + rows).ravel(), minlength=len(db) * (29 * nsym + 1)).reshape(len(db), -1)[:, :29 * nsym]
        h = h.reshape(len(db), 29, nsym).astype(cp.float64)
        num = (h * (h - 1)).sum(axis=(1, 2)); m = h.sum(axis=2); den = (m * (m - 1)).sum(axis=1)
        out[ds[i:i + B]] = cp.asnumpy(cp.where(den > 0, nsym * num / cp.maximum(den, 1), 0))
    return out


def variants_2a(c):
    c = np.array(c, np.int16); u = increments(c)
    usk = u[u >= 0]                                   # doublons retirés (la clé n'avance pas)
    return {'chain_u|cle=c': (u, c, 28), 'chain_u|cle=u': (u, u, 28),
            'z29_c|cle=c': (c, c, 29), 'z29_c|cle=u': (c, u, 29),
            'chain_skip|cle=u': (usk, usk, 28)}


def run_2a(secs_by_name, dmax=2000, nnull=100, seed=5):
    """Pour chaque unité et variante : score par d, z par rapport au nul (même flux, mélangé)."""
    rng = np.random.default_rng(seed)
    res = {}
    for unit, c in secs_by_name.items():
        for vname, (sym, key, nsym) in variants_2a(c).items():
            D = min(dmax, len(sym) - 30)
            obs = cond_ioc_all_d(sym, key, nsym, D)[1:D + 1]
            # nul : on mélange le flux AVANT de fabriquer sym/key (casse tout lien) — ici on mélange sym seul
            nmax, allv = [], []
            for _ in range(nnull):
                sp = sym.copy(); v = sp >= 0; x = sp[v]; rng.shuffle(x); sp[v] = x
                nv = cond_ioc_all_d(sp, key, nsym, D)[1:D + 1]
                allv.append(nv); nmax.append(None)
            allv = np.array(allv)
            mu, sd = allv.mean(axis=0), allv.std(axis=0) + 1e-12
            z = (obs - mu) / sd
            zn = ((allv - mu) / sd).max(axis=1)
            j = int(z.argmax())
            res['%s|%s' % (unit, vname)] = dict(n=int((sym >= 0).sum()), d_best=j + 1, z_max=round(float(z[j]), 2),
                                                 score=round(float(obs[j]), 4), z_null_max=round(float(zn.max()), 2),
                                                 p=round(gumbel(float(z[j]), zn), 6),
                                                 top5=[(int(i + 1), round(float(z[i]), 2)) for i in np.argsort(-z)[:5]])
    return res


def gumbel(x, null):
    m, s = float(np.mean(null)), float(np.std(null)) + 1e-9
    beta = s * np.sqrt(6) / np.pi; mu = m - 0.5772 * beta
    return float(-np.expm1(-np.exp(-(x - mu) / beta)))


# ================================================================ 2b : autoclé sur le clair, amorce exhaustive
_PAK = cp.RawKernel(r'''
extern "C" __global__
void pak(const short* c, int n, int form, const float* lu, const int* dl, int nd, int dmax, float* out)
{
    // blockIdx.x = variante (a, b, s) ; blockIdx.y = indice de d ; fils : (classe r, valeur v)
    int var = blockIdx.x, di = blockIdx.y;
    int M = form ? 28 : 29;
    int s = var % M, ab = var / M;
    int a = (ab >> 1) ? -1 : 1, b = (ab & 1) ? -1 : 1;
    int d = dl[di];
    for (int it = threadIdx.x; it < d * 29; it += blockDim.x) {
        int r = it / 29, v = it % 29;
        float sc = 0.f;
        int p = v;                               // premiere lettre de la classe : libre
        bool okv = true;
        if (form) {
            if (c[r] == -1) p = 28;              // doublon to EA
            else if (c[r] == -2) { }             // increment inconnu (debut de section) : lettre libre
            else if (v == 28) okv = false;       // EA impossible hors doublon
        }
        if (okv) {
            sc = lu[p];
            for (int i = r + d; i < n; i += d) {
                int q;
                if (form) {
                    int ui = c[i];
                    if (ui == -1) q = 28;
                    else {
                        int x = ui - b * (p % 28) - s;            // a*q = u - b*tau(p) - s (mod 28)
                        x %= 28; if (x < 0) x += 28;
                        q = (a == 1) ? x : (28 - x) % 28;
                    }
                } else {
                    int x = c[i] - b * p - s;
                    x %= 29; if (x < 0) x += 29;
                    q = (a == 1) ? x : (29 - x) % 29;
                }
                sc += lu[q];
                p = q;
            }
        } else sc = -1e30f;
        out[(((long long)var * nd + di) * dmax + r) * 29 + v] = sc;
    }
}
''', 'pak')


def unigram_logp():
    x = lm.training_indices()
    f = np.bincount(x, minlength=29).astype(np.float64) + 1
    return np.log10(f / f.sum()).astype(np.float32)


LU = None


def pak_scores(c_stream, form, dlist):
    """Renvoie best[var, di] = Σ_r max_v score(r, v) / n  et argv[var, di, r]."""
    global LU
    if LU is None:
        LU = unigram_logp()
    M = 28 if form else 29
    nvar = 4 * M
    dmax = int(max(dlist)); nd = len(dlist)
    cg = cp.asarray(np.asarray(c_stream, np.int16)); lu = cp.asarray(LU); dl = cp.asarray(np.array(dlist, np.int32))
    out = cp.full(nvar * nd * dmax * 29, -1e30, cp.float32)
    _PAK((nvar, nd), (256,), (cg, np.int32(len(c_stream)), np.int32(form), lu, dl, np.int32(nd), np.int32(dmax), out))
    out = out.reshape(nvar, nd, dmax, 29)
    mx = out.max(axis=3)
    dmask = cp.asarray((np.arange(dmax)[None, :] < np.array(dlist)[:, None]).astype(np.float32))
    best = (cp.where(dmask[None] > 0, mx, 0)).sum(axis=2) / len(c_stream)
    return cp.asnumpy(best), cp.asnumpy(out.argmax(axis=3))


def decrypt_pak(c_stream, form, var, d, vals):
    M = 28 if form else 29
    s = var % M; ab = var // M; a = -1 if ab >> 1 else 1; b = -1 if ab & 1 else 1
    n = len(c_stream); p = [0] * n
    for i in range(n):
        if i < d:
            p[i] = 28 if (form and c_stream[i] == -1) else int(vals[i])
            continue
        prev = p[i - d]
        if form:
            if c_stream[i] == -1:
                p[i] = 28; continue
            x = (c_stream[i] - b * (prev % 28) - s) % 28
            p[i] = x if a == 1 else (28 - x) % 28
        else:
            x = (c_stream[i] - b * prev - s) % 29
            p[i] = x if a == 1 else (29 - x) % 29
    return p


def climb(c_stream, form, var, d, vals, sc, passes=3):
    """Ascension en quadrigrammes : pour chaque classe, on garde la valeur qui maximise le score du texte entier."""
    vals = list(vals)
    best = sc.score(decrypt_pak(c_stream, form, var, d, vals))
    for _ in range(passes):
        improved = False
        for r in range(d):
            for v in range(29):
                if v == vals[r]:
                    continue
                old = vals[r]; vals[r] = v
                s_ = sc.score(decrypt_pak(c_stream, form, var, d, vals))
                if s_ > best:
                    best = s_; improved = True
                else:
                    vals[r] = old
        if not improved:
            break
    return best, vals


def stream_2b(c, form):
    return list(increments(c)) if form else list(c)


def run_2b(secs_by_name, nnull=30, seed=9, topk=8):
    rng = np.random.default_rng(seed)
    sc = lm.Scorer(4)
    res = {}
    for unit, c in secs_by_name.items():
        for form in (0, 1):
            st = stream_2b(c, form)
            n = len(st)
            dlist = list(range(1, max(2, min(100, n // 15)) + 1))
            best, argv = pak_scores(st, form, dlist)
            # nul : même flux mélangé (même longueur, mêmes fréquences)
            nb = []
            for _ in range(nnull):
                sp = list(st); rng.shuffle(sp)
                b_, _ = pak_scores(sp, form, dlist)
                nb.append(b_)
            nb = np.array(nb)                                  # (nnull, var, d)
            mu = nb.mean(axis=(0, 1)); sd = nb.std(axis=(0, 1)) + 1e-9    # par d
            z = (best - mu[None]) / sd[None]
            znull = ((nb - mu[None, None]) / sd[None, None]).max(axis=(1, 2))
            flat = np.argsort(-z.ravel())[:topk]
            cands = []
            for f in flat:
                var, di = divmod(int(f), len(dlist))
                d = dlist[di]
                q, vals = climb(st, form, var, d, argv[var, di, :d], sc)
                p = decrypt_pak(st, form, var, d, vals)
                cands.append(dict(var=var, d=d, z=round(float(z[var, di]), 2), quad=round(q, 3),
                                  debut=gp.idx_to_latin(p[:60])))
            res['%s|%s' % (unit, 'chain' if form else 'z29')] = dict(
                n=n, z_max=round(float(z.max()), 2), z_null_max=round(float(znull.max()), 2),
                p=round(gumbel(float(z.max()), znull), 6), candidats=cands)
            print(unit, 'chain' if form else 'z29', 'z_max', round(float(z.max()), 2), 'nul max', round(float(znull.max()), 2),
                  'meilleur quad', max(x['quad'] for x in cands), flush=True)
    return res


# ================================================================ contrôles
def controls():
    rng = np.random.default_rng(2026)
    X = lm.training_indices()
    sc = lm.Scorer(4)
    rows = []
    print('quadrigrammes : anglais', round(sc.score(X[:3000]), 3), '| hasard', round(sc.score(rng.integers(0, 29, 3000)), 3))
    # 2a : autoclé sur le chiffré, σ τ (ou π1 π2) au hasard
    for L in (308, 729, 1729):
        for form in ('chain', 'z29'):
            for kind in ('c', 'u'):
                d = int(rng.integers(1, 300))
                p = X[rng.integers(0, len(X) - L):][:L].tolist()
                c = auto_c_encrypt(p, d, form, kind, rng)
                r = run_2a({'ctl': c}, dmax=min(2000, L - 40), nnull=30)
                want = ('chain_u' if form == 'chain' else 'z29_c') + '|cle=' + kind
                rr = r['ctl|' + want]
                rows.append(dict(test='2a', L=L, form=form, cle=kind, d=d, trouve=rr['d_best'] == d, z=rr['z_max'],
                                 z_nul=rr['z_null_max'], p=rr['p']))
                print(rows[-1], flush=True)
    # 2a nul : chiffré au hasard
    for L in (729, 1729):
        c = list(rng.integers(0, 29, L))
        r = run_2a({'nul': c}, dmax=min(2000, L - 40), nnull=30)
        rows.append(dict(test='2a_nul', L=L, p_min=min(v['p'] for v in r.values()))); print(rows[-1], flush=True)
    # 2b : autoclé sur le clair, famille Gematria
    for L in (308, 729, 1729):
        for form in (0, 1):
            d = int(rng.integers(1, min(100, L // 15)))
            M = 28 if form else 29
            var = int(rng.integers(0, 4 * M))
            p = X[rng.integers(0, len(X) - L):][:L].tolist()
            if form:
                p = [x for x in p]
            primer = list(rng.integers(0, 28, d))
            c = auto_p_encrypt(p, d, form, var, primer, int(rng.integers(29)))
            r = run_2b({'ctl': c}, nnull=10, topk=3)['ctl|' + ('chain' if form else 'z29')]
            top = r['candidats'][0]
            # le clair retrouvé (hors amorce) est-il le bon ?
            rows.append(dict(test='2b', L=L, form=form, d=d, var=var, d_trouve=top['d'], var_trouve=top['var'],
                             z=r['z_max'], z_nul=r['z_null_max'], p=r['p'], quad=top['quad'],
                             debut=top['debut'][:40], vrai=gp.idx_to_latin(p[:40])))
            print(rows[-1], flush=True)
    for L in (729, 1729):
        c = list(rng.integers(0, 29, L))
        r = run_2b({'nul': c}, nnull=10, topk=2)
        rows.append(dict(test='2b_nul', L=L, p_min=min(v['p'] for v in r.values()),
                         quad_max=max(x['quad'] for v in r.values() for x in v['candidats'])))
        print(rows[-1], flush=True)
    with open(os.path.join(OUT, 'autokey_controls.json'), 'w', encoding='utf-8') as f:
        json.dump(rows, f, indent=1, ensure_ascii=False, default=float)


def auto_c_encrypt(p, d, form, kind, rng):
    """Autoclé sur le chiffré : clé_i = c_{i-d} (kind 'c') ou u_{i-d} (kind 'u'), amorce au hasard."""
    if form == 'chain':
        sig = list(rng.permutation(28)) + [0]; tau = list(rng.permutation(31) % 28)   # τ défini aussi sur -1/-2
        c = [int(rng.integers(29))]; u = [-2]
        for i, x in enumerate(p[1:], 1):
            if kind == 'c':
                k = c[i - d] if i - d >= 0 else int(rng.integers(29))
            else:
                k = u[i - d] if i - d >= 0 else int(rng.integers(28))
            k = k % 31
            if x == 28:
                s = 0; u.append(-1)
            else:
                v = (sig[x] + tau[k]) % 28; s = 1 + v; u.append(v)
            c.append((c[-1] + s) % 29)
        return c
    pi1, pi2 = rng.permutation(29), rng.permutation(31) % 29
    c, u = [], []
    for i, x in enumerate(p):
        if kind == 'c':
            k = c[i - d] if i - d >= 0 else int(rng.integers(29))
        else:
            k = u[i - d] if i - d >= 0 else int(rng.integers(28))
        c.append(int((pi1[x] + pi2[k % 31]) % 29))
        if i == 0:
            u.append(-2)
        else:
            dd = (c[i] - c[i - 1]) % 29; u.append(-1 if dd == 0 else dd - 1)
    return c


def auto_p_encrypt(p, d, form, var, primer, c0):
    M = 28 if form else 29
    s = var % M; ab = var // M; a = -1 if ab >> 1 else 1; b = -1 if ab & 1 else 1
    if form:
        c = [c0]
        for i, x in enumerate(p[1:], 1):
            if x == 28:
                c.append(c[-1]); continue
            k = p[i - d] if i - d >= 0 else primer[i]
            v = (a * x + b * (k % 28) + s) % 28
            c.append((c[-1] + 1 + v) % 29)
        return c
    out = []
    for i, x in enumerate(p):
        k = p[i - d] if i - d >= 0 else primer[i]
        out.append((a * x + b * k + s) % 29)
    return out


def main():
    if '--controls' in sys.argv:
        return controls()
    corp = gp.unsolved_corpus()
    units = {s: corp[s][1] for s in SECS}
    full = []
    for s in SECS:
        full += corp[s][1]
    t0 = time.time()
    r2a = run_2a(dict(units, tout=full), dmax=2000, nnull=100)
    print('2a fini', round(time.time() - t0), 's', flush=True)
    r2b = run_2b(units, nnull=30)
    with open(os.path.join(OUT, 'autokey_results.json'), 'w', encoding='utf-8') as f:
        json.dump({'2a': r2a, '2b': r2b}, f, indent=1, ensure_ascii=False, default=float)
    print('fini', round(time.time() - t0), 's')


if __name__ == '__main__':
    main()
