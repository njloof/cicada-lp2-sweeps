import sys, os, re, numpy as np
sys.path.insert(0, r'bench')
import gp, spell
SOLVED = ['0_koan_1', '0_loss_of_divinity', '0_warning', '0_welcome', '0_wisdom', 'jpg107-167', 'jpg229', 'p56_an_end', 'p57_parable']
def wl(nm): return np.array([len(w) for w in gp.words(gp.parse(open(os.path.join(gp.PAGES, nm + '.txt'), encoding='utf-8').read()))])
def stat(seqs, rng, nn=2000):
    def f(ss):
        a = np.concatenate([s[:-1] for s in ss]); b = np.concatenate([s[1:] for s in ss])
        return np.corrcoef(a, b)[0, 1], np.mean((a <= 3) & (b <= 3))
    o = f(seqs); nul = np.array([f([rng.permutation(s) for s in seqs]) for _ in range(nn)])
    return o, (o[0] - nul[:, 0].mean()) / nul[:, 0].std(), (o[1] - nul[:, 1].mean()) / nul[:, 1].std()
rng = np.random.default_rng(3)
u = [wl(s) for s in gp.UNSOLVED]; s = [wl('solved_' + x) for x in SOLVED]
for name, seqs in (('non résolu (2 900 mots)', u), ('pages résolues, clair (740 mots)', s)):
    o, z1, z2 = stat(seqs, rng); print('%-34s corrélation des longueurs voisines %+.3f (z %+.1f) ; deux mots courts de suite : z %+.1f' % (name, o[0], z1, z2))
with open(spell.TRAIN, encoding='utf-8', errors='ignore') as f:
    ws = [len(x) for x in spell.words(f.read()[:2000000], 'R')]
for a in range(0, 5):
    seg = [np.array(ws[a * 2900:(a + 1) * 2900])]; o, z1, z2 = stat(seg, rng, 500)
    print('anglais, tranche de 2 900 mots     corrélation %+.3f (z %+.1f) ; deux mots courts de suite : z %+.1f' % (o[0], z1, z2))
# avec 10 % de nuls ajoutés au hasard dans de l'anglais : la dépendance survit-elle ?
seg = np.array(ws[:2900]); seg2 = seg + rng.binomial(seg, 0.1065); o, z1, z2 = stat([seg2], rng, 500)
print('anglais + nuls (10,6 %% par rune)   corrélation %+.3f (z %+.1f) ; deux mots courts de suite : z %+.1f' % (o[0], z1, z2))
