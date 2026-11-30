# -*- coding: utf-8 -*-
"""Modèles d'orthographe du clair (audit du 22/11 : les longueurs de mots des pages non résolues ne collent pas
avec l'orthographe runique des pages résolues, mais collent mieux avec une écriture lettre par lettre).

  R : runique, comme les pages résolues (TH, NG, EA… = une rune)            -> 29 symboles, ordre Gematria
  L : lettre par lettre, runes simples seulement (K->C, V->U, Q->C, Z->S)   -> 22 symboles, ordre Gematria
  T : runique sauf TH écrit T + H                                           -> 28 symboles, ordre Gematria
  A : alphabet latin complet, A = 0 … Z = 25                                -> 26 symboles, ordre alphabétique

Chaque modèle donne : words(texte) -> liste de mots (listes d'indices), un flux d'entraînement, les unigrammes
et les quadrigrammes (log10), mis en cache. Texte d'entraînement : relikd baseline-text.txt (lu comme donnée).
"""
import os, re
import numpy as np
import gp

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
TRAIN = os.path.join(gp.RELIKD_DATA, 'baseline-text.txt')
MODELS = ('R', 'L', 'T', 'A')
LETTER_MAP = {'K': 'C', 'V': 'U', 'Q': 'C', 'Z': 'S'}
TH = gp.LETTERS.index('TH'); T_ = gp.LETTERS.index('T'); H_ = gp.LETTERS.index('H')


def word(w, model):
    """Un mot (lettres A-Z) -> liste d'indices selon le modèle."""
    w = re.sub(r'[^A-Z]', '', w.upper())
    if model == 'A':
        return [ord(ch) - 65 for ch in w]
    if model == 'L':
        return [gp.LETTERS.index(LETTER_MAP.get(ch, ch)) for ch in w]
    ix = gp.latin_to_idx(w)
    if model == 'T':
        out = []
        for x in ix:
            out += [T_, H_] if x == TH else [x]
        return out
    return ix


def words(text, model):
    return [word(w, model) for w in re.findall(r'[A-Za-z]+', text)]


def letters(ix, model):
    if model == 'A':
        return ''.join(chr(65 + x) if x < 26 else '?' for x in ix)
    return gp.idx_to_latin(ix)


_T = {}


def tables(model, n=4, alpha=0.5):
    """(flux d'entraînement, unigrammes log10 [29], quadrigrammes log10 [29^n])."""
    if model in _T:
        return _T[model]
    os.makedirs(CACHE, exist_ok=True)
    ps = os.path.join(CACHE, 'spell_%s_stream.npy' % model); pq = os.path.join(CACHE, 'spell_%s_q%d.npy' % (model, n))
    if os.path.exists(ps) and os.path.exists(pq):
        x = np.load(ps); logq = np.load(pq)
    else:
        with open(TRAIN, encoding='utf-8', errors='ignore') as f:
            x = np.array([i for w in words(f.read(), model) for i in w], dtype=np.int64)
        code = np.zeros(len(x) - n + 1, dtype=np.int64)
        for j in range(n):
            code = code * 29 + x[j:len(x) - n + 1 + j]
        counts = np.bincount(code, minlength=29 ** n).reshape(-1, 29).astype(np.float64)
        logq = np.log10((counts + alpha) / (counts.sum(1, keepdims=True) + alpha * 29)).astype(np.float32).reshape(-1)
        np.save(ps, x); np.save(pq, logq)
    f = np.bincount(x, minlength=29).astype(np.float64) + 0.5
    lu = np.log10(f / f.sum()).astype(np.float32)
    _T[model] = (x, lu, logq)
    return _T[model]


def quad(ix, model, n=4):
    """Score moyen en quadrigrammes d'une suite, ou de chaque ligne d'une matrice."""
    logq = tables(model)[2]
    K = np.atleast_2d(np.asarray(ix, dtype=np.int64))
    if K.shape[1] < n:
        return np.full(K.shape[0], np.nan)
    code = np.zeros((K.shape[0], K.shape[1] - n + 1), np.int64)
    for j in range(n):
        code = code * 29 + K[:, j:K.shape[1] - n + 1 + j]
    r = logq[code].mean(axis=1)
    return r if np.ndim(ix) > 1 else float(r[0])


if __name__ == '__main__':
    rng = np.random.default_rng(0)
    for m in MODELS:
        x, lu, _ = tables(m)
        print(m, 'runes', len(x), 'symboles utilisés', int((np.bincount(x, minlength=29) > 0).sum()),
              '| anglais %.3f' % quad(x[5000:8000], m), '| hasard %.3f' % quad(rng.integers(0, 29, 3000), m),
              '|', letters(x[:30], m))
