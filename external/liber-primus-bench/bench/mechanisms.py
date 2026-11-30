# -*- coding: utf-8 -*-
"""Piste 1 (27/11) : départager « torsion » (clair conservé, lot 1) et « réparation » (rune perdue, pnotisdev R3/R4).

Tout est simulé SUR LA MISE EN PAGE RÉELLE du Liber Primus (mêmes longueurs de mots, sections, pages). Pour un modèle à nuls,
chaque mot chiffré de longueur L contient un nul avec la probabilité a posteriori π(L) = r·P(L−1) / (r·P(L−1) + (1−r)·P(L))
(P = loi des longueurs des mots anglais, r = part des mots avec un nul, ajustée par vraisemblance sur l'histogramme du LP).
L'ajustement des longueurs est compté à part (statistique G, tirages multinomiaux).

Modèles (clé plate au hasard ; q = part des doublons évités) :
  M1 torsion       : 6 alphabets au hasard par mot, T appliqué à chaque tour de 6 (lot 1) + doublons évités par une rune au hasard (q 0,81) ; pas de nul
  M2 torsion+nul   : M1 + un nul par mot (part r), place uniforme, vu par le contrôle anti-doublon
  M3 R3            : q 1, la réparation écrit T(rune réelle 6 avant dans le mot) ; nul par mot ajouté après, invisible au contrôle
  M4 R4            : q 0,81, la réparation écrit T(c(i−6)) si dans le mot, sinon une rune au hasard ; nul par mot vu par le contrôle
  M5 R4+écho5      : M4, mais la réparation copie c(i−5) une fois sur quatre (pnotisdev « mix_I5_T6 »)
  M6, M7           : M1, M2 avec la même copie c(i−5) dans la réparation (pour comparer à armes égales avec M5)
Contrôle nul : texte au hasard qui garde seulement le taux de doublons (doit être rejeté par tous).
Contrôle positif : faux Liber Primus tirés de chaque modèle, classés (matrice de confusion, viser ≥ 70 %).
Règle annoncée d'avance : un modèle est « préféré » si son facteur de Bayes (ABC) dépasse 10 contre CHACUN des autres.
Usage : python mechanisms.py [--reps 2000] [--hold 50] [--spell R,L]
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'campaign')
sys.path.insert(0, HERE)


def arg(name, default, typ=str):
    return typ(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


T = (24 - 2 * np.arange(29)) % 29
TP = [np.arange(29)]
for _ in range(4):
    TP.append(T[TP[-1]])
TP = np.array(TP, np.int16)

MODELS = {
    'M1 torsion':     dict(kind='torsion', nulls=None,      q=0.81, rep='unif'),
    'M2 torsion+nul': dict(kind='torsion', nulls='checked', q=0.81, rep='unif'),
    'M3 R3':          dict(kind='repair',  nulls='later',   q=1.0,  rep='T6real'),
    'M4 R4':          dict(kind='repair',  nulls='checked', q=0.81, rep='T6'),
    'M5 R4+echo5':    dict(kind='repair',  nulls='checked', q=0.81, rep='T6', mix5=0.25),
    'M6 torsion+echo5':     dict(kind='torsion', nulls=None,      q=0.81, rep='unif', mix5=0.25),
    'M7 torsion+nul+echo5': dict(kind='torsion', nulls='checked', q=0.81, rep='unif', mix5=0.25),
}
STATS = ['doublons dans le mot', 'doublons à la coupure', 'T écart 6 (mot)', 'T écart 7 (mot)', 'T écart 5 (mot)',
         'égalités écart 5 (mot)', 'mots à ≥ 2 réussites T6', 'T6 mots de 7', 'T6 mots de 8', 'T6 mots de 9', 'T6 mots de 10+',
         'T6 en fin de mot', 'corr. doublons × longueur (pages)', 'G longueurs des mots']
GRID_D = range(1, 13); GRID_K = range(0, 5)


# ------------------------------------------------------------------ mise en page
class Lay:
    def __init__(self):
        import layout
        L = layout.layout()
        self.c = L['c'].astype(np.int16); n = self.n = len(self.c)
        self.sec = L['sec']; self.page = L['page']
        self.wst = L['wst']; self.wlen = np.diff(np.r_[self.wst, n]); self.nw = len(self.wst)
        st = np.zeros(n, bool); st[self.wst] = True
        self.wid = np.cumsum(st) - 1
        self.pw = np.arange(n) - self.wst[self.wid]; self.lw = self.wlen[self.wid]
        self.secfirst = np.r_[True, self.sec[1:] != self.sec[:-1]]
        self.pst = np.nonzero(np.r_[True, self.page[1:] != self.page[:-1]])[0]
        # longueur moyenne des mots commençant sur chaque page (fixe : mise en page du LP)
        pg_w = self.page[self.wst]
        self.page_len = np.array([self.wlen[pg_w == p].mean() if (pg_w == p).any() else np.nan for p in self.page[self.pst]])
        self.lag = {}
        for d in range(1, 13):
            same = self.sec[d:] == self.sec[:-d]
            k = self.wid[d:] - self.wid[:-d]
            self.lag[d] = (same, k)


# ------------------------------------------------------------------ statistiques
def stats(X, Ly):
    """X (R, n) -> (R, 13) statistiques (sans G), et grille T (R, 12, 5)."""
    R = X.shape[0]
    out = np.zeros((R, 13)); grid = np.zeros((R, 12, 5))
    TX = T[X]
    same1, k1 = Ly.lag[1]
    eq1 = X[:, 1:] == X[:, :-1]
    out[:, 0] = (eq1 & same1 & (k1 == 0)).sum(1)
    out[:, 1] = (eq1 & same1 & (k1 > 0)).sum(1)
    hits = {}
    for d in GRID_D:
        same, k = Ly.lag[d]
        h = (X[:, d:] == TX[:, :-d]) & same
        for kk in GRID_K:
            grid[:, d - 1, kk] = (h & (k == kk)).sum(1)
        hits[d] = h & (k == 0)
    out[:, 2] = hits[6].sum(1); out[:, 3] = hits[7].sum(1); out[:, 4] = hits[5].sum(1)
    same5, k5 = Ly.lag[5]
    out[:, 5] = ((X[:, 5:] == X[:, :-5]) & same5 & (k5 == 0)).sum(1)
    h6 = hits[6]; w2 = Ly.wid[6:]
    starts = np.nonzero(np.r_[True, w2[1:] != w2[:-1]])[0]
    per_word = np.add.reduceat(h6.astype(np.int16), starts, axis=1)
    out[:, 6] = (per_word >= 2).sum(1)
    lw2 = Ly.lw[6:]
    for j, (a, b) in enumerate(((7, 7), (8, 8), (9, 9), (10, 99))):
        out[:, 7 + j] = (h6 & (lw2 >= a) & (lw2 <= b)).sum(1)
    out[:, 11] = (h6 & (Ly.pw[6:] == Ly.lw[6:] - 1)).sum(1)
    # doublets par page (paire comptée sur la page de sa 2e rune) / paires ; corrélation avec la longueur moyenne
    dbl = (eq1 & same1).astype(np.float64); pairs = same1.astype(np.float64)
    pg = Ly.page[1:]; pst = np.nonzero(np.r_[True, pg[1:] != pg[:-1]])[0]
    rate = np.add.reduceat(dbl, pst, axis=1) / np.maximum(np.add.reduceat(pairs, pst), 1)
    plen = Ly.page_len[:len(pst)]
    ok = np.isfinite(plen)
    a = rate[:, ok] - rate[:, ok].mean(1, keepdims=True); b = plen[ok] - plen[ok].mean()
    out[:, 12] = (a * b).sum(1) / np.sqrt((a * a).sum(1) * (b * b).sum() + 1e-12)
    return out, grid


# ------------------------------------------------------------------ générateur
def english(model):
    import spell
    with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
        ws = [w for w in spell.words(f.read()[:8000000], model) if w]
    lens = np.bincount([len(w) for w in ws], minlength=40).astype(np.float64)
    peng = lens / lens.sum()
    byl = {}
    for m in range(1, 40):
        t = [w for w in ws if len(w) == m]
        if len(t) >= 50:
            byl[m] = np.array(t, np.int16)
    return peng, byl


def fit_r(Ly, peng):
    """r (part des mots avec un nul) au maximum de vraisemblance sur l'histogramme des longueurs du LP."""
    h = np.bincount(Ly.wlen, minlength=40)[:40]
    best = (-1e18, 0.0)
    for r in np.linspace(0, 0.9, 901):
        p = (1 - r) * peng + r * np.r_[0, peng[:-1]]
        ll = (h * np.log(p + 1e-12)).sum()
        if ll > best[0]:
            best = (ll, float(r))
    return best[1]


def len_probs(peng, r):
    p = (1 - r) * peng + r * np.r_[0, peng[:-1]]
    return p / p.sum()


def gstat(h, p):
    e = h.sum() * p; m = h > 0
    return 2 * (h[m] * np.log(h[m] / np.maximum(e[m], 1e-9))).sum()


def generate(cfg, R, Ly, peng, byl, r, rng):
    n = Ly.n; nw = Ly.nw; wl = Ly.wlen
    # 1. nuls (mise en page fixe : probabilité a posteriori selon la longueur)
    if cfg['nulls']:
        pi = np.zeros(40)
        for L in range(2, 40):
            a = r * peng[L - 1]; b = (1 - r) * peng[L]
            pi[L] = a / (a + b) if a + b > 0 else 0
        has = rng.random((R, nw)) < pi[np.minimum(wl, 39)][None]
        slot = (rng.random((R, nw)) * wl[None]).astype(np.int64)
    else:
        has = np.zeros((R, nw), bool); slot = np.zeros((R, nw), np.int64)
    isnull = has[:, Ly.wid] & (Ly.pw[None] == slot[:, Ly.wid])
    # position réelle dans le mot (le nul ne compte pas)
    jreal = Ly.pw[None] - (has[:, Ly.wid] & (Ly.pw[None] > slot[:, Ly.wid]))
    # 2. candidats
    if cfg['kind'] == 'repair':
        cand = rng.integers(0, 29, (R, n)).astype(np.int16)
    else:
        cand = np.zeros((R, n), np.int16)
        P = np.zeros((R, n), np.int16)
        mlen = wl[None] - has                                       # longueur du mot clair
        for m in np.unique(mlen):
            sel = np.nonzero(mlen == m)                             # (rr, ww)
            if m in byl:
                tok = byl[m][rng.integers(0, len(byl[m]), len(sel[0]))]
            else:
                longer = [k for k in byl if k > m]
                src = byl[min(longer)] if longer else byl[max(byl)]
                tok = src[rng.integers(0, len(src), len(sel[0]))][:, :m]
                if tok.shape[1] < m:
                    tok = np.pad(tok, ((0, 0), (0, m - tok.shape[1])), mode='wrap')
            for j in range(m):
                cpos = Ly.wst[sel[1]] + j + (has[sel] & (j >= slot[sel]))
                P[sel[0], cpos] = tok[:, j]
        for r0 in range(0, R, 25):                                  # 6 alphabets au hasard par mot (par paquets)
            r1 = min(R, r0 + 25)
            A = np.argsort(rng.random((r1 - r0, nw, 6, 29)), axis=3).astype(np.int16)
            jr = np.maximum(jreal[r0:r1], 0)
            x = A[np.arange(r1 - r0)[:, None], Ly.wid[None], jr % 6, P[r0:r1]]
            cand[r0:r1] = TP[np.minimum(jr // 6, 4), x]
    # 3. indices pour la réparation
    rep = cfg['rep']
    if rep == 'T6':
        back6 = np.where(Ly.pw >= 6, np.arange(n) - 6, -1)[None].repeat(R, 0)
    elif rep == 'T6real':
        j6 = jreal - 6
        b = Ly.wst[Ly.wid][None] + j6 + (has[:, Ly.wid] & (j6 >= slot[:, Ly.wid]))
        back6 = np.where((j6 >= 0) & ~isnull, b, -1)
    else:
        back6 = None
    back5 = np.where(Ly.pw >= 5, np.arange(n) - 5, -1) if cfg.get('mix5') else None
    # 4. passe séquentielle (anti-doublon), vectorisée sur les tirages
    q = cfg['q']; check_real = cfg['nulls'] == 'later'
    out = np.zeros((R, n), np.int16)
    rq = rng.random((R, n)) < q; off = rng.integers(1, 29, (R, n)).astype(np.int16)
    unif = rng.integers(0, 29, (R, n)).astype(np.int16); rmix = rng.random((R, n)) < cfg.get('mix5', 0)
    prev = np.full(R, -1, np.int16); ar = np.arange(R)
    for i in range(n):
        if Ly.secfirst[i]:
            prev[:] = -1
        nl = isnull[:, i]
        v = cand[:, i].copy()
        coll = (v == prev) & ~nl & rq[:, i]
        if coll.any():
            rv = (prev + off[:, i]) % 29
            if back6 is not None:
                b = back6[:, i]; ok = coll & (b >= 0)
                if ok.any():
                    rv[ok] = T[out[ar[ok], b[ok]]]
            if back5 is not None and back5[i] >= 0:
                ok5 = coll & rmix[:, i]
                rv[ok5] = out[ok5, back5[i]]
            v = np.where(coll, rv, v)
        if cfg['nulls'] == 'checked':
            v = np.where(nl, np.where(prev >= 0, (prev + off[:, i]) % 29, unif[:, i]), v)
        elif cfg['nulls'] == 'later':
            v = np.where(nl, unif[:, i], v)
        out[:, i] = v
        prev = np.where(nl, prev, v) if check_real else v
    return out


def synth_null(R, Ly, rng):
    """Contrôle nul : texte au hasard, même taux de doublons (par section), mise en page du LP."""
    import randomness
    secs = randomness.sections(); n = Ly.n
    return np.stack([np.concatenate(randomness.synth(secs, 86 / (n - 9), rng)) for _ in range(R)]).astype(np.int16)


def job(a):
    name, spell_model, R, hold, seed = a
    rng = np.random.default_rng(seed)
    Ly = Lay(); peng, byl = english(spell_model)
    t0 = time.time()
    if name == 'NUL':
        S, G = stats(synth_null(R, Ly, rng), Ly); r = None
    else:
        cfg = MODELS[name]
        r = fit_r(Ly, peng) if cfg['nulls'] else 0.0
        Ss, Gs = [], []
        for r0 in range(0, R, 250):                 # par paquets : on ne garde que les statistiques
            s_, g_ = stats(generate(cfg, min(250, R - r0), Ly, peng, byl, r, rng), Ly)
            Ss.append(s_); Gs.append(g_)
        S = np.concatenate(Ss); G = np.concatenate(Gs)
    return dict(name=name, spell=spell_model, r=r, S=S, G=G, peng=peng, secs=time.time() - t0)


def main():
    from multiprocessing import Pool
    R = arg('--reps', 2000, int); H = arg('--hold', 50, int)
    spells = arg('--spell', 'R,L').split(',')
    logf = open(os.path.join(OUT, 'mechanisms.log'), 'a', encoding='utf-8')

    def log(m):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + m
        print(line, flush=True); logf.write(line + '\n'); logf.flush()
    Ly = Lay()
    obs, ogrid = stats(Ly.c[None], Ly); obs = obs[0]; ogrid = ogrid[0]
    hobs = np.bincount(Ly.wlen, minlength=40)[:40]
    log('LP : ' + ' ; '.join('%s %.3g' % (s, v) for s, v in zip(STATS, obs)))
    tasks = []
    for sp in spells:
        for i, m in enumerate(MODELS):
            tasks.append((m, sp, R + H, H, 1000 * (spells.index(sp) + 1) + i))
        tasks.append(('NUL', sp, H, H, 9000 + spells.index(sp)))
    t0 = time.time()
    with Pool(min(len(tasks), arg('--procs', 8, int))) as pool:
        res = pool.map(job, tasks)
    log('simulations : %.0f s' % (time.time() - t0))
    report = {}
    rng = np.random.default_rng(77)
    for sp in spells:
        rs = {x['name']: x for x in res if x['spell'] == sp}
        names = list(MODELS)
        # longueurs : G de l'histogramme (LP, tirages, faux LP) contre chaque modèle
        P = {m: len_probs(rs[m]['peng'], rs[m]['r']) for m in names}
        nw = Ly.nw
        Gsim = {m: np.array([gstat(rng.multinomial(nw, P[m]), P[m]) for _ in range(R + H)]) for m in names}
        Gobs = {m: gstat(hobs, P[m]) for m in names}
        # vecteurs complets (13 stats + G), séparation entraînement / faux LP
        V = {m: np.c_[rs[m]['S'], Gsim[m]] for m in names}
        tr = {m: V[m][:R] for m in names}; ho = {m: V[m][R:] for m in names}
        mu = {m: tr[m].mean(0) for m in names}; sd = {m: tr[m].std(0) + 1e-9 for m in names}

        def chi2(v, m):
            z = (v - mu[m]) / sd[m]
            return (z ** 2).sum(-1), z
        rows = {}
        for m in names:
            vo = np.r_[obs, Gobs[m]]
            c2, z = chi2(vo, m)
            c2rep, _ = chi2(tr[m], m)
            rows[m] = dict(r=rs[m]['r'], chi2=float(c2), P=float((c2rep >= c2).mean()), z=z.tolist(),
                           mean=mu[m].tolist(), sd=sd[m].tolist())
        # ABC : distance normalisée par l'écart type commun ; 1 % des tirages les plus proches
        allv = np.concatenate([tr[m] for m in names]); lab = np.repeat(np.arange(len(names)), R)
        scale = allv.std(0) + 1e-9

        def abc(vo_by_model, frac=0.01):
            d = np.zeros(len(allv))
            for i, m in enumerate(names):          # G dépend du modèle comparé : on prend la valeur observée contre ce modèle
                vo = vo_by_model[m]
                d[lab == i] = np.sqrt((((tr[m] - vo) / scale) ** 2).sum(1))
            k = max(20, int(frac * len(allv)))
            near = np.argsort(d)[:k]
            cnt = np.bincount(lab[near], minlength=len(names)).astype(float)
            return cnt
        cnt = abc({m: np.r_[obs, Gobs[m]] for m in names})
        bf = {a: {b: float((cnt[i] + 0.5) / (cnt[j] + 0.5)) for j, b in enumerate(names) if b != a} for i, a in enumerate(names)}
        # contrôle positif : faux LP de chaque modèle
        conf_chi = np.zeros((len(names), len(names)), int); conf_abc = np.zeros((len(names), len(names)), int)
        for i, src in enumerate(names):
            for h in range(H):
                v = ho[src][h]
                hh = rng.multinomial(nw, P[src])
                vb = {m: np.r_[v[:13], gstat(hh, P[m])] for m in names}
                c2s = [chi2(vb[m], m)[0] for m in names]
                conf_chi[i, int(np.argmin(c2s))] += 1
                conf_abc[i, int(np.argmax(abc(vb)))] += 1
        # contrôle nul : texte au hasard (doublons seuls) ; longueurs = celles du LP
        nul = rs['NUL']['S']; nulP = {}
        for m in names:
            c2rep, _ = chi2(tr[m], m)
            ps = [float((c2rep >= chi2(np.r_[nul[h], Gobs[m]], m)[0]).mean()) for h in range(len(nul))]
            nulP[m] = dict(rejet=float(np.mean(np.array(ps) < 0.05)), P_median=float(np.median(ps)))
        # grille T (piste 2) : part des tirages au moins aussi extrêmes, par case, sous chaque modèle
        grid = {}
        for m in names:
            g = rs[m]['G'][:R]
            hi = (g >= ogrid[None]).mean(0); lo = (g <= ogrid[None]).mean(0)
            p2 = np.minimum(1, 2 * np.minimum(hi, lo))
            grid[m] = dict(p=p2.tolist(), mean=g.mean(0).tolist())
        report[sp] = dict(models=rows, abc_counts=cnt.tolist(), bf=bf, conf_chi=conf_chi.tolist(), conf_abc=conf_abc.tolist(),
                          nul=nulP, grid=grid, obs_grid=ogrid.tolist(), names=names)
        log('%s : ' % sp + ' | '.join('%s χ²=%.1f P=%.3f r=%.3f' % (m, rows[m]['chi2'], rows[m]['P'], rows[m]['r']) for m in names))
        log('%s : ABC %s ; confusion χ² diag %s ; ABC diag %s ; nul rejeté %s' % (sp, cnt.tolist(), np.diag(conf_chi).tolist(),
            np.diag(conf_abc).tolist(), {m: nulP[m]['rejet'] for m in names}))
    json.dump(dict(obs=obs.tolist(), stats=STATS, report=report, reps=R, hold=H), open(os.path.join(OUT, 'mechanisms.json'), 'w'), indent=1)
    log('fin')


if __name__ == '__main__':
    main()
