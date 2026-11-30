# -*- coding: utf-8 -*-
"""Piste 3 : mots probables (cribs).

Les séparateurs de mots du Liber Primus sont conservés : un mot probable ne peut se placer que là où les
longueurs des mots (en runes) correspondent exactement. À chaque placement, et pour chaque alphabet de la
famille Gematria (a, b = ±1, tout décalage s ; formes z29 et chaînée), on calcule le morceau de clé qu'il
faudrait. Si la clé est un texte anglais (n'importe lequel, publié ou non), ce morceau doit « ressembler à de
l'anglais » : on le note en quadrigrammes. On compare au même calcul sur des chiffrés mélangés (même structure
de mots) : un vrai placement doit sortir nettement au-dessus du maximum du hasard.

Ce test ne suppose aucun livre ; il suppose l'alphabet Gematria (ou atbash, Beaufort, décalé) et un clair
qui contient le mot probable à cet endroit.
Usage : python cribs.py [--controls]
"""
import os, sys, json, itertools
import numpy as np
import gp, lm

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'campaign')

# Vocabulaire de Cicada (titres et phrases des pages résolues et des énigmes 2012-2014)
CRIBS = ['A WARNING', 'WELCOME', 'WELCOME PILGRIM', 'SOME WISDOM', 'A KOAN', 'AN INSTRUCTION', 'AN END',
         'PARABLE', 'THE LOSS OF DIVINITY', 'DIVINITY', 'CIRCUMFERENCE', 'THE CIRCUMFERENCE', 'THE PRIMES ARE SACRED',
         'THE TOTIENT FUNCTION IS SACRED', 'ALL THINGS SHOULD BE ENCRYPTED', 'QUESTION ALL THINGS',
         'BELIEVE NOTHING FROM THIS BOOK', 'EXCEPT WHAT YOU KNOW TO BE TRUE', 'TEST THE KNOWLEDGE',
         'FIND YOUR TRUTH', 'EXPERIENCE YOUR DEATH', 'DO NOT EDIT OR CHANGE THIS BOOK', 'OR THE MESSAGE CONTAINED WITHIN',
         'EITHER THE WORDS OR THEIR NUMBERS', 'FOR ALL IS SACRED', 'LIKE THE INSTAR', 'TUNNELING TO THE SURFACE',
         'WE MUST SHED OUR OWN CIRCUMFERENCES', 'FIND THE DIVINITY WITHIN AND EMERGE', 'WITHIN THE DEEP WEB',
         'THERE EXISTS A PAGE', 'THAT HASHES TO', 'IT IS THE DUTY OF EVERY PILGRIM', 'TO SEEK OUT THIS PAGE',
         'THE GREAT JOURNEY', 'TOWARD THE END OF ALL THINGS', 'IT IS NOT AN EASY TRIP', 'BUT FOR THOSE WHO FIND THEIR WAY',
         'IT IS A NECESSARY ONE', 'ALONG THE WAY YOU WILL FIND AN END TO ALL STRUGGLE', 'AND SUFFERING',
         'YOUR INNOCENCE', 'YOUR ILLUSIONS', 'YOUR CERTAINTY', 'AND YOUR REALITY', 'ULTIMATELY YOU WILL DISCOVER',
         'AN END TO SELF', 'CONSUMPTION', 'PRESERVATION', 'ADHERENCE', 'THE SELF', 'A MAN DECIDED TO GO AND STUDY',
         'WITH A MASTER', 'THE MASTER', 'THE STUDENT', 'MEDITATE', 'ENLIGHTENMENT', 'THE INSTAR', 'EMERGENCE',
         'CICADA', 'LIBER PRIMUS', 'THE PRIMES', 'PRIMES', 'TOTIENT', 'SACRED', 'PILGRIM', 'KOAN', 'WISDOM',
         'THE VOID', 'DEEP WEB', 'GOOD LUCK', 'HELLO', 'TRUTH', 'DIVINITY WITHIN', 'MOBIUS', 'ONION', 'THE WAY',
         'KNOW THIS', 'AN INSTRUCTION QUESTION ALL THINGS', 'SOME WISDOM THE PRIMES ARE SACRED', 'THE END',
         'BEGINNING', 'IN THE BEGINNING', 'THE ONE', 'THE BOOK', 'THIS BOOK', 'PAGE', 'COMMAND', 'COMMANDMENTS']


def crib_variants(phrase):
    """Translittérations possibles (ING = I+NG ou NG ; IO/IA)."""
    out = set()
    for ing in (False, True):
        try:
            ws = [tuple(gp.latin_to_idx(w, ing_as_ng=ing)) for w in phrase.split()]
            out.add(tuple(ws))
        except ValueError:
            pass
    return list(out)


def section_words(toks):
    """[(positions de runes du mot)] dans la section."""
    out, cur, i = [], [], 0
    for k, v in toks:
        if k == 'r':
            cur.append(i); i += 1
        elif cur:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def placements(words, crib):
    """Indices de mot j où la suite des longueurs de mots correspond au mot probable."""
    L = [len(w) for w in crib]
    for j in range(len(words) - len(L) + 1):
        if all(len(words[j + t]) == L[t] for t in range(len(L))):
            yield j


VARS = {f: [(a, b, s) for a, b in itertools.product((1, -1), (1, -1)) for s in range(29 if f == 'z29' else 28)]
        for f in ('z29', 'chain')}
_AB = {f: np.array([(a, b, s) for a, b, s in VARS[f]]) for f in VARS}


def key_matrix(c, pos, p, form):
    """Toutes les variantes d'un coup : matrice (nb variantes, longueur) des morceaux de clé, ou None."""
    if form == 'z29':
        cc = np.array([c[i] for i in pos]); pp = np.array(p)
        M = 29
    else:
        us, ps = [], []
        for i, x in zip(pos, p):
            if i == 0:
                continue
            d = (c[i] - c[i - 1]) % 29
            if (d == 0) != (x == 28):
                return None
            if d == 0:
                continue
            us.append(d - 1); ps.append(x)
        cc = np.array(us); pp = np.array(ps); M = 28
    if len(cc) < 4:
        return None
    A = _AB[form]
    return (A[:, 1:2] * (cc[None, :] - A[:, 0:1] * pp[None, :] - A[:, 2:3])) % M


def quad_rows(sc, K):
    n = sc.n
    code = np.zeros((K.shape[0], K.shape[1] - n + 1), np.int64)
    for j in range(n):
        code = code * gp.N + K[:, j:K.shape[1] - n + 1 + j]
    return sc.logp[code].mean(axis=1)


def plan(sections, min_len=6):
    """Placements possibles (ne dépendent que de la structure des mots)."""
    out = []
    for name, (toks, c) in sections.items():
        words = section_words(toks)
        for phrase in CRIBS:
            for crib in crib_variants(phrase):
                flat = [x for w in crib for x in w]
                if len(flat) < min_len:
                    continue
                for j in placements(words, crib):
                    pos = [x for t in range(len(crib)) for x in words[j + t]]
                    out.append((name, phrase, j, pos, flat))
    return out


def run(sections, sc, min_len=6, pl=None):
    rows = []
    for name, phrase, j, pos, flat in (pl if pl is not None else plan(sections, min_len)):
        c = sections[name][1]
        for form in ('z29', 'chain'):
            K = key_matrix(c, pos, flat, form)
            if K is None or K.shape[1] < min_len:
                continue
            q = quad_rows(sc, K)
            i = int(q.argmax())
            rows.append((float(q[i]), name, phrase, j, pos[0], form, VARS[form][i], gp.idx_to_latin(K[i].tolist())))
    return rows


def shuffled(sections, rng):
    out = {}
    for name, (toks, c) in sections.items():
        cc = list(c); rng.shuffle(cc)
        out[name] = (toks, cc)
    return out


def main(nnull=200):
    sc = lm.Scorer(4)
    corp = gp.unsolved_corpus()
    secs = {s: corp[s] for s in gp.UNSOLVED}
    rng = np.random.default_rng(33)
    pl = plan(secs)
    obs = run(secs, sc, pl=pl)
    obs.sort(key=lambda r: -r[0])
    # nul : chiffrés mélangés ; on garde, par mot probable, le meilleur score
    by = {}
    for r in obs:
        by.setdefault(r[2], []).append(r[0])
    nmax = {ph: [] for ph in by}
    for _ in range(nnull):
        nb = {}
        for r in run(shuffled(secs, rng), sc, pl=pl):
            nb[r[2]] = max(nb.get(r[2], -9), r[0])
        for ph in nmax:
            nmax[ph].append(nb.get(ph, -9))
    import autokey
    res = []
    for ph, scores in by.items():
        best = max(scores)
        p = autokey.gumbel(best, nmax[ph])
        res.append(dict(crib=ph, placements=len(scores), meilleur=round(best, 3), nul_max=round(max(nmax[ph]), 3), p=p))
    res.sort(key=lambda r: r['p'])
    nfam = len(res)
    with open(os.path.join(OUT, 'cribs_results.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(par_crib=res, p_famille=min(1, res[0]['p'] * nfam), top=obs[:40]), f, indent=1, ensure_ascii=False,
                  default=str)
    print('placements testés :', len(obs), '| mots probables placés :', nfam)
    print('p famille (Bonferroni) :', min(1, res[0]['p'] * nfam))
    for r in res[:10]:
        print(r)
    for r in obs[:10]:
        print(r)


def controls():
    """Un faux texte contenant « WELCOME PILGRIM » et « THE PRIMES ARE SACRED », chiffré avec une clé = texte anglais
    (inconnu du test) dans une variante au hasard : le bon placement doit sortir au-dessus du nul."""
    sc = lm.Scorer(4)
    rng = np.random.default_rng(7)
    X = lm.training_indices()
    corp = gp.unsolved_corpus()
    out = []
    for trial in range(6):
        form = ('z29', 'chain')[trial % 2]
        phrase = ('WELCOME PILGRIM', 'THE PRIMES ARE SACRED', 'ALL THINGS SHOULD BE ENCRYPTED')[trial % 3]
        crib = crib_variants(phrase)[0]
        # faux texte : structure de mots de p8-14, clair = anglais, avec le mot probable au mot 20
        toks0, c_real = corp['p8-14']
        wl = [len(w) for w in section_words(toks0)]
        start = 20
        wl[start:start + len(crib)] = [len(w) for w in crib]       # on force la structure de mots au mot 20
        toks = []
        for L in wl:
            toks += [('r', 0)] * L + [('w', ' ')]
        words = section_words(toks)
        n = sum(wl)
        p = X[rng.integers(0, len(X) - n):][:n].tolist()
        pos = [x for t in range(len(crib)) for x in words[start + t]]
        for i, x in zip(pos, [x for w in crib for x in w]):
            p[i] = x
        k = X[rng.integers(0, len(X) - n):][:n].tolist()
        a, b = int(rng.choice([1, -1])), int(rng.choice([1, -1]))
        if form == 'z29':
            s = int(rng.integers(29))
            c = [int((a * x + b * y + s) % 29) for x, y in zip(p, k)]   # a·p + b·k + s
        else:
            s = int(rng.integers(28))
            c = [int(rng.integers(29))]
            for x, y in zip(p[1:], k[1:]):
                c.append(c[-1] if x == 28 else (c[-1] + 1 + (a * x + b * (y % 28) + s) % 28) % 29)
        secs = {'ctl': (toks, c)}
        pl = plan(secs)
        obs = run(secs, sc, pl=pl)
        mine = [r for r in obs if r[2] == phrase]
        best = max(mine, key=lambda r: r[0])
        nmax = []
        for _ in range(100):
            nb = [r[0] for r in run(shuffled(secs, rng), sc, pl=pl) if r[2] == phrase]
            nmax.append(max(nb) if nb else -9)
        import autokey
        out.append(dict(form=form, crib=phrase, var_vraie=(a, b, s), var_trouvee=best[6], pos_vraie=pos[0], pos_trouvee=best[4],
                        score=round(best[0], 3), nul_max=round(max(nmax), 3), p=autokey.gumbel(best[0], nmax), cle=best[7]))
        print(out[-1], flush=True)
    with open(os.path.join(OUT, 'cribs_controls.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1, ensure_ascii=False, default=str)


if __name__ == '__main__':
    controls() if '--controls' in sys.argv else main()
