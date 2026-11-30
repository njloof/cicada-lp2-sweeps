# -*- coding: utf-8 -*-
"""Lot 2, variantes de la recherche (même noyau GPU que lot2_stage.py) :
  --sections : chaque section du Liber Primus a son propre alphabet caché et sa propre clé (textes plus courts) ;
  --chunks   : les « mots » affichés ne sont pas de vrais mots (texte courant découpé aux longueurs du Liber Primus) ;
  --nulls    : 10 % de runes de bourrage au hasard dans le texte.
Pour chaque variante : contrôles plantés (retrouve-t-on σ ?), textes au hasard (plafond du bruit), puis le vrai texte.
La mesure est l'écart entre le meilleur score et la médiane des 841 clés.
Usage : python lot2_variants.py --sections | --chunks | --nulls
"""
import os, sys, json, time
import numpy as np
import spell, layout, randomness
import lot2_anneal as la
import lot2_stage as st

OUT = st.OUT


def encrypt(plain, rng):
    sigma = rng.permutation(29); key = rng.integers(0, 29, 6); cw = []
    for w in plain:
        a = int(rng.integers(1, 29)); b = int(rng.integers(29))
        cw.append([int(sigma[(a * (x + key[j % 6]) + b) % 29]) for j, x in enumerate(w)])
    return cw, np.argsort(sigma), key


def gap(cw, T, chains, seed, truth=None, quiet=True):
    best, state, nw = st.stage_a(cw, T, chains, (lambda m: None) if quiet else print, seed=seed)
    o = int(np.argmax(best)); g = float(best[o] - np.median(best))
    ok = None
    if truth is not None:
        ok = la.affine_match(state[o].astype(np.int64), truth[0])
    return g, nw, ok, state[o], o


def main():
    mode = [m for m in ('--sections', '--chunks', '--nulls') if m in sys.argv][0]
    logf = open(os.path.join(OUT, 'lot2_variants.log'), 'a', encoding='utf-8')
    def log(msg):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
        print(line, flush=True); logf.write(line + '\n'); logf.flush()
    rng = np.random.default_rng(808)
    ws = st.dict3('R'); half = len(ws) // 2
    train = [w for w in ws[:half] if len(w) >= 3]
    L = layout.layout(); c = L['c']; wst = L['wst']; n = len(c); sec = L['sec']
    words_real = [c[a:b].tolist() for a, b in zip(wst, np.r_[wst[1:], n])]
    wsec = sec[wst]
    lens = np.array([len(w) for w in words_real])
    res = {}
    if mode == '--sections':
        T = st.tables3(train)
        for nwords in (700, 450, 300, 200):
            g_p, ok_p = [], []
            for r in range(4):
                o = half + int(rng.integers(0, len(ws) - half - nwords)); cw, inv, key = encrypt(ws[o:o + nwords], rng)
                g, nw, ok, _, _ = gap(cw, T, 2048, 100 + r, truth=(inv, key)); g_p.append(g); ok_p.append(ok)
            g_n = []
            for r in range(3):
                cw = [rng.integers(0, 29, len(w)).tolist() for w in ws[half:half + nwords]]
                g_n.append(gap(cw, T, 2048, 200 + r)[0])
            log('sections : faux texte de %d mots : écart %s, runes justes %s | au hasard : écart %s' % (nwords, np.round(g_p).tolist(), ok_p, np.round(g_n).tolist()))
            res['plante_%d' % nwords] = dict(ecart=g_p, justes=ok_p, hasard=g_n)
        for s in range(9):
            cw = [w for w, k in zip(words_real, wsec) if k == s]
            g, nw, _, state, o = gap(cw, T, 4096, 300 + s)
            log('sections : %-7s %4d mots dont %3d de 3 runes : écart %.0f' % (__import__('gp').UNSOLVED[s], len(cw), nw, g))
            res['reel_%d' % s] = dict(mots=len(cw), mots3=nw, ecart=g)
    elif mode == '--chunks':
        stream = np.array([x for w in ws for x in w]); cut = len(stream) // 2
        def chunks(seq, k):
            out, p = [], 0
            ll = rng.permutation(lens)
            while p + 20 < len(seq) and len(out) < k:
                l = int(ll[len(out) % len(ll)]); out.append(seq[p:p + l].tolist()); p += l
            return out
        train_c = [w for w in chunks(stream[:cut], 400000) if len(w) >= 3]
        T = st.tables3(train_c)
        g_p, ok_p = [], []
        for r in range(4):
            o = cut + int(rng.integers(0, len(stream) - cut - 14000)); plain = chunks(stream[o:], 2900)
            cw, inv, key = encrypt(plain, rng)
            g, nw, ok, _, _ = gap(cw, T, 4096, 400 + r, truth=(inv, key)); g_p.append(g); ok_p.append(ok)
        g_n = [gap([rng.integers(0, 29, len(w)).tolist() for w in words_real], T, 4096, 500 + r)[0] for r in range(3)]
        log('découpage factice : faux textes : écart %s, runes justes %s | au hasard : %s' % (np.round(g_p).tolist(), ok_p, np.round(g_n).tolist()))
        g, nw, _, state, o = gap(words_real, T, 8192, 600)
        log('découpage factice : LIBER PRIMUS : écart %.0f (%d mots de 3 runes)' % (g, nw))
        res = dict(plante=g_p, justes=ok_p, hasard=g_n, reel=g)
    else:
        T = st.tables3(train)
        g_p, ok_p = [], []
        for r in range(4):
            o = half + int(rng.integers(0, len(ws) - half - 2900)); cw, inv, key = encrypt(ws[o:o + 2900], rng)
            cw2 = []
            for w in cw:
                x = []
                for ch in w:
                    x.append(ch)
                    if rng.random() < 0.1065:
                        x.append(int(rng.integers(29)))
                cw2.append(x)
            g, nw, ok, _, _ = gap(cw2, T, 4096, 700 + r, truth=(inv, key)); g_p.append(g); ok_p.append(ok)
        log('bourrage 10 %% : faux textes : écart %s, runes justes %s (le vrai texte et les textes au hasard sont ceux du calcul principal)' % (np.round(g_p).tolist(), ok_p))
        res = dict(plante=g_p, justes=ok_p)
    p = os.path.join(OUT, 'lot2_variants.json')
    old = json.load(open(p)) if os.path.exists(p) else {}
    old[mode] = res; json.dump(old, open(p, 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
