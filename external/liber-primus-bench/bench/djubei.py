# -*- coding: utf-8 -*-
"""DJU BEI comme ancre : la même suite de 6 runes « DJUBEI » apparaît aux positions 6 555 et 12 950 (fin du livre).
Hypothèse : même clair chiffré deux fois avec la MÊME portion de clé. Si la clé est un texte (livre), il contient alors
un 6-gramme répété à l'écart Δ = (nombre de pas de clé entre les deux occurrences), Δ ∈ [DLO, DHI] (6 395 runes,
moins jusqu'à ~20 % de runes qui n'avancent pas la clé, plus un peu de marge).
Pour chaque livre (2 translittérations × 2 sens) : toutes les paires (o, o+Δ) où le 6-gramme de clé se répète, puis on
déchiffre localement les 60 runes avant et après la 1re occurrence et les 60 avant la 2e (la clé est contiguë dans ces
fenêtres), sous 116 formes p = a·c + b·k + s (a, b = ±1, s = 0..28), notées en quadrigrammes anglais (orthographe runique,
log-rapport en base 10 contre le hasard). Indépendant des interruptions ailleurs dans le texte.
Contrôles : --control : textes plantés (clé = un vrai livre, clair anglais, forme et décalage au hasard) -> doivent sortir ;
fenêtres au hasard (mêmes livres) -> donnent le plafond du bruit.
Usage : python djubei.py --control 40 | python djubei.py [--procs 6]     pause = fichier STOP ; reprise automatique.
Une alerte n'est PAS une solution : il faudrait re-chiffrer exactement tout le texte.
"""
import os, sys, json, time
import numpy as np
import cupy as cp

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); OUT = os.path.join(ROOT, 'campaign')
sys.path.insert(0, HERE)
STOP = os.path.join(ROOT, 'STOP')
A1, A2, AL, W = 6555, 12950, 6, 60
DLO, DHI = int(os.environ.get('DJU_DLO', 5000)), int(os.environ.get('DJU_DHI', 6600))
TAG = os.environ.get('DJU_TAG', 'djubei')

_SRC = r'''
extern "C" __global__
void scan(const unsigned char* k, const long long* h, int N, const unsigned char* C, int dlo, int dhi,
          const float* Q, float* best, int* info)
{
    int o = blockIdx.x * blockDim.x + threadIdx.x;
    if (o >= N) return;
    float bs = -1e9f; int bi = -1;
    if (o >= 60 && o + 66 <= N) {
        long long ho = h[o];
        for (int d = dlo; d <= dhi; d++) {
            int o2 = o + d;
            if (o2 + 6 > N) break;
            if (h[o2] != ho) continue;
            for (int f = 0; f < 116; f++) {
                int a = (f / 29) & 1 ? 28 : 1; int b = (f / 58) ? 28 : 1; int s = f % 29;
                float sc = 0.f;
                for (int w = 0; w < 3; w++) {
                    int kb = (w == 0) ? o - 60 : (w == 1) ? o + 6 : o2 - 60;
                    const unsigned char* cw = C + 60 * w;
                    int q = 0;
                    for (int i = 0; i < 60; i++) {
                        int p = (a * cw[i] + b * k[kb + i] + s) % 29;
                        q = (q * 29 + p) % 707281;
                        if (i >= 3) sc += Q[q];
                    }
                }
                if (sc > bs) { bs = sc; bi = d * 128 + f; }
            }
        }
    }
    best[o] = bs; info[o] = bi;
}
'''
_K = cp.RawKernel(_SRC, 'scan')


class Scanner:
    def __init__(self, windows):
        import spell
        logq = spell.tables('R')[2].astype(np.float64)
        self.Q = cp.asarray((logq + np.log10(29)).astype(np.float32))      # log-rapport contre le hasard, par quadrigramme
        self.C = cp.asarray(np.concatenate(windows).astype(np.uint8))

    def run(self, key, top=3):
        N = len(key)
        if N < DHI + 200:
            return []
        k = cp.asarray(key.astype(np.uint8)); kk = k.astype(cp.int64)
        h = cp.zeros(N, cp.int64)
        for j in range(6):
            h[:N - 5] += kk[j:N - 5 + j] * (29 ** j)
        h[N - 5:] = -1 - cp.arange(5)
        best = cp.empty(N, cp.float32); info = cp.empty(N, cp.int32)
        _K(((N + 255) // 256,), (256,), (k, h, np.int32(N), self.C, np.int32(DLO), np.int32(DHI), self.Q, best, info))
        b = cp.asnumpy(best); inf = cp.asnumpy(info)
        o = np.argsort(-b)[:top]
        return [(float(b[i]), int(i), int(inf[i] // 128), int(inf[i] % 128)) for i in o if inf[i] >= 0]


def lp_windows():
    import layout
    c = layout.layout()['c']
    assert (c[A1:A1 + AL] == c[A2:A2 + AL]).all()
    return [c[A1 - W:A1], c[A1 + AL:A1 + AL + W], c[A2 - W:A2]]


def book_keys(item):
    coll, path = item
    import campaign7
    try:
        v = campaign7.load_book(coll, path)
    except Exception:
        return path, None
    return path, v


def form_name(f):
    a = -1 if (f // 29) & 1 else 1; b = -1 if f // 58 else 1
    return 'p = %sc %s k + %d' % ('' if a > 0 else '-', '+' if b > 0 else '-', f % 29)


def control(nb):
    """Plants : faux LP (fenêtres + ancre) chiffrés par un vrai livre ; bruit : fenêtres au hasard."""
    import campaign7, spell
    rng = np.random.default_rng(3301)
    books = campaign7.book_list(); rng.shuffle(books)
    stream = spell.tables('R')[0]
    logf = open(os.path.join(OUT, 'djubei_control.log'), 'a', encoding='utf-8')
    def log(m):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + m; print(line, flush=True); logf.write(line + '\n'); logf.flush()
    plants, noise = [], []
    done = 0
    for coll, path in books:
        if done >= nb: break
        _, v = book_keys((coll, path))
        if v is None or len(v['gp']) < 30000: continue
        key = v['gp'].astype(np.int64); N = len(key); done += 1
        # bruit : fenêtres au hasard
        S0 = Scanner([rng.integers(0, 29, W) for _ in range(3)])
        r0 = S0.run(key, 1); noise.append(r0[0][0] if r0 else -1e9)
        # plant : clé au décalage o, Δ au hasard ; clair anglais ; forme au hasard ; l'ancre a le même clair et la même clé
        o = int(rng.integers(100, N - DHI - 200)); d = int(rng.integers(DLO, DHI + 1)); f = int(rng.integers(116))
        a = -1 if (f // 29) & 1 else 1; b = -1 if f // 58 else 1; s = f % 29
        key2 = key.copy(); key2[o + d:o + d + AL] = key2[o:o + AL]               # la portion de clé se répète
        p0 = int(rng.integers(0, len(stream) - 500)); P = stream[p0:p0 + 3 * W]
        # p = a c + b k + s  =>  c = a (p - b k - s)  (a = ±1 est son propre inverse)
        enc = lambda p, kk: (a * (p - b * kk - s)) % 29
        wins = [enc(P[:W], key2[o - W:o]), enc(P[W:2 * W], key2[o + AL:o + AL + W]), enc(P[2 * W:], key2[o + d - W:o + d])]
        r = Scanner(wins).run(key2, 1)
        ok = bool(r and r[0][1] == o and r[0][2] == d and r[0][3] == f)
        plants.append((r[0][0] if r else -1e9, ok))
        log('contrôle %d : bruit %.1f | planté %.1f (retrouvé exactement : %s)' % (done, noise[-1], plants[-1][0], ok))
    ps = np.array([p for p, _ in plants]); ns = np.array(noise)
    log('BILAN : bruit max %.1f (médiane %.1f) ; plantés min %.1f (médiane %.1f) ; retrouvés %d / %d'
        % (ns.max(), np.median(ns), ps.min(), np.median(ps), sum(ok for _, ok in plants), len(plants)))


def keys_mode(which, log, resf, done, donef):
    """Clés autres que les livres : suites de nombres (seq) ou fichiers de Cicada (art ; LP_TAG=art2 pour l'archive complète)."""
    import campaign7
    gen = campaign7.keys_seq() if which == 'seq' else campaign7.keys_art()
    S = Scanner(lp_windows()); out = open(resf, 'a', encoding='utf-8'); dout = open(donef, 'a', encoding='utf-8')
    nb = 0; gbest = (-1e9, None); t0 = time.time()
    log('DJU BEI clés %s : Δ %d..%d' % (which, DLO, DHI))
    for name, variants in gen:
        if os.path.exists(STOP):
            log('pause demandée (fichier STOP)'); return
        if name in done:
            continue
        rec = {'cle': name, 'r': {}}
        for conv, v in variants.items():
            v = np.asarray(v)
            if v.dtype.kind not in 'iu' or v.size == 0 or v.max() >= 29:
                continue
            for sens in ('fwd', 'rev'):
                key = v if sens == 'fwd' else v[::-1].copy()
                r = S.run(key.astype(np.uint8), 3); rec['r'][str(conv) + '|' + sens] = r
                if r and r[0][0] > gbest[0]:
                    gbest = (r[0][0], (name, conv, sens, r[0]))
        out.write(json.dumps(rec) + chr(10)); out.flush(); dout.write(name + chr(10)); dout.flush(); nb += 1
        if nb % 200 == 0:
            log('  %d clés | meilleur %.1f %s | %.0f s' % (nb, gbest[0], gbest[1], time.time() - t0))
    log('fin de passe : %d clés ; meilleur %.1f %s' % (nb, gbest[0], gbest[1]))


def main():
    from multiprocessing import Pool
    import campaign7
    procs = int(sys.argv[sys.argv.index('--procs') + 1]) if '--procs' in sys.argv else 6
    resf = os.path.join(OUT, TAG + '.jsonl'); donef = os.path.join(OUT, TAG + '.done')
    done = set(open(donef, encoding='utf-8').read().splitlines()) if os.path.exists(donef) else set()
    logf = open(os.path.join(OUT, TAG + '.log'), 'a', encoding='utf-8')
    def log(m):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + m; print(line, flush=True); logf.write(line + '\n'); logf.flush()
    if '--keys' in sys.argv:
        return keys_mode(sys.argv[sys.argv.index('--keys') + 1], log, resf, done, donef)
    if os.path.exists(STOP):
        log('fichier STOP présent : rien à faire'); return
    books = [b for b in campaign7.book_list() if b[1] not in done]
    log('DJU BEI : %d livres à faire (%d déjà faits), Δ %d..%d, 116 formes' % (len(books), len(done), DLO, DHI))
    S = Scanner(lp_windows())
    out = open(resf, 'a', encoding='utf-8'); dout = open(donef, 'a', encoding='utf-8')
    t0 = time.time(); nb = 0; gbest = (-1e9, None)
    with Pool(procs) as pool:
        def bounded(n=192):   # par paquets : imap_unordered seul accumule les résultats en mémoire (fuite de 12 Go le 28/11)
            for i in range(0, len(books), n):
                yield from pool.imap_unordered(book_keys, books[i:i + n], chunksize=2)
        for path, v in bounded():
            if os.path.exists(STOP):
                log('pause demandée (fichier STOP)'); pool.terminate(); break
            if v is not None:
                rec = {'livre': path, 'r': {}}
                for conv in ('gp', 'letters'):
                    for sens in ('fwd', 'rev'):
                        key = v[conv] if sens == 'fwd' else v[conv][::-1].copy()
                        r = S.run(key, 3)
                        rec['r'][conv + '|' + sens] = r
                        if r and r[0][0] > gbest[0]:
                            gbest = (r[0][0], (path, conv, sens, r[0]))
                out.write(json.dumps(rec) + '\n'); out.flush()
            dout.write(path + '\n'); dout.flush(); nb += 1
            if nb % 500 == 0:
                el = time.time() - t0
                log('  %d / %d livres | meilleur score %.1f %s | reste ~%.1f h' % (nb, len(books), gbest[0], gbest[1], el / nb * (len(books) - nb) / 3600))
    log('fin de passe : %d livres ; meilleur %.1f %s' % (nb, gbest[0], gbest[1]))


if __name__ == '__main__':
    if '--control' in sys.argv:
        control(int(sys.argv[sys.argv.index('--control') + 1]))
    else:
        main()
