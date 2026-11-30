import sys, os, numpy as np
sys.path.insert(0, r'bench')
import gp
def lines(names):
    out = []
    for nm in names:
        raw = open(os.path.join(gp.PAGES, nm + '.txt'), encoding='utf-8').read()
        for ln in raw.split('\n'):
            t = gp.parse(ln)
            r = [v for k, v in t if k == 'r']
            if r:
                out.append((nm, r, sum(k == 'w' for k, v in t), sum(k == 'o' for k, v in t)))
    return out
def fit(L, label):
    # ligne pleine = largeur fixe : somme des largeurs des runes + séparateurs ≈ constante
    A = np.array([np.r_[np.bincount(r, minlength=29), nw, no] for _, r, nw, no in L], float)
    n = A[:, :29].sum(1)
    full = n >= np.percentile(n, 15)                       # on écarte les lignes courtes (fins de paragraphe)
    w, *_ = np.linalg.lstsq(A[full], np.ones(full.sum()), rcond=None)
    w = w / w[:29].mean()
    pred = A[full] @ w
    print('%s : %d lignes pleines, écart relatif des largeurs prédites %.3f' % (label, full.sum(), pred.std() / pred.mean()))
    return w
U = lines(gp.UNSOLVED)
w = fit(U, 'non résolues')
order = np.argsort(w[:29])
print('largeurs estimées (1 = moyenne) :', ' '.join('%s %.2f' % (gp.LETTERS[i], w[i]) for i in order))
print('séparateur de mot %.2f' % w[29])
# validation croisée : largeurs estimées sur une moitié des lignes, testées sur l'autre
rng = np.random.default_rng(0); idx = rng.permutation(len(U)); h1, h2 = idx[::2], idx[1::2]
w1 = fit([U[i] for i in h1], 'moitié 1'); w2 = fit([U[i] for i in h2], 'moitié 2')
print('corrélation des largeurs entre les deux moitiés : %.2f' % np.corrcoef(w1[:29], w2[:29])[0, 1])
# prédiction : P(rune r commence une ligne) ∝ fréquence(r) × largeur(r)
allc = np.concatenate([r for _, r, _, _ in U]); f = np.bincount(allc, minlength=29) / len(allc)
first = np.array([r[0] for _, r, _, _ in U])
obs = np.bincount(first, minlength=29)
for lab, ww in (('largeurs toutes lignes', w[:29]), ('largeurs moitié 1 -> lignes moitié 2', w1[:29])):
    sel = first if 'toutes' in lab else np.array([U[i][1][0] for i in h2])
    o = np.bincount(sel, minlength=29)
    e_unif = f * len(sel); e_w = f * ww / (f * ww).sum() * len(sel)
    print('%s : chi2 contre « au hasard » %.1f ; contre « largeur » %.1f (ddl 28)' % (lab, ((o - e_unif) ** 2 / e_unif).sum(), ((o - e_w) ** 2 / e_w).sum()))
print('corrélation largeur / excès en début de ligne : %.2f' % np.corrcoef(w[:29], obs / (f * len(first)))[0, 1])
# pages résolues : coupures au milieu des mots ?
for label, names in (('non résolues', gp.UNSOLVED), ('résolues', ['0_koan_1', '0_loss_of_divinity', '0_warning', '0_welcome', '0_wisdom', 'jpg107-167', 'jpg229', 'p56_an_end', 'p57_parable'])):
    tot = mid = 0
    for nm in names:
        raw = open(os.path.join(gp.PAGES, nm + '.txt'), encoding='utf-8').read()
        ls = [l for l in raw.split('\n') if any(ch in gp.R2I for ch in l)]
        for a, b in zip(ls, ls[1:]):
            tot += 1
            ea = a.rstrip()[-1:] in gp.R2I; sb = b.lstrip()[:1] in gp.R2I
            mid += ea and sb
    print('%s : %d coupures de ligne, %d au milieu d\'un mot (%.0f %%)' % (label, tot, mid, 100 * mid / tot))
