# La famille « transformation affine libre par mot » (812 états par mot) prédit-elle trop de mots chiffrés IDENTIQUES ?
# Deux occurrences d'un même mot du clair tombent sur le même mot chiffré 1 fois sur 812. Compte des paires de mots
# chiffrés identiques (longueur >= 3) : vrai texte, textes au hasard, faux textes anglais chiffrés par la famille.
import sys, numpy as np
from collections import Counter
sys.path.insert(0, r'bench')
import layout, randomness, spell
L = layout.layout(); c = L['c']; n = len(c); wst = L['wst']
def rep(words, lo=3):
    return sum(v * (v - 1) // 2 for v in Counter(tuple(w) for w in words if len(w) >= lo).values())
def words_of(cc): return [cc[a:b].tolist() for a, b in zip(wst, np.r_[wst[1:], n])]
real = rep(words_of(c))
rng = np.random.default_rng(3); secs = randomness.sections()
nul = [rep(words_of(np.concatenate(randomness.synth(secs, 86 / (n - 9), rng)))) for _ in range(300)]
print('mots chiffrés identiques (>= 3 runes) : réel %d paires | hasard %.1f ± %.1f (max %d)' % (real, np.mean(nul), np.std(nul), max(nul)))
with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
    ws = spell.words(f.read()[:6000000], 'R')
for label, nstates in (('affine libre par mot (812 états)', 812), ('2 700 états par mot', 2700), ('400 états', 400)):
    out = []
    for _ in range(200):
        o = int(rng.integers(0, len(ws) - 2900)); plain = ws[o:o + 2900]
        st = rng.integers(0, nstates, 2900)
        out.append(rep([tuple(w) + (int(s),) for w, s in zip(plain, st)], lo=4))     # même mot ET même état = même mot chiffré
    print('  anglais, %-34s : %.1f ± %.1f paires dues aux répétitions du clair (à ajouter au hasard)' % (label, np.mean(out), np.std(out)))
# le même calcul si le clair a la répartition de longueurs du LP (mots plus longs) : anglais sans THE / OF / AND / TO
drop = {tuple(spell.word(x, 'R')) for x in ('THE', 'OF', 'AND', 'TO')}
ws2 = [w for w in ws if tuple(w) not in drop]
out = []
for _ in range(200):
    o = int(rng.integers(0, len(ws2) - 2900)); plain = ws2[o:o + 2900]; st = rng.integers(0, 812, 2900)
    out.append(rep([tuple(w) + (int(s),) for w, s in zip(plain, st)], lo=4))
print('  anglais sans THE/OF/AND/TO, 812 états                 : %.1f ± %.1f' % (np.mean(out), np.std(out)))
