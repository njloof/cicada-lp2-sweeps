# -*- coding: utf-8 -*-
"""Idée 1 (audit) : mots probables rejoués avec les 4 orthographes (R, L, T, A) et trois détecteurs sur le morceau de clé.

Pour chaque placement (longueurs de mots exactes dans l'orthographe choisie) et chaque variante Gematria
(a, b = ±1, tout s ; z29 et chaînée), le morceau de clé nécessaire est testé par :
  S : est-ce un morceau d'une suite de nombres connue (38 suites de seqlib, 200 000 termes, tout décalage) ?
      comparaison EXACTE sur 10 symboles consécutifs -> pratiquement aucun faux positif ;
  P : est-ce une progression (différences secondes constantes : clé fixe, clé qui avance d'un pas régulier…) ?
  E : ressemble-t-il à de l'anglais (clé = texte quelconque), dans l'orthographe R ou L ?
Un mot probable tient sur 10 à 30 runes : une interruption de clé a très peu de chances de tomber dedans, donc ce
test tolère les interruptions. Nul : mêmes calculs sur des chiffrés mélangés (même structure de mots).
Usage : python cribs2.py [--controls]
"""
import os, sys, json, itertools
import numpy as np
import gp, spell, seqlib
from cribs import CRIBS, section_words, placements
from autokey import gumbel

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'campaign')
NG = 10                                              # longueur de la comparaison exacte
EXTRA = ['AN INSTRUCTION', 'A WARNING', 'SOME WISDOM', 'A KOAN', 'AN END', 'A PARABLE', 'THE INSTAR EMERGENCE',
         'THE BOOK OF THE LAW', 'LIBER PRIMUS', 'CHAPTER ONE', 'INTRODUCTION', 'THE CIRCUMFERENCE PRACTICES THREE BEHAVIORS',
         'AN INSTRUCTION FOR', 'A MESSAGE', 'CONGRATULATIONS', 'INSTRUCTIONS', 'ENLIGHTENMENT', 'INTELLIGENCE',
         'CONSCIOUSNESS', 'UNDERSTANDING', 'KNOWLEDGE', 'EVERYTHING', 'THEMSELVES', 'THROUGHOUT']
PHRASES = list(dict.fromkeys(CRIBS + EXTRA))
VARS = {f: np.array([(a, b, s) for a, b in itertools.product((1, -1), (1, -1)) for s in range(29 if f == 'z29' else 28)])
        for f in ('z29', 'chain')}

_SEQ = {}


def seq_tables():
    """Par module (29, 28) : codes triés de toutes les fenêtres de NG symboles, avec (suite, position)."""
    if _SEQ:
        return _SEQ
    S = seqlib.sequences()
    names = list(S)
    w = 29 ** np.arange(NG, dtype=np.int64)
    for M in (29, 28):
        codes, sid, pos = [], [], []
        for i, nm in enumerate(names):
            k = (S[nm].astype(np.int64) % M)
            win = np.lib.stride_tricks.sliding_window_view(k, NG) @ w
            codes.append(win); sid.append(np.full(len(win), i, np.int32)); pos.append(np.arange(len(win), dtype=np.int32))
        codes = np.concatenate(codes); sid = np.concatenate(sid); pos = np.concatenate(pos)
        o = np.argsort(codes, kind='stable')
        _SEQ[M] = (codes[o], sid[o], pos[o])
    _SEQ['names'] = names
    return _SEQ


def plan(sections, models=spell.MODELS, min_len=6):
    out = []
    for name, (toks, c) in sections.items():
        words = section_words(toks)
        for model in models:
            for phrase in PHRASES:
                crib = [spell.word(w, model) for w in phrase.split()]
                flat = [x for w in crib for x in w]
                if len(flat) < min_len:
                    continue
                for j in placements(words, crib):
                    pos = [x for t in range(len(crib)) for x in words[j + t]]
                    out.append((name, model, phrase, j, pos, flat))
    return out


def key_matrix(c, pos, p, form):
    if form == 'z29':
        cc = np.array([c[i] for i in pos]); pp = np.array(p); M = 29
    else:
        if pos[0] == 0:
            pos = pos[1:]; p = p[1:]
        cc = np.array([(c[i] - c[i - 1]) % 29 - 1 for i in pos]); pp = np.array(p) % 28; M = 28
        if (cc < 0).any():                              # doublon dans le mot : lettre inconnue, on ne place pas
            return None
    if len(cc) < 6:
        return None
    A = VARS[form]
    return (A[:, 1:2] * (cc[None, :] - A[:, 0:1] * pp[None, :] - A[:, 2:3])) % M


def run(sections, pl, want_hits=True):
    """Renvoie (hits S, hits P, meilleurs E par (phrase, modèle de clé))."""
    T = seq_tables(); w = 29 ** np.arange(NG, dtype=np.int64)
    hS, hP, bestE = [], [], {}
    for name, model, phrase, j, pos, flat in pl:
        c = sections[name][1]
        for form in ('z29', 'chain'):
            K = key_matrix(c, pos, flat, form)
            if K is None:
                continue
            M = 29 if form == 'z29' else 28
            L = K.shape[1]
            if L >= NG:                                  # S : toutes les fenêtres de NG symboles
                win = np.lib.stride_tricks.sliding_window_view(K, NG, axis=1) @ w
                codes, sid, sp = T[M]
                ii = np.searchsorted(codes, win.ravel())
                ii = np.minimum(ii, len(codes) - 1)
                ok = codes[ii] == win.ravel()
                for f in np.nonzero(ok)[0]:
                    v, wi = divmod(int(f), win.shape[1])
                    hS.append((name, model, phrase, j, pos[0], form, tuple(int(x) for x in VARS[form][v]),
                               T['names'][sid[ii[f]]], int(sp[ii[f]]) - wi, L))
            if L >= 9:                                   # P : différences secondes constantes
                d2 = np.diff(K, 2, axis=1) % M
                okp = (d2 == d2[:, :1]).all(axis=1)
                for v in np.nonzero(okp)[0]:
                    hP.append((name, model, phrase, j, pos[0], form, tuple(int(x) for x in VARS[form][v]), K[v].tolist()))
            for km in ('R', 'L'):                        # E : clé = texte anglais
                q = spell.quad(K, km)
                i = int(np.argmax(q)); key = (phrase, model, km)
                if key not in bestE or q[i] > bestE[key][0]:
                    bestE[key] = (float(q[i]), name, j, pos[0], form, tuple(int(x) for x in VARS[form][i]), spell.letters(K[i], km))
    return hS, hP, bestE


def shuffled(sections, rng):
    out = {}
    for name, (toks, c) in sections.items():
        cc = list(c); rng.shuffle(cc); out[name] = (toks, cc)
    return out


def main(nnull=40):
    corp = gp.unsolved_corpus(); secs = {s: corp[s] for s in gp.UNSOLVED}
    rng = np.random.default_rng(34)
    pl = plan(secs)
    hS, hP, bE = run(secs, pl)
    nS, nP, nE = [], [], {k: [] for k in bE}
    for _ in range(nnull):
        a, b, e = run(shuffled(secs, rng), pl)
        nS.append(len(a)); nP.append(len(b))
        for k in nE:
            nE[k].append(e[k][0] if k in e else -9)
    resE = sorted(((gumbel(v[0], nE[k]), k, v) for k, v in bE.items()), key=lambda x: x[0])
    rep = dict(placements=len(pl), S_trouves=len(hS), S_nul_moyen=float(np.mean(nS)), S_nul_max=int(max(nS)), S=hS[:50],
               P_trouves=len(hP), P_nul_moyen=float(np.mean(nP)), P_nul_max=int(max(nP)), P=hP[:50],
               E_p_famille=min(1.0, resE[0][0] * len(resE)), E_top=[(p, list(k), list(v)) for p, k, v in resE[:15]])
    json.dump(rep, open(os.path.join(OUT, 'cribs2_results.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=str)
    print('placements', len(pl))
    print('S (suite connue) :', len(hS), '| nul : moyenne', np.mean(nS), 'max', max(nS)); [print('   ', h) for h in hS[:20]]
    print('P (progression)  :', len(hP), '| nul : moyenne', np.mean(nP), 'max', max(nP)); [print('   ', h) for h in hP[:20]]
    print('E (clé anglaise) : p famille', rep['E_p_famille']); [print('   ', r) for r in resE[:5]]


def controls():
    """Faux texte (structure de mots de p8-14, orthographe au hasard) contenant un mot probable, chiffré avec
    une suite de nombres à un décalage au hasard, AVEC des interruptions de clé : S doit retrouver suite et décalage."""
    rng = np.random.default_rng(8)
    corp = gp.unsolved_corpus(); S = seqlib.sequences(); names = list(S)
    rows = []
    for t in range(8):
        model = spell.MODELS[t % 4]; form = ('z29', 'chain')[t % 2]
        phrase = ('THE PRIMES ARE SACRED', 'ALL THINGS SHOULD BE ENCRYPTED', 'AN INSTRUCTION QUESTION ALL THINGS')[t % 3]
        crib = [spell.word(w, model) for w in phrase.split()]
        wl = [len(w) for w in section_words(corp['p8-14'][0])]
        wl[20:20 + len(crib)] = [len(w) for w in crib]
        toks = []
        for L in wl:
            toks += [('r', 0)] * L + [('w', ' ')]
        words = section_words(toks); n = sum(wl)
        X = spell.tables(model)[0]
        p = X[rng.integers(0, len(X) - n):][:n].tolist()
        pos = [x for u in range(len(crib)) for x in words[20 + u]]
        for i, x in zip(pos, [x for w in crib for x in w]):
            p[i] = x
        nm = names[int(rng.integers(len(names)))]; off = int(rng.integers(0, 150000))
        M = 29 if form == 'z29' else 28
        a, b, s = int(rng.choice([1, -1])), int(rng.choice([1, -1])), int(rng.integers(M))
        ks = S[nm].astype(np.int64) % M
        c, j = [], off
        for i, x in enumerate(p):
            if rng.random() < 0.02 and i not in pos:      # interruption : la clé n'avance pas ou saute
                j += int(rng.choice([-1, 1]))
            k = int(ks[j]); j += 1
            if form == 'z29':
                c.append((a * x + b * k + s) % 29)
            else:
                c.append(int(rng.integers(29)) if i == 0 else (c[-1] + 1 + (a * (x % 28) + b * k + s) % 28) % 29)
        secs = {'ctl': (toks, c)}
        hS, hP, bE = run(secs, plan(secs, models=(model,)))
        good = [h for h in hS if h[7] == nm and h[2] == phrase and h[6] == (a, b, s)]
        rows.append(dict(modele=model, form=form, crib=phrase, suite=nm, trouve=bool(good), nb_hits=len(hS),
                         decalage_cle=good[0][8] if good else None))
        print(rows[-1], flush=True)
    json.dump(rows, open(os.path.join(OUT, 'cribs2_controls.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=str)


if __name__ == '__main__':
    controls() if '--controls' in sys.argv else main()
