# -*- coding: utf-8 -*-
"""Campagne A : clé courante tirée de livres, forme chaînée, alphabets quelconques.

    python campaign.py            lance ou reprend la campagne (tourne en arrière-plan, piloté par Claude)
    fichier STOP à la racine       pause propre ; relancer reprend là où on en était
    python campaign.py --report    écrit le rapport (campaign/REPORT.md)

Unité de travail (« tâche ») = 1 livre x 1 convention de translittération x 1 sens de lecture
x 1 convention de doublon x 1 section. Chaque tâche finie est écrite dans campaign/results.jsonl
(ajout + flush). À la reprise, les tâches déjà présentes sont sautées.

Livres : fichiers texte UTF-8 dans corpora/<collection>/*.txt (texte anglais, lu comme donnée).
"""
import os, sys, json, time, hashlib, re, signal
import numpy as np
import gp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CORPORA = os.path.join(ROOT, 'corpora')
OUT = os.path.join(ROOT, 'campaign')
CACHE = os.path.join(OUT, 'runes')
RESULTS = os.path.join(OUT, 'results.jsonl')
LOG = os.path.join(OUT, 'campaign.log')
STOP = os.path.join(ROOT, 'STOP')

FLAG_Z = 9.0         # au-dessus : candidat à vérifier à la main (plafond du nul ~6-7)
MIN_SECTION = 729    # p54-55 (308 runes) n'a pas la puissance : non testée, dit dans le rapport

CONVENTIONS = ('gp', 'letters')   # gp = digrammes Gematria (TH, NG, EA...) ; letters = 1 lettre = 1 rune
DIRECTIONS = ('fwd', 'rev')
DOUBLETS = ('skip', 'consume')

_stop = False


def _on_sigint(sig, frm):
    global _stop
    _stop = True
    log('pause demandée : fin de la tâche en cours puis arrêt')


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


# ---------------------------------------------------------------- livres -> runes
LETTER_MAP = {'K': 'C', 'Q': 'C', 'V': 'U', 'Z': 'S'}


_GP_MULTI = [m for m in gp.MULTI if m != 'ING']
_GP_RE = re.compile('|'.join(_GP_MULTI) + '|[A-Z]')
_GP_TOK = {t: gp.LETTERS.index(gp.ALIASES.get(t, t)) for t in _GP_MULTI + [chr(c) for c in range(65, 91)]
           if gp.ALIASES.get(t, t) in gp.LETTERS}
_LT = np.full(256, 255, np.uint8)
for _ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
    _LT[ord(_ch)] = gp.LETTERS.index(LETTER_MAP.get(_ch, _ch))


def to_runes(text, convention):
    """Texte -> runes. Même résultat que l'ancienne version (to_runes_ref), en bien plus rapide."""
    t = re.sub(r'[^A-Z]', '', text.upper())
    if convention == 'gp':
        t = t.replace('QU', 'CW')
        return np.fromiter((_GP_TOK[x] for x in _GP_RE.findall(t)), dtype=np.uint8)
    return _LT[np.frombuffer(t.encode('ascii'), np.uint8)]


def to_runes_ref(text, convention):
    t = re.sub(r'[^A-Z]', '', text.upper())
    if convention == 'gp':
        return np.array(gp.latin_to_idx(t), dtype=np.uint8)
    out = [gp.LETTERS.index(LETTER_MAP.get(ch, ch)) for ch in t]
    return np.array(out, dtype=np.uint8)


def book_runes(path, convention):
    os.makedirs(CACHE, exist_ok=True)
    raw = open(path, 'rb').read()
    h = hashlib.sha256(raw).hexdigest()[:16]
    cp_ = os.path.join(CACHE, '%s_%s.npy' % (h, convention))
    if not os.path.exists(cp_):
        np.save(cp_, to_runes(raw.decode('utf-8', 'replace'), convention))
    return h, np.load(cp_)


def list_books():
    out = []
    for coll in sorted(os.listdir(CORPORA)) if os.path.isdir(CORPORA) else []:
        d = os.path.join(CORPORA, coll)
        if os.path.isdir(d):
            out += [(coll, os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith('.txt')]
    return out


# ---------------------------------------------------------------- campagne
def done_keys():
    keys = set()
    if os.path.exists(RESULTS):
        for line in open(RESULTS, encoding='utf-8'):
            try:
                keys.add(json.loads(line)['task'])
            except Exception:
                pass   # ligne tronquée par une coupure : la tâche sera refaite
    return keys


def process_book(cp, keyscan, cfgs, prep, done, coll, path, runes):
    """Toutes les tâches d'un livre (noyau GPU v2 : 16 tâches par lancement). Renvoie le nombre de
    tâches faites, ou None si pause. runes = {convention: (hash, tableau)}."""
    n = 0
    for conv in CONVENTIONS:
        h, key = runes[conv]
        for direction in DIRECTIONS:
            todo = [(i, '%s|%s|%s|%s|%s' % (h, conv, direction, dbl, sec)) for i, (sec, dbl) in enumerate(cfgs)]
            todo = [(i, t) for i, t in todo if t not in done]
            if not todo:
                continue
            if _stop or os.path.exists(STOP):
                return None
            k = key if direction == 'fwd' else key[::-1].copy()
            t0 = time.time()
            summ = keyscan.summarize(keyscan.scan_multi(cp.asarray(k), prep))
            dt = (time.time() - t0) / len(cfgs)
            lines = []
            for i, task in todo:
                cnt, mu, sd, top = summ[i]
                if cnt < 1000:
                    rec = {'task': task, 'skipped': 'livre trop court'}
                else:
                    rec = {'task': task, 'n_offsets': cnt, 'mu': mu, 'sd': sd, 'top': top}
                    if top[0][1] >= FLAG_Z:
                        log("*** CANDIDAT z=%.1f %s (%s) offset %d : à vérifier, ce n'est PAS une solution"
                            % (top[0][1], task, os.path.basename(path), top[0][0]))
                rec.update(book=os.path.relpath(path, ROOT), collection=coll, seconds=round(dt, 3))
                lines.append(json.dumps(rec) + '\n')
            with open(RESULTS, 'a', encoding='utf-8') as f:
                f.writelines(lines); f.flush(); os.fsync(f.fileno())
            n += len(todo)
    return n


def _load(path):
    return {conv: book_runes(path, conv) for conv in CONVENTIONS}


def main():
    import cupy as cp
    import keyscan
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(OUT, exist_ok=True)
    signal.signal(signal.SIGINT, _on_sigint)
    if os.path.exists(STOP):
        os.remove(STOP)
    sections = {s: c for s, (_, c) in gp.unsolved_corpus().items() if len(c) >= MIN_SECTION}
    cfgs = [(sec, dbl) for dbl in DOUBLETS for sec in sections]
    prep = keyscan.prepare_multi([(sections[sec], dbl) for sec, dbl in cfgs])
    log('démarrage / reprise (noyau GPU v2) : %d tâches déjà faites' % len(done_keys()))
    seen, total, t0 = set(), 0, time.time()
    pool = ThreadPoolExecutor(1)       # prépare le livre suivant pendant que le GPU calcule
    while True:
        books = [b for b in list_books() if b[1] not in seen]
        if not books:
            if os.path.exists(os.path.join(CORPORA, '_meta', 'DOWNLOAD_DONE')):
                break
            if _stop or os.path.exists(STOP):
                log('en pause'); return
            time.sleep(30)
            continue
        done = done_keys()
        nxt = pool.submit(_load, books[0][1])
        for i, (coll, path) in enumerate(books):
            runes = nxt.result()
            if i + 1 < len(books):
                nxt = pool.submit(_load, books[i + 1][1])
            n = process_book(cp, keyscan, cfgs, prep, done, coll, path, runes)
            if n is None:
                log('en pause (%d tâches cette session)' % total); return
            seen.add(path); total += n
            if n:
                log('livre fini : %s/%s | %d tâches cette session, %.0f s'
                    % (coll, os.path.basename(path), total, time.time() - t0))
    log('campagne terminée')
    report()


def report():
    """Rapport : ce qui est exclu, sous quelles hypothèses, et les candidats."""
    rows = [json.loads(l) for l in open(RESULTS, encoding='utf-8') if l.strip()]
    ok = [r for r in rows if 'top' in r]
    books = sorted({r['book'] for r in ok})
    cands = [r for r in ok if r['top'][0][1] >= FLAG_Z]
    off = sum(r['n_offsets'] for r in ok)
    L = ['# Campagne A : rapport', '',
         'Généré le %s à partir de `campaign/results.jsonl`.' % time.strftime('%Y-%m-%d %H:%M'), '',
         '## Hypothèse testée',
         'Chiffrement chaîné c_i = c_{i-1} + 1 + ((σ(p_i) + τ(k_j)) mod 28) mod 29, où la clé k est un livre lu à partir '
         'd\'un décalage quelconque, et σ, τ des alphabets quelconques. Un doublon peut consommer une lettre de clé '
         'ou non. La clé est lue à l\'endroit ou à l\'envers, avec deux translittérations (digrammes Gematria / une lettre = une rune). '
         'Le décalage est libre pour chaque section.', '',
         '## Hors de portée (non exclu par cette campagne)',
         '- Section p54-55 (308 runes) : puissance insuffisante.',
         '- Clé qui saute des lettres, qui change de livre, ou qui n\'est pas un texte naturel.',
         '- Toute autre translittération, ou un texte présent dans une autre édition.',
         '- Décalages trop proches de la fin d\'un livre pour couvrir la section entière.', '',
         '## Bilan',
         '- %d livres, %d tâches, %.2e décalages testés.' % (len(books), len(ok), off),
         '- Candidats (z ≥ %.0f) : %d.' % (FLAG_Z, len(cands)), '']
    if cands:
        L.append('| z | livre | tâche | décalage |'); L.append('|---|---|---|---|')
        for r in sorted(cands, key=lambda r: -r['top'][0][1]):
            L.append('| %.1f | %s | %s | %d |' % (r['top'][0][1], r['book'], r['task'], r['top'][0][0]))
        L += ['', 'Un candidat n\'est PAS une solution : il faut retrouver σ, τ, obtenir un anglais propre, '
              'ré-encoder pour retrouver le chiffré exact, puis faire vérifier par la communauté.', '']
    L += ['## Livres exclus (aucun candidat, toutes variantes)', '']
    for b in books:
        zs = [r['top'][0][1] for r in ok if r['book'] == b]
        if max(zs) < FLAG_Z:
            L.append('- %s (z max %.1f sur %d tâches)' % (b, max(zs), len(zs)))
    open(os.path.join(OUT, 'REPORT.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('écrit', os.path.join(OUT, 'REPORT.md'))


if __name__ == '__main__':
    report() if '--report' in sys.argv else main()
