# -*- coding: utf-8 -*-
"""Idée 2B : balayage de clé courante TOLÉRANT AUX INTERRUPTIONS, alphabets quelconques.

Le détecteur des campagnes 1 à 5 (IoC conditionnel à la lettre de clé, invariant à σ, τ, π1, π2) suppose que la
clé avance d'un cran par rune, sans exception. Quelques interruptions par section décalent la clé et le rendent
aveugle. Ici chaque section est découpée en blocs de B symboles ; le noyau GPU v3 note chaque bloc pour tous
les décalages ; puis une programmation dynamique additionne les z des blocs en laissant la clé glisser de ±E
cran(s) entre deux blocs voisins :   W_b(x) = z_b(x) + max_{|e| ≤ E} W_{b-1}(x - e).
Unités : chaque section seule (la clé recommence) et le texte entier (clé continue).
Formes : chaînée (doublons sautés / consommés) et z29.
Limite assumée : il faut des morceaux alignés d'au moins ~B runes, donc des interruptions rares (≤ 1 pour ~2B runes).
"""
import os, sys, json, time
import numpy as np
import cupy as cp
import gp, keyscan

B = 200
E = 1
FORMS = (('chain', 'skip'), ('chain', 'consume'), ('z29', 'skip'))


def build(secs, b=B, units=('sections', 'tout')):
    """secs : dict nom -> runes. Renvoie (prep, groupes) ; groupes = [(nom, [indices de config des blocs, dans l'ordre])]."""
    ks, ss, st, nn, ns, groups, p = [], [], [], [], [], [], 0
    names = list(secs)
    # décalage de clé de chaque section si la clé est continue sur tout le texte (par forme)
    start, pos = {}, 0
    for name in names:
        start[name] = pos; pos += len(secs[name])
    full = [x for name in names for x in secs[name]]
    skip_shift, j = {}, 0
    first_inc = {start[name] + 1: name for name in names}
    for i in range(1, len(full)):
        if i in first_inc:
            skip_shift[first_inc[i]] = j
        if (full[i] - full[i - 1]) % 29 != 0:
            j += 1
    shift = {('chain', 'skip'): skip_shift, ('chain', 'consume'): start, ('z29', 'skip'): start}
    tout = {fd: [] for fd in FORMS}
    for name in names:
        for form, dbl in FORMS:
            kidx, sym, nsym = keyscan.prepare(list(secs[name]), form, dbl)
            nb = max(1, len(kidx) // b)
            cuts = [i * b for i in range(nb)] + [len(kidx)]
            ids = []
            for a, z in zip(cuts, cuts[1:]):
                ks.append(kidx[a:z]); ss.append(sym[a:z]); st.append(p); nn.append(z - a); ns.append(nsym)
                ids.append((len(st) - 1, 0)); p += z - a
            if 'sections' in units:
                groups.append(('%s|%s|%s' % (name, form, dbl), ids))
            tout[(form, dbl)] += [(i, shift[(form, dbl)][name]) for i, _ in ids]
    if 'tout' in units and len(names) > 1:
        for form, dbl in FORMS:      # mêmes blocs que les sections, relus avec le décalage de leur section : aucun calcul GPU en plus
            groups.append(('tout|%s|%s' % (form, dbl), tout[(form, dbl)]))
    kall = np.concatenate(ks).astype(np.int64); sall = np.concatenate(ss)
    assert kall.max() < (1 << 24)
    packed = ((kall << 8) | sall).astype(np.uint32)
    kf = np.array([int(k[0]) for k in ks], np.int64); kl = np.array([int(k[-1]) for k in ks], np.int64)
    prep = (cp.asarray(packed), cp.asarray(np.array(st, np.int32)), cp.asarray(np.array(nn, np.int32)),
            cp.asarray(np.array(ns, np.int32)), len(st), cp.asarray(kf), cp.asarray(kl))
    span = int(kall.max()) + 1
    return prep, groups, span


def scan(key_gpu, prep, groups, k=5, chunk=1 << 18, wpb=4, e=E):
    """Pour chaque groupe : (n décalages, top-k [(décalage, zT)]). zT = z de la somme tolérante des blocs."""
    pk, st, nn, nsy, ncfg, kf, kl = prep
    n_tot = int(key_gpu.size)
    # zones mortes de la clé (plages constantes, bourrage de zéros…) : le score d'un bloc n'y veut rien dire.
    # C[i] = nombre de changements de symbole avant la position i ; un bloc est « mort » si moins d'un quart
    # de ses positions de clé changent de symbole.
    C = cp.zeros(n_tot + 1, cp.int32)
    if n_tot > 1:
        C[2:] = cp.cumsum(key_gpu[1:] != key_gpu[:-1], dtype=cp.int32)
        C[1] = 0
    ov = 4 * max(len(g[1]) for g in groups) * e + 8          # recouvrement des paquets (glissement cumulé)
    msh = max(sh for g in groups for _, sh in g[1])           # plus grand décalage de section (groupes « tout »)
    chunk = max(1 << 14, min(chunk, (1 << 28) // ncfg))
    chunk = -(-n_tot // max(1, -(-n_tot // chunk)))          # paquets de taille égale (pas de petit paquet final)
    res = {g[0]: [] for g in groups}
    stat = {g[0]: [0, 0.0, 0.0] for g in groups}
    for off0 in range(0, n_tot, chunk):
        a0 = max(0, off0 - ov); nb = min(n_tot, off0 + chunk + ov + msh) - a0
        out = cp.zeros((ncfg, nb), dtype=cp.float32)
        keyscan._KERNEL3(((nb + wpb - 1) // wpb, ncfg), (32 * wpb,), (key_gpu, np.int64(n_tot), pk, st, nn, nsy,
                                                                    np.int64(a0), np.int64(nb), out), shared_mem=wpb * 841 * 4)
        valid = out > 0
        xs = cp.arange(a0, a0 + nb, dtype=cp.int64)[None, :]
        for r0 in range(0, ncfg, 48):
            i1 = cp.minimum(xs + kl[r0:r0 + 48, None] + 1, n_tot); i0 = cp.minimum(xs + kf[r0:r0 + 48, None], n_tot)
            dead = (C[i1] - C[i0]) * 4 < (kl[r0:r0 + 48, None] - kf[r0:r0 + 48, None])
            valid[r0:r0 + 48] &= ~dead
            del i1, i0, dead
        out = cp.where(valid, out, 0)
        cnt = cp.maximum(valid.sum(axis=1, keepdims=True), 1).astype(cp.float32)
        mu = out.sum(axis=1, keepdims=True) / cnt
        sd = cp.sqrt(cp.maximum((out * out).sum(axis=1, keepdims=True) / cnt - mu * mu, 1e-12))
        z = cp.where(valid, (out - mu) / sd, 0)
        del out
        lo = off0 - a0; hi = lo + min(chunk, n_tot - off0)
        def row(arr, i, sh):
            r = arr[i]
            return r if sh == 0 else cp.concatenate([r[sh:], cp.zeros(min(sh, nb), r.dtype)])
        for name, ids in groups:
            W = row(z, *ids[0]).copy()
            for i, sh in ids[1:]:
                M = W.copy()
                for s in range(1, e + 1):
                    M[s:] = cp.maximum(M[s:], W[:-s]); M[:-s] = cp.maximum(M[:-s], W[s:])
                W = row(z, i, sh) + M
            ok = (row(valid, *ids[0]) & row(valid, *ids[-1]))[lo:hi]
            T = W[lo:hi]
            n = int(ok.sum())
            if n < 100:
                continue
            Tm = cp.where(ok, T, 0)
            stat[name][0] += n; stat[name][1] += float(Tm.sum()); stat[name][2] += float((Tm * Tm).sum())
            Tv = cp.where(ok, T, -1e9)
            kk = min(k, int(Tv.size))
            top = cp.argpartition(Tv, Tv.size - kk)[-kk:]
            for i, v in zip(cp.asnumpy(top), cp.asnumpy(Tv[top])):
                res[name].append((float(v), off0 + int(i)))
        del z, valid
    out = {}
    for name, ids in groups:
        n, s1, s2 = stat[name]
        if n < 1000:
            out[name] = (n, []); continue
        mu = s1 / n; sd = max(np.sqrt(max(s2 / n - mu * mu, 0)), 1e-9)
        top = sorted(res[name], key=lambda t: -t[0])[:k]
        out[name] = (n, [[o, round((v - mu) / sd, 2)] for v, o in top])
    return out


# ---------------------------------------------------------------- contrôles
def chain_encrypt_slips(p, k, sigma, tau, c0, rate, rng, dbl='skip'):
    out, prev, j, ns = [], c0, 0, 0
    for x in p:
        if rng.random() < rate:
            j += int(rng.choice([-1, 1])); ns += 1
        if x == 28:
            s = 0
            if dbl == 'consume':
                j += 1
        else:
            s = 1 + ((sigma[x] + tau[k[j]]) % 28); j += 1
        prev = (prev + s) % 29
        out.append(prev)
    return out, ns


def controls(nrep=3):
    import lm, campaign4
    from campaign import list_books
    OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'campaign')
    rng = np.random.default_rng(72)
    X = lm.training_indices()
    key = np.asarray(campaign4.load(max((p for c, p in list_books() if c == 'lot1'), key=os.path.getsize))['gp'][1])[:600000]
    kg = cp.asarray(key)
    lens = {s: len(gp.unsolved_corpus()[s][1]) for s in gp.UNSOLVED}
    rows = []
    for b in (300,):
        for rate, lab in ((0, '0'), (1 / 600, '1/600'), (1 / 300, '1/300'), (1 / 150, '1/150')):
            for mode in ('section', 'continu'):
                hit = []; zs = []; zn = []
                for r in range(nrep):
                    secs = {}; truth = {}
                    sig = list(rng.permutation(28)) + [0]; tau = list(rng.permutation(29) % 28)
                    off = int(rng.integers(1000, len(key) - 40000)); pos = off
                    for s, L in lens.items():
                        p = X[rng.integers(0, len(X) - L):][:L].tolist()
                        o = pos if mode == 'continu' else int(rng.integers(1000, len(key) - 8000))
                        c, ns = chain_encrypt_slips(p, key[o:o + L + 400].tolist(), sig, tau, int(rng.integers(29)), rate, rng)
                        secs[s] = c; truth[s] = o; pos += L - sum(x == 28 for x in p)
                    prep, groups, span = build(secs, b)
                    res = scan(kg, prep, groups)
                    if mode == 'continu':
                        n, top = res['tout|chain|skip']
                        hit.append(abs(top[0][0] - off) <= 60); zs.append(top[0][1])
                        zn.append(max(res[g][1][0][1] for g in res if g.startswith('tout') and 'skip' not in g.split('|')[2:] ))
                    else:
                        for s in ('p3-7', 'p15-22', 'p40-53'):
                            n, top = res[s + '|chain|skip']
                            hit.append(abs(top[0][0] - truth[s]) <= 30); zs.append(top[0][1])
                            zn.append(res[s + '|chain|consume'][1][0][1])
                rows.append(dict(B=b, taux=lab, mode=mode, trouves='%d/%d' % (sum(hit), len(hit)), z_vrai=[round(x, 1) for x in zs],
                                 z_fausse_convention=round(float(np.max(zn)), 1)))
                print(rows[-1], flush=True)
    json.dump(rows, open(os.path.join(OUT, 'blockscan_controls.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    controls()
