# -*- coding: utf-8 -*-
"""Piste 1 (après la campagne 7) : audit de la mise en page. AUCUNE hypothèse sur la clé ni sur le corpus.

Question : le chiffré (runes c, ou incréments Δ = c_i - c_{i-1} mod 29) dépend-il de la position dans le mot, la ligne,
la page, la phrase ? Où tombent les 86 doublons ?
  T1  doublons : franchissent-ils une frontière de mot / ligne / page plus ou moins souvent que les paires ordinaires ?
      position dans le mot, longueur du mot.  Nul exact : tirages de 86 paires au hasard parmi toutes les paires.
  T2  la clé recommence-t-elle à chaque LIGNE ou à chaque MOT ? (test des recommencements de depth.py, GPU)
  T3  distribution de c et de Δ selon la variable de mise en page (tableau de contingence, nul par permutation).
  T4  mots chiffrés répétés (c) et suites internes de Δ répétées, contre des chiffrés mélangés de même mise en page.
Usage : python layout.py [--controls]
"""
import os, sys, json, time
import numpy as np
import gp

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'campaign')


# ---------------------------------------------------------------- mise en page
def layout(secs_toks=None):
    """Tableaux par rune du flux complet (12 956) : section, page, ligne, mot, positions, drapeaux."""
    import depth
    corp = gp.unsolved_corpus() if secs_toks is None else secs_toks
    c, sec, line, word, sent = [], [], [], [], []
    lid = wid = 0
    for si, s in enumerate(gp.UNSOLVED):
        raw = open(os.path.join(gp.PAGES, s + '.txt'), encoding='utf-8').read()
        toks = []
        for ln in raw.split('\n'):
            t = gp.parse(ln)
            if any(k == 'r' for k, _ in t):
                toks.append(t)
        new_sent = True                                          # début de section = début de phrase
        inword = False
        for t in toks:
            for k, v in t:
                if k == 'r':
                    if not inword:
                        wid += 1; inword = True
                        sflag = new_sent; new_sent = False
                    c.append(v); sec.append(si); line.append(lid); word.append(wid); sent.append(sflag)
                else:
                    inword = False                               # un retour à la ligne seul ne coupe pas le mot
                    if k == 'w' and v in '.#':
                        new_sent = True
            lid += 1
        inword = False
    c = np.array(c); sec = np.array(sec); line = np.array(line); word = np.array(word); sent = np.array(sent)
    ref = np.concatenate([corp[s][1] for s in gp.UNSOLVED])
    assert len(c) == len(ref) and (c == ref).all(), 'transcription non alignée'
    n = len(c)
    page = np.zeros(n, int)
    for i, st in enumerate(depth.page_starts()):
        page[st:] = i
    def pos_len(g):
        st = np.r_[True, g[1:] != g[:-1]]
        idx = np.cumsum(st) - 1
        starts = np.nonzero(st)[0]
        lens = np.diff(np.r_[starts, n])
        return np.arange(n) - starts[idx], lens[idx], starts
    pw, lw, wst = pos_len(word * 100 + sec)                       # un mot ne franchit pas une section
    pl, ll, lst = pos_len(line)
    pp, lp, pst = pos_len(page)
    first_sec = np.r_[True, sec[1:] != sec[:-1]]
    d = np.full(n, -1)
    d[1:] = (c[1:] - c[:-1]) % 29
    d[first_sec] = -1
    return dict(c=c, d=d, sec=sec, page=page, line=line, word=word, sent=sent, pw=pw, lw=lw, pl=pl, ll=ll, pp=pp,
                wst=wst, lst=lst, pst=pst, first_sec=first_sec)


def cut(x, edges):
    return np.searchsorted(np.asarray(edges), x, side='right') - 1


# ---------------------------------------------------------------- T1 doublons
def t1_doublets(L, nnull=200000, seed=1):
    rng = np.random.default_rng(seed)
    n = len(L['c'])
    ok = ~L['first_sec']                                         # paires (i-1, i) dans une même section
    I = np.nonzero(ok)[0]
    dbl = L['d'][I] == 0
    feats = {
        'franchit un mot': (L['pw'][I] == 0).astype(int),
        'franchit une ligne': (L['pl'][I] == 0).astype(int),
        'franchit une page': (L['pp'][I] == 0).astype(int),
        'position dans le mot (1,2,3,4,5+ ; 0 = franchit)': np.minimum(L['pw'][I], 5),
        'longueur du mot (si dans le mot)': np.where(L['pw'][I] > 0, np.minimum(L['lw'][I], 9), 0),
        'dernière rune du mot': ((L['pw'][I] > 0) & (L['pw'][I] == L['lw'][I] - 1)).astype(int),
        'position dans la ligne (tiers)': np.where(L['pl'][I] == 0, 0, 1 + (3 * L['pl'][I]) // np.maximum(L['ll'][I], 1)),
    }
    k = int(dbl.sum()); N = len(I)
    picks = np.stack([rng.choice(N, k, replace=False) for _ in range(2000)])   # nul : k paires au hasard
    res = {'paires': N, 'doublons': k, 'tests': {}}
    for name, f in feats.items():
        cats = np.unique(f)
        exp = np.array([(f == x).mean() * k for x in cats])
        obs = np.array([(f[dbl] == x).sum() for x in cats])
        chi = float(((obs - exp) ** 2 / np.maximum(exp, 1e-9)).sum())
        nul = np.array([(((np.array([(f[p] == x).sum() for x in cats]) - exp) ** 2) / np.maximum(exp, 1e-9)).sum() for p in picks])
        res['tests'][name] = dict(categories=cats.tolist(), observe=obs.tolist(), attendu=np.round(exp, 1).tolist(),
                                  chi2=round(chi, 2), p=float((1 + (nul >= chi).sum()) / (1 + len(nul))))
    return res


# ---------------------------------------------------------------- T2 recommencements (lignes, mots)
def t2_restart(L, nnull=300):
    import depth
    secs = [L['c'][L['sec'] == i].tolist() for i in range(9)]
    out = {}
    for unit, st in (('ligne', L['lst']), ('mot', L['wst'])):
        t0 = time.time()
        out[unit] = depth.restart_test(secs, list(map(int, st)), nnull=nnull)
        out[unit]['_s'] = round(time.time() - t0, 1)
        print('T2', unit, {k: (v['z_global_max'], v['p_global'], v['z_paire_max'], v['p_paire']) for k, v in out[unit].items() if k != '_s'}, flush=True)
    return out


# ---------------------------------------------------------------- T3 dépendance à la mise en page
def variables(L):
    pw, lw, pl, ll = L['pw'], L['lw'], L['pl'], L['ll']
    return {
        'position dans le mot (0..5+)': np.minimum(pw, 5),
        'dernière rune du mot': (pw == lw - 1).astype(int),
        'longueur du mot (1..9+)': np.minimum(lw, 9),
        'position dans la ligne (0,1,2,milieu,avant-dernière,dernière)': np.select(
            [pl == 0, pl == 1, pl == 2, pl == ll - 1, pl == ll - 2], [0, 1, 2, 5, 4], 3),
        'première rune de la page': (L['pp'] == 0).astype(int),
        'premier mot de phrase': L['sent'].astype(int),
        'parité de la position dans le mot': pw % 2,
        'position dans le mot × longueur (≤ 6)': np.where(lw <= 6, lw * 6 + pw, 99),
    }


def chi2_table(v, s, nv, ns):
    T = np.bincount(v * ns + s, minlength=nv * ns).reshape(nv, ns).astype(float)
    E = T.sum(1, keepdims=True) * T.sum(0, keepdims=True) / T.sum()
    return float(((T - E) ** 2 / np.maximum(E, 1e-9))[E > 0].sum())


def t3_dependence(L, nnull=4000, seed=3):
    import cupy as cp
    rng = np.random.default_rng(seed)
    out = {}
    streams = {'c': (L['c'], np.ones(len(L['c']), bool)), 'delta': (L['d'], L['d'] >= 0)}
    for vn, v in variables(L).items():
        for sn, (s, m) in streams.items():
            vv = np.unique(v[m], return_inverse=True)[1]; ss = s[m]
            nv = int(vv.max()) + 1
            obs = chi2_table(vv, ss, nv, 29)
            # nul : permutation des symboles (GPU, toutes les permutations d'un coup par paquets)
            V = cp.asarray(vv); S = cp.asarray(ss)
            nul = []
            for _ in range(nnull // 500):
                P = cp.argsort(cp.random.random((500, len(ss))), axis=1)
                idx = V[None, :] * 29 + S[P]
                T = cp.zeros((500, nv * 29), cp.float32)
                T += cp.stack([cp.bincount(r, minlength=nv * 29) for r in idx]).astype(cp.float32)
                T = T.reshape(500, nv, 29)
                E = T.sum(2, keepdims=True) * T.sum(1, keepdims=True) / T.sum((1, 2), keepdims=True)
                nul.append(cp.asnumpy(cp.where(E > 0, (T - E) ** 2 / cp.maximum(E, 1e-9), 0).sum((1, 2))))
            nul = np.concatenate(nul)
            p = float((1 + (nul >= obs).sum()) / (1 + len(nul)))
            out['%s | %s' % (vn, sn)] = dict(chi2=round(obs, 1), nul_moyen=round(float(nul.mean()), 1), p=p)
    k = len(out)
    for r in out.values():
        r['p_bonferroni'] = min(1.0, r['p'] * k)
    return out


# ---------------------------------------------------------------- T4 mots répétés
def word_lists(L, c):
    ws = []
    for a, b in zip(L['wst'], np.r_[L['wst'][1:], len(c)]):
        ws.append(tuple(c[a:b]))
    return ws


def rep_count(ws, minlen):
    from collections import Counter
    cnt = Counter(w for w in ws if len(w) >= minlen)
    return int(sum(v * (v - 1) // 2 for v in cnt.values()))


def t4_repeats(L, nnull=2000, seed=4):
    rng = np.random.default_rng(seed)
    c = L['c']
    def stats(cc):
        ws = word_lists(L, cc)
        inner = [tuple(((np.diff(np.array(w)) % 29))) for w in ws if len(w) >= 2]   # Δ internes au mot
        return dict(c3=rep_count(ws, 3), c4=rep_count(ws, 4), d2=rep_count(inner, 2), d3=rep_count(inner, 3))
    obs = stats(c)
    nul = {k: [] for k in obs}
    for _ in range(nnull):
        cc = c.copy()
        for i in range(9):                                       # mélange dans chaque section, mise en page gardée
            m = L['sec'] == i; x = cc[m]; rng.shuffle(x); cc[m] = x
        for k, v in stats(cc).items():
            nul[k].append(v)
    return {k: dict(observe=obs[k], nul_moyen=round(float(np.mean(nul[k])), 2), nul_max=int(np.max(nul[k])),
                    p_haut=float((1 + (np.array(nul[k]) >= obs[k]).sum()) / (1 + nnull)),
                    p_bas=float((1 + (np.array(nul[k]) <= obs[k]).sum()) / (1 + nnull))) for k in obs}


# ---------------------------------------------------------------- contrôles
def synth_cipher(L, mode, rng):
    """Faux Liber Primus de même mise en page : clair anglais (runes), chiffrement chaîné, clé selon le mode."""
    import lm
    X = lm.training_indices()
    n = len(L['c'])
    p = X[rng.integers(0, len(X) - n):][:n] % 28
    sigma = rng.permutation(28)
    if mode == 'mot':                                             # la clé recommence à chaque mot
        base = rng.integers(0, 28, 40); k = base[L['pw']]
    elif mode == 'ligne':                                         # la clé recommence à chaque ligne
        base = rng.integers(0, 28, 40); k = base[L['pl']]
    elif mode == 'debut_ligne':                                   # clé au hasard, sauf la 1re rune de chaque ligne (clé 0)
        k = rng.integers(0, 28, n); k[L['pl'] == 0] = 0
    else:
        k = rng.integers(0, 28, n)
    c = np.zeros(n, int); prev = int(rng.integers(29))
    for i in range(n):
        if L['first_sec'][i]:
            prev = int(rng.integers(29))
        prev = (prev + 1 + (sigma[p[i]] + k[i]) % 28) % 29
        c[i] = prev
    return c


def controls():
    rng = np.random.default_rng(99)
    L = layout(); rows = []
    for mode in ('mot', 'ligne', 'debut_ligne', 'aucune'):
        LL = dict(L); c = synth_cipher(L, mode, rng); LL['c'] = c
        d = np.full(len(c), -1); d[1:] = (c[1:] - c[:-1]) % 29; d[L['first_sec']] = -1; LL['d'] = d
        r2 = t2_restart(LL, nnull=100)
        r3 = t3_dependence(LL, nnull=1000)
        best3 = min(r3.items(), key=lambda kv: kv[1]['p'])
        rows.append(dict(mode=mode, p_ligne=min(v['p_global'] for k, v in r2['ligne'].items() if k != '_s'),
                         p_mot=min(v['p_global'] for k, v in r2['mot'].items() if k != '_s'),
                         t3_meilleur=best3[0], t3_p_bonf=best3[1]['p_bonferroni']))
        print(rows[-1], flush=True)
    json.dump(rows, open(os.path.join(OUT, 'layout_controls.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def main():
    t0 = time.time()
    L = layout()
    print('runes %d, mots %d, lignes %d, pages %d' % (len(L['c']), len(L['wst']), len(L['lst']), len(L['pst'])), flush=True)
    res = {}
    res['T1_doublons'] = t1_doublets(L); print('T1', {k: v['p'] for k, v in res['T1_doublons']['tests'].items()}, flush=True)
    res['T4_repetitions'] = t4_repeats(L); print('T4', res['T4_repetitions'], flush=True)
    res['T3_dependance'] = t3_dependence(L)
    for k, v in sorted(res['T3_dependance'].items(), key=lambda kv: kv[1]['p'])[:6]:
        print('T3', k, v, flush=True)
    res['T2_recommencement'] = t2_restart(L)
    res['duree_s'] = round(time.time() - t0, 1)
    json.dump(res, open(os.path.join(OUT, 'layout_results.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)
    print('fini en %.0f s' % (time.time() - t0))


if __name__ == '__main__':
    controls() if '--controls' in sys.argv else main()
