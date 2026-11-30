# Vérification indépendante : tableau des pages 49-51 (transcription relikd) -> octets -> clé secp256k1 -> adresse.
import hashlib, os
P = 2**256 - 2**32 - 977; N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798, 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
def add(a, b):
    if a is None: return b
    if b is None: return a
    if a[0] == b[0] and (a[1] + b[1]) % P == 0: return None
    l = (3 * a[0] * a[0] * pow(2 * a[1], -1, P)) % P if a == b else ((b[1] - a[1]) * pow(b[0] - a[0], -1, P)) % P
    x = (l * l - a[0] - b[0]) % P
    return (x, (l * (a[0] - x) - a[1]) % P)
def mul(k, pt=G):
    r = None
    while k:
        if k & 1: r = add(r, pt)
        pt = add(pt, pt); k >>= 1
    return r
B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
def b58check(payload):
    d = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    n = int.from_bytes(d, 'big'); s = ''
    while n: n, r = divmod(n, 58); s = B58[r] + s
    return '1' * (len(d) - len(d.lstrip(b'\0'))) + s
def addr(k, compressed=True):
    x, y = mul(k)
    pub = (b'\x02' if y % 2 == 0 else b'\x03') + x.to_bytes(32, 'big') if compressed else b'\x04' + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')
    return b58check(b'\0' + hashlib.new('ripemd160', hashlib.sha256(pub).digest()).digest())
assert addr(1) == '1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH' and addr(1, False) == '1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm', 'vecteur de test'
A = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwx'
t = open(r'untrusted\relikd_LiberPrayground\pages\p40-53.txt', encoding='utf-8').read()
rows = [l.split('\t') for l in t.split('\n') if '\t' in l]
assert len(rows) == 32 and all(len(r) == 8 for r in rows)
M = [[60 * A.index(c[0]) + A.index(c[1]) for c in r] for r in rows]
print('valeurs max', max(max(r) for r in M), '| nombre de valeurs > 255 :', sum(v > 255 for r in M for v in r))
print('adresses des 8 colonnes (32 octets, de haut en bas) :')
for j in range(8):
    k = int.from_bytes(bytes(M[i][j] for i in range(32)), 'big')
    print('  colonne %d  compressée %s   non compressée %s' % (j, addr(k % N), addr(k % N, False)))
k4 = bytes(M[i][4] for i in range(32)).hex(); print('colonne 4, clé :', k4)
# la suite ASCII 48 49 4A 4B / 4D 4E 4F et le 4C manquant
flat = [v for r in M for v in r]
print('positions des valeurs 0x48..0x4F :', {hex(v): [divmod(i, 8) for i, x in enumerate(flat) if x == v] for v in range(0x48, 0x50)})
print('--- comparaison des deux transcriptions')
import json
J = json.load(open(r'untrusted\FlareZ123_liber-primus\resources\liber-primus\lp2-grid-256.json', encoding='utf-8'))
Bf = J['bytes']; Bf = [Bf[i * 8:(i + 1) * 8] for i in range(32)] if not isinstance(Bf[0], list) else Bf
diff = [(i, j, rows[i][j], M[i][j], Bf[i][j]) for i in range(32) for j in range(8) if M[i][j] != Bf[i][j]]
print('cases différentes relikd / FlareZ :', diff)
# sensibilité : pour la colonne 4, toutes les lectures majuscule/minuscule de chaque case (une case changée à la fois)
col = [rows[i][4] for i in range(32)]
def key_of(tokens): return int.from_bytes(bytes(60 * A.index(c[0]) + A.index(c[1]) for c in tokens), 'big') % N
hits = []
for i in range(32):
    for alt in {col[i][0] + col[i][1].swapcase(), col[i][0].swapcase() + col[i][1], col[i].swapcase()}:
        if alt != col[i] and all(ch in A for ch in alt) and 60 * A.index(alt[0]) + A.index(alt[1]) < 256:
            t2 = col[:i] + [alt] + col[i + 1:]
            a = addr(key_of(t2)); hits.append((i, col[i], alt, a))
for h in hits: print('  case %2d : %s -> %s  %s' % h)
