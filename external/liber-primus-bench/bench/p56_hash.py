# -*- coding: utf-8 -*-
"""Hachages 512 bits comparés au hachage de la page 56 (Whirlpool : copie de campaign/nuit/whirlpool_scan.py, vérifiée sur 2 vecteurs)."""
import hashlib, re
E=[0x1,0xB,0x9,0xC,0xD,0x6,0xF,0x3,0xE,0x8,0x7,0x4,0xA,0x2,0x5,0x0]
R=[0x7,0xC,0xB,0xD,0xE,0x4,0x9,0xF,0x6,0x3,0x8,0xA,0x2,0x5,0x1,0x0]
Ei=[0]*16
for i,v in enumerate(E): Ei[v]=i
S=[]
for x in range(256):
    U=E[x>>4]; L=Ei[x&15]; r=R[U^L]
    S.append((E[U^r]<<4)|Ei[L^r])
def xt(a):
    a<<=1
    return a^0x11D if a&0x100 else a
M=(1<<64)-1
C=[[0]*256 for _ in range(8)]
for x in range(256):
    v1=S[x]; v2=xt(v1); v4=xt(v2); v8=xt(v4); v5=v4^v1; v9=v8^v1
    w=int.from_bytes(bytes([v1,v1,v4,v1,v8,v5,v2,v9]),'big')
    for t in range(8):
        C[t][x]=((w>>(8*t))|(w<<(64-8*t)))&M
RC=[int.from_bytes(bytes(S[8*r:8*r+8]),'big') for r in range(10)]
C0,C1,C2,C3,C4,C5,C6,C7=C
def rnd(K):
    return [C0[K[i]>>56]^C1[(K[(i-1)&7]>>48)&255]^C2[(K[(i-2)&7]>>40)&255]^C3[(K[(i-3)&7]>>32)&255]^
            C4[(K[(i-4)&7]>>24)&255]^C5[(K[(i-5)&7]>>16)&255]^C6[(K[(i-6)&7]>>8)&255]^C7[K[(i-7)&7]&255] for i in range(8)]
def whirlpool(data):
    n=len(data)
    data=data+b'\x80'
    data+=b'\x00'*((32-len(data))%64)
    data+=(n*8).to_bytes(32,'big')
    H=[0]*8
    for off in range(0,len(data),64):
        B=[int.from_bytes(data[off+8*i:off+8*i+8],'big') for i in range(8)]
        K=H[:]; st=[B[i]^K[i] for i in range(8)]
        for r in range(10):
            K=rnd(K); K[0]^=RC[r]
            st=rnd(st); st=[st[i]^K[i] for i in range(8)]
        H=[H[i]^st[i]^B[i] for i in range(8)]
    return b''.join(h.to_bytes(8,'big') for h in H)
assert whirlpool(b'').hex().upper()=="19FA61D75522A4669B44E39C1D2E1726C530232130D407F89AFEE0964997F7A73E83BE698B288FEBCF88E3E03C4F0757EA8964E59B63D93708B138CC42A66EB3"
assert whirlpool(b'abc').hex().upper()=="4E2448A4C6F486BB16B6562C73B4020BF3043E3A731BCE721AE1B303D97E6D4C7181EEBDB6C57E277D0E34957114CBD6C797FC9D95D8B582D225292076D4EEF5"
print("whirlpool self-test OK")
T=bytes.fromhex("36367763ab73783c7af284446c59466b4cd653239a311cb7116d4618dee09a8425893dc7500b464fdaf1672d7bef5e891c6e2274568926a49fb4f45132c2a8b4")
T = bytes.fromhex("36367763ab73783c7af284446c59466b4cd653239a311cb7116d4618dee09a8425893dc7500b464fdaf1672d7bef5e891c6e2274568926a49fb4f45132c2a8b4")
GWRE = re.compile(rb'\.(onion\.(to|cab|city|link|direct|nu|sh|ws|lu|rip|casa|pet|ly|gq|top|guide|lt|si|plus|dog)|tor2web\.(org|fi|io)|tor2web\.blutmagie\.de)\b')

def variants(b):
    out = {b}
    for x in list(out):
        out.add(GWRE.sub(b'.onion', x))          # réécriture de la passerelle annulée
    for x in list(out):
        out.add(x.rstrip(b'\r\n')); out.add(x.strip())
        if b'\r\n' in x: out.add(x.replace(b'\r\n', b'\n'))
        elif b'\n' in x: out.add(x.replace(b'\n', b'\r\n'))
    return out

def check(b, wlim=300000):
    """Renvoie la liste des (algo, variante) qui donnent le hachage cible (endroit ou à l'envers)."""
    hits = []; n = 0
    for v in variants(b):
        for name, f in (('sha512', lambda d: hashlib.sha512(d).digest()), ('sha3_512', lambda d: hashlib.sha3_512(d).digest()),
                        ('blake2b', lambda d: hashlib.blake2b(d).digest())) + ((('whirlpool', whirlpool),) if len(v) <= wlim else ()):
            d = f(v); n += 1
            if d == T or d[::-1] == T: hits.append((name, len(v)))
    return hits, n

if __name__ == '__main__':
    import os
    # contrôle positif : un document planté dont on connaît le hachage doit être retrouvé, même réécrit par une passerelle
    doc = b'<html>http://abcdefghijklmnop.onion/x</html>\n'
    global_T = T
    for name, f in (('sha512', lambda d: hashlib.sha512(d).digest()), ('whirlpool', whirlpool)):
        T = f(doc.strip())
        h, n = check(doc.replace(b'.onion', b'.onion.to'))
        print(name, 'contrôle positif :', h, n)
