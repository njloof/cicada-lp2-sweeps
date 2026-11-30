# -*- coding: utf-8 -*-
"""Idée 3 : les données de Cicada elles-mêmes comme clés.

Sources (lues comme DONNÉES, rien n'est exécuté) :
  - untrusted/FlareZ123_liber-primus/resources/**  : fichiers des énigmes 2012-2016 (chaînes hexadécimales des onions,
    fichiers binaires de 2013, messages signés, textes des livres-codes, images du Liber Primus…) ;
  - untrusted/relikd_LiberPrayground/pages/*.jpg     : octets bruts des images des pages.
Chaque fichier donne plusieurs clés (l'alphabet de clé τ est quelconque, mais il faut au plus 29 symboles) :
  b29, b28      : octets modulo 29, modulo 28
  gp, letters   : lettres du texte (deux translittérations), si c'est du texte
  nib           : chiffres hexadécimaux (0..15) des longues suites hexadécimales
  hb29, hb28    : ces suites décodées en octets, modulo 29 / 28
  dec           : chiffres décimaux des longues suites de chiffres
  num29, num28  : les nombres isolés du texte (listes de longueurs de mots, codes de livre…), modulo 29 / 28
keys() -> itérateur de (nom, {variante: np.uint8})
"""
import os, re, hashlib
import numpy as np
import gp

ROOTS = [os.path.join(gp.UNTRUSTED, 'FlareZ123_liber-primus', 'resources'),
         os.path.join(gp.UNTRUSTED, 'relikd_LiberPrayground', 'pages')]
# archive complète de Cicada (2012-2017) + dépôt rtkd : campagne « art2 »
ROOTS2 = os.environ['LP_ROOTS'].split(';') if os.environ.get('LP_ROOTS') else [os.path.join(gp.UNTRUSTED, 'krisyotam_cicada3301'), os.path.join(gp.UNTRUSTED, 'rtkd_iddqd')]
MAXB = int(os.environ.get('LP_MAXB', 8 << 20))
MINK = 2500


def variants(raw):
    out = {}
    b = np.frombuffer(raw[:MAXB], np.uint8)
    out['b29'] = (b % 29).astype(np.uint8); out['b28'] = (b % 28).astype(np.uint8)
    printable = sum(32 <= x < 127 or x in (9, 10, 13) for x in raw[:20000]) / max(1, len(raw[:20000]))
    if printable > 0.9:
        from campaign import to_runes
        text = raw[:MAXB].decode('utf-8', 'replace')
        for conv in ('gp', 'letters'):
            try:
                out[conv] = to_runes(text, conv)
            except Exception:
                pass
        hx = ''.join(re.findall(r'[0-9a-fA-F]{32,}', text))
        if len(hx) >= MINK:
            out['nib'] = np.array([int(ch, 16) for ch in hx], np.uint8)
            hb = np.frombuffer(bytes.fromhex(hx[:len(hx) // 2 * 2]), np.uint8)
            out['hb29'] = (hb % 29).astype(np.uint8); out['hb28'] = (hb % 28).astype(np.uint8)
        nums = re.findall(r'(?<![\w.])\d{1,9}(?![\w.])', text)      # listes de nombres (longueurs de mots, codes de livre...)
        if len(nums) >= MINK:
            nv = np.array([int(x) for x in nums], np.int64)
            out['num29'] = (nv % 29).astype(np.uint8); out['num28'] = (nv % 28).astype(np.uint8)
        dg = ''.join(re.findall(r'\d{32,}', text))
        if len(dg) >= MINK:
            out['dec'] = np.array([int(ch) for ch in dg], np.uint8)
    return {k: v for k, v in out.items() if len(v) >= MINK}


def files(roots=None):
    seen = set()
    for root in (roots or ROOTS):
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d != '.git']
            for f in sorted(fn):
                p = os.path.join(dp, f)
                if f.endswith('.txt') and 'pages' in root:
                    continue
                try:
                    raw = open(p, 'rb').read()
                except OSError:
                    continue
                if len(raw) < MINK:
                    continue
                h = hashlib.sha256(raw).hexdigest()
                if h in seen:
                    continue
                seen.add(h)
                yield os.path.relpath(p, gp.UNTRUSTED).replace('\\', '/'), raw


def keys(roots=None):
    for name, raw in files(roots):
        v = variants(raw)
        if v:
            yield name, v


if __name__ == '__main__':
    n = tot = 0
    for name, v in keys():
        n += 1; tot += sum(len(x) for x in v.values())
        if n <= 12:
            print(name, {k: len(x) for k, x in v.items()})
    print(n, 'fichiers,', tot, 'symboles de clé au total')
