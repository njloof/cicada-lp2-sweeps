# -*- coding: utf-8 -*-
"""GATE: the bench must reproduce the 9 known Liber Primus solutions.

Each solution is given as (section, method) with the published key; the plaintext is then
compared, rune for rune, to the expected opening (published Runeglish).
Also re-encrypts each solution and checks it gives back the ciphertext exactly.
"""
import sys
import gp

# Published keys/methods (community consensus; interrupts = 1-based occurrences of F in the
# CIPHERTEXT that pass through without consuming key).
SOLUTIONS = [
    ('0_warning', 'atbash', {}, 'A WARNNG#BELIEUE NOTHNG FROM THIS BOOC.EXCEPT WHAT YOU CNOW TO BE TRUE.'),
    ('0_welcome', 'vig', {'key': 'DIVINITY', 'F': [4, 5, 6, 7, 10, 11, 14, 18, 20, 21, 25]},
     'WELCOME#WELCOME,PILGRIM,TO THE GREAT JOURNEY TOWARD THE END OF ALL THNGS.'),
    ('0_wisdom', 'plain', {}, 'SOME WISDOM#THE PRIMES ARE SACRED.THE TOTIENT FUNCTIAN IS SACRED.'),
    ('0_koan_1', 'atbash_shift', {'shift': 3}, 'A COAN#A MAN DECIDED TO GO AND STUDY WITH A MASTER.'),
    ('0_loss_of_divinity', 'plain', {},
     'THE LOSS OF DIUINITY.THE CIRCUMFERENCE PRACTICES THREE BEHAUIORS WHICH CAUSE THE LOSS OF DIUINITY.'),
    ('jpg107-167', 'vig', {'key': 'FIRFUMFERENFE', 'F': [2, 3]},
     'A COAN#DURNG A LESSON,THE MASTER EXPLAINED THE I.'),
    ('jpg229', 'plain', {}, 'AN INSTRUCTIAN#CWESTION ALL THNGS.'),
    ('p56_an_end', 'totient', {'F': [4]}, 'AN END#WITHIN THE DEEP WEB,THERE EXISTS A PAGE THAT HASHES TO#'),
    ('p57_parable', 'plain', {}, 'PARABLE#LICE THE INSTAR TUNNELNG TO THE SURFACE.'),
]


def decrypt(method, spec, c):
    skip = gp.interrupt_positions(c, gp.F, spec.get('F', []))
    if method == 'plain':
        return list(c)
    if method == 'atbash':
        return gp.atbash(c)
    if method == 'atbash_shift':
        return gp.shift(gp.atbash(c), spec['shift'])
    if method == 'vig':
        return gp.vigenere_decrypt(c, gp.latin_to_idx(spec['key']), skip)
    if method == 'totient':
        return gp.totient_decrypt(c, skip)
    raise ValueError(method)


def encrypt(method, spec, p, c_ref):
    """Inverse transform; interrupt positions are taken from the plaintext side (same positions)."""
    skip = gp.interrupt_positions(c_ref, gp.F, spec.get('F', []))
    if method == 'plain':
        return list(p)
    if method == 'atbash':
        return gp.atbash(p)
    if method == 'atbash_shift':
        return gp.atbash(gp.shift(p, -spec['shift']))
    if method in ('vig', 'totient'):
        if method == 'vig':
            key = gp.latin_to_idx(spec['key']); kf = lambda j: key[j % len(key)]
        else:
            pr = gp._primes(len(p) + 10); kf = lambda j: pr[j] - 1
        out, j = [], 0
        for i, x in enumerate(p):
            if i in skip:
                out.append(x)
            else:
                out.append((x + kf(j)) % gp.N); j += 1
        return out
    raise ValueError(method)


def main():
    ok_all = True
    for name, method, spec, expect in SOLUTIONS:
        toks, c = gp.load_page(name)
        p = decrypt(method, spec, c)
        e = gp.latin_to_idx(expect)
        ok = p[:len(e)] == e
        rt = encrypt(method, spec, p, c) == c
        ok_all &= ok and rt
        print('%-20s %-13s %4d runes  plaintext=%s  re-encrypt=%s | %s' % (
            name, method, len(c), 'OK' if ok else 'FAIL', 'OK' if rt else 'FAIL',
            gp.render(toks, p)[:70]))
        if not ok:
            print('    expected:', expect)
            print('    got     :', gp.idx_to_latin(p[:len(e)]))
    print('GATE', 'PASSED' if ok_all else 'FAILED')
    return 0 if ok_all else 1


if __name__ == '__main__':
    sys.exit(main())
