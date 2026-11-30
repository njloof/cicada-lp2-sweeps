# -*- coding: utf-8 -*-
"""Télécharge les livres de la campagne A depuis le miroir Project Gutenberg (gutenberg.pglaf.org).

Lot 1 (~300) : religion, occultisme, mystique, philosophie (sujets, rayons, cote LoC B*) + textes cités
               autour de Cicada, triés par popularité.
Lot 2 (5000) : livres anglais les plus téléchargés, hors lot 1.
Reprise : les fichiers déjà présents sont sautés. En-têtes/licence Gutenberg retirés.
Manifeste : corpora/_meta/manifest.csv. Fin : corpora/_meta/DOWNLOAD_DONE.
"""
import csv, os, re, sys, tarfile, time, hashlib, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORP = os.path.join(ROOT, 'corpora')
META = os.path.join(CORP, '_meta')
MIRROR = 'https://gutenberg.pglaf.org/cache/epub/%d/pg%d.txt'
UA = 'Mozilla/5.0 (research corpus fetcher)'
N1, N2 = 300, 5000

THEME = re.compile(r'religio|bible|occult|mystic|theosoph|hermet|magic|kabbal|cabal|gnostic|philosoph|ethic|'
                   r'metaphysic|alchem|esoteric|spiritual|buddh|hindu|tao|koran|sacred|mytholog|freemason|'
                   r'rosicruc|astrolog|christian|theolog|scriptur|upanishad|vedas|zen|stoic', re.I)
NAMED = re.compile(r'marriage of heaven and hell|mabinogion|self-reliance|kybalion|hermetica|book of enoch|'
                   r'occult philosophy|leviathan|tao te ching|meditations|thus spake zarathustra', re.I)


def downloads():
    cache = os.path.join(META, 'downloads.csv')
    if os.path.exists(cache):
        return {int(a): int(b) for a, b in csv.reader(open(cache))}
    d = {}
    with tarfile.open(os.path.join(META, 'rdf-files.tar.bz2'), 'r:bz2') as t:
        for m in t:
            if not m.isfile():
                continue
            mm = re.search(r'pg(\d+)\.rdf$', m.name)
            if not mm:
                continue
            x = re.search(rb'<pgterms:downloads[^>]*>(\d+)<', t.extractfile(m).read())
            if x:
                d[int(mm.group(1))] = int(x.group(1))
    with open(cache, 'w', newline='') as f:
        csv.writer(f).writerows(sorted(d.items()))
    return d


def select():
    dl = downloads()
    books = []
    for r in csv.DictReader(open(os.path.join(META, 'pg_catalog.csv'), encoding='utf-8')):
        if r['Type'] != 'Text' or r['Language'] != 'en':
            continue
        i = int(r['Text#'])
        r['dl'] = dl.get(i, 0)
        books.append((i, r))
    books.sort(key=lambda t: -t[1]['dl'])
    lot1, names = [], set()
    for b in books:                       # le plus populaire pour chaque texte nommé, une seule fois
        m = NAMED.search(b[1]['Title'])
        if m and m.group(0).lower() not in names:
            names.add(m.group(0).lower()); lot1.append(b)
    for b in books:
        if len(lot1) >= N1:
            break
        r = b[1]
        if b not in lot1 and (THEME.search(r['Subjects'] + ' ' + r['Bookshelves']) or r['LoCC'].startswith('B')):
            lot1.append(b)
    ids1 = {b[0] for b in lot1}
    lot2 = [b for b in books if b[0] not in ids1][:N2]
    return lot1, lot2


def strip_pg(text):
    s = re.search(r'\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG[^\n]*\n', text)
    e = re.search(r'\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG', text)
    return text[s.end() if s else 0: e.start() if e else len(text)]


FAST = 'http://www.mirrorservice.org/sites/ftp.ibiblio.org/pub/docs/books/gutenberg/%s%d/%d%s'


def _fast_urls(i):
    d = '/'.join(str(i)[:-1]) + '/' if i >= 10 else '0/'
    return [FAST % (d, i, i, suf) for suf in ('-0.txt', '.txt', '-8.txt')]


def _get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    raw = urllib.request.urlopen(req, timeout=60).read()
    if url.endswith('-8.txt'):
        return raw.decode('latin-1')
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:          # anciens .txt non anglais en latin-1
        return raw.decode('latin-1')


def fetch(job):
    """Miroir rapide (mirrorservice.org, ancienne arborescence) d'abord, puis le miroir pglaf."""
    lot, i = job
    path = os.path.join(CORP, lot, '%d.txt' % i)
    if os.path.exists(path):
        return 'skip'
    for attempt in range(4):
        text, missing = None, 0
        for url in _fast_urls(i) + [MIRROR % (i, i)]:
            try:
                text = _get(url); break
            except Exception as e:
                if '404' in str(e):
                    missing += 1
        if text is not None:
            tmp = path + '.part'
            open(tmp, 'w', encoding='utf-8').write(strip_pg(text))
            os.replace(tmp, path)
            time.sleep(0.1)
            return 'ok'
        if missing == 4:
            return 'absent'
        time.sleep(5 * (attempt + 1))
    return 'erreur'


def main():
    lot1, lot2 = select()
    with open(os.path.join(META, 'manifest.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['lot', 'id', 'downloads', 'title', 'authors'])
        for lot, L in (('lot1', lot1), ('lot2', lot2)):
            for i, r in L:
                w.writerow([lot, i, r['dl'], r['Title'], r['Authors']])
    print('lot1 %d livres, lot2 %d livres' % (len(lot1), len(lot2)), flush=True)
    jobs = [('lot1', i) for i, _ in lot1] + [('lot2', i) for i, _ in lot2]
    for lot in ('lot1', 'lot2'):
        os.makedirs(os.path.join(CORP, lot), exist_ok=True)
    stats = {}
    with ThreadPoolExecutor(2) as ex:
        for n, res in enumerate(ex.map(fetch, jobs), 1):
            stats[res] = stats.get(res, 0) + 1
            if n % 200 == 0:
                print(n, stats, flush=True)
    print('fini', stats, flush=True)
    open(os.path.join(META, 'DOWNLOAD_DONE'), 'w').write(repr(stats))


def main_lot3():
    """Lot 3 (campagne 4) : TOUS les autres livres anglais (type Text) du catalogue, par popularité.
    Manifeste : corpora/_meta/manifest3.csv. Fin : corpora/_meta/DOWNLOAD3_DONE."""
    have = {int(r['id']) for r in csv.DictReader(open(os.path.join(META, 'manifest.csv'), encoding='utf-8'))}
    dl = downloads()
    books = []
    for r in csv.DictReader(open(os.path.join(META, 'pg_catalog.csv'), encoding='utf-8')):
        if r['Type'] == 'Text' and r['Language'] == 'en' and int(r['Text#']) not in have:
            books.append((int(r['Text#']), r))
    books.sort(key=lambda t: -dl.get(t[0], 0))
    with open(os.path.join(META, 'manifest3.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['lot', 'id', 'downloads', 'title', 'authors'])
        for i, r in books:
            w.writerow(['lot3', i, dl.get(i, 0), r['Title'], r['Authors']])
    print('lot3 %d livres' % len(books), flush=True)
    os.makedirs(os.path.join(CORP, 'lot3'), exist_ok=True)
    stats = {}
    with ThreadPoolExecutor(4) as ex:
        for n, res in enumerate(ex.map(fetch, [('lot3', i) for i, _ in books]), 1):
            stats[res] = stats.get(res, 0) + 1
            if n % 500 == 0:
                print(n, stats, flush=True)
    print('fini', stats, flush=True)
    open(os.path.join(META, 'DOWNLOAD3_DONE'), 'w').write(repr(stats))


def main_lot4():
    """Lot 4 (campagne 5) : tous les livres NON anglais (type Text) du catalogue, par popularité.
    Écritures non latines retirées (la campagne les sauterait de toute façon).
    Manifeste : corpora/_meta/manifest4.csv. Fin : corpora/_meta/DOWNLOAD4_DONE."""
    have = set()
    for m in ('manifest.csv', 'manifest3.csv'):
        have |= {int(r['id']) for r in csv.DictReader(open(os.path.join(META, m), encoding='utf-8'))}
    nonlatin = {'zh', 'el', 'ja', 'he', 'bg', 'ru', 'te', 'sr', 'ar', 'fa', 'ko', 'hi', 'bn', 'iu', 'yi', 'sa', 'ta',
                'mr', 'gu', 'kn', 'ml', 'ur', 'uk', 'be', 'mk', 'ka', 'hy', 'th', 'grc', 'cop', 'chr', 'got'}
    dl = downloads()
    books = []
    for r in csv.DictReader(open(os.path.join(META, 'pg_catalog.csv'), encoding='utf-8')):
        langs = {x.strip() for x in r['Language'].split(';')}
        if r['Type'] == 'Text' and r['Language'] != 'en' and int(r['Text#']) not in have and not (langs & nonlatin):
            books.append((int(r['Text#']), r))
    books.sort(key=lambda t: -dl.get(t[0], 0))
    with open(os.path.join(META, 'manifest4.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['lot', 'id', 'downloads', 'title', 'authors', 'language'])
        for i, r in books:
            w.writerow(['lot4', i, dl.get(i, 0), r['Title'], r['Authors'], r['Language']])
    print('lot4 %d livres' % len(books), flush=True)
    os.makedirs(os.path.join(CORP, 'lot4'), exist_ok=True)
    stats = {}
    with ThreadPoolExecutor(4) as ex:
        for n, res in enumerate(ex.map(fetch, [('lot4', i) for i, _ in books]), 1):
            stats[res] = stats.get(res, 0) + 1
            if n % 500 == 0:
                print(n, stats, flush=True)
    print('fini', stats, flush=True)
    open(os.path.join(META, 'DOWNLOAD4_DONE'), 'w').write(repr(stats))


if __name__ == '__main__':
    main_lot4() if '--lot4' in sys.argv else main_lot3() if '--lot3' in sys.argv else main()
