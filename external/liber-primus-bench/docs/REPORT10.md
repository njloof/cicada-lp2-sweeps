# Lot 2 du chantier : alphabet caché + transformation libre par mot (23/11/2026)

Famille visée, celle que le journal public du 12/11 n'avait pas pu trancher :
dans le mot w, à la position j :  σ⁻¹(rune) = a_w · (lettre + k_j) + b_w  (mod 29)
- σ : un alphabet caché (permutation des 29 runes), le même pour tout le texte ;
- k : une clé par position dans le mot ;
- (a_w, b_w) : 812 possibilités, libres et différentes pour chaque mot.
Rien n'est déchiffré. Résultat : **famille exclue** pour un texte anglais aux vrais mots, sur le texte entier.

## 1. Test de faisabilité (`bench/lot2_power.py`)
Sur de faux textes de la taille du Liber Primus, la vraie σ bat une σ au hasard de 12 000 unités de vraisemblance,
alors que le choix de σ et de la clé n'en « coûte » que 80. L'information est donc là. Une montée locale naïve, elle,
n'y arrive pas (5 à 8 runes justes sur 29, le niveau du hasard).

## 2. Raccourci tiré du lot 1 : les 12 alphabets compatibles avec la torsion T (`bench/lot2_power12.py`) — EXCLUS
Si la torsion toutes les 6 positions est affine dans le domaine caché, alors σ ne peut être que σ_d(h) = 8 + h^d,
d premier à 28 : 12 candidats (d = 1 est l'ordre naturel). Test sans clé ni modèle de langue : sous la bonne σ, deux
occurrences du même mot du clair ont la même forme canonique.
- Liber Primus : 9 021 à 9 339 paires de même forme selon d, pour 9 188 ± 115 au hasard (z de −1,4 à +1,3).
- Faux textes chiffrés par le modèle : 16 000 à 32 000 paires. Le test a donc une puissance énorme, et il est négatif.

## 3. Trois méthodes essayées pour une σ quelconque
| méthode | résultat sur faux textes |
|---|---|
| Énumération exhaustive d'un début d'alphabet (jusqu'à 2 × 10^8 cas) + extension (`lot2_search.py`) | échec : aux tailles énumérables la bonne solution ne sort pas du bruit (z de 0 à 5 contre un maximum du bruit à +11 σ) |
| Recuit en parallèle avec modèle de langue, clé connue (`lot2_anneal.py`) | **réussite : 29 runes sur 29 en 30 s, 3 essais sur 3** |
| Recuit sur les seuls mots de 3 runes, clé (k1, k2) balayée sur ses 841 valeurs (`lot2_stage.py`) | **réussite** : σ, clé et texte clair retrouvés |

Méthode retenue (`lot2_stage.py`, noyau CUDA : un fil = une chaîne de recuit, mise à jour incrémentale du score) :
- étape A : pour chacune des 841 clés (k1, k2), des milliers de chaînes de recuit sur σ, notées sur les mots de 3 runes ;
- étape B : pour les meilleures clés, recherche de k3 sur les mots de 4 runes ; une vraie solution s'y sépare nettement.
Débit : 841 clés × 8 192 chaînes × 4 000 pas en moins de 3 minutes.

## 4. Résultat sur le Liber Primus (`lot2_final.py`, 4 orthographes du clair)
« Écart » = meilleur score de l'étape A moins la médiane des 841 clés. « Séparation » = étape B.

| orthographe | faux textes : écart / séparation | texte au hasard | **Liber Primus** |
|---|---|---|---|
| R (runique) | 427 et 469 / 1 131 et 1 282 | 141 / 135 | **137 / 160** |
| L (lettre par lettre) | 1 057 et 943 / 2 066 et 2 345 | 165 / 144 | **154 / 115** |
| T (runique sauf TH) | 940 et 962 / 1 424 et 1 976 | 150 / 112 | **144 / 173** |
| A (latin A–Z) | 845 et 1 084 / 2 294 et 2 155 | 162 / 214 | **161 / 205** |

Le Liber Primus est partout au niveau du texte au hasard, très loin des faux textes. Contrôles de l'étape A seule :
15 faux textes sur 16 retrouvés à 29 runes sur 29 (un à 25 sur 29, clé juste) une fois corrigé un arrêt anticipé qui
s'accrochait à une solution secondaire.

## 5. Ce qui est exclu, et ce qui ne l'est pas
**Exclu** : un alphabet caché unique (n'importe lequel), une transformation affine libre par mot, une clé par position
quelconque, pour un clair anglais aux vrais mots (4 orthographes), sur l'ensemble du texte.
Cela inclut les cas plus simples : décalage libre par mot, multiplicateur libre par mot, ordre naturel des runes.

**Non couvert** (mesuré sur faux textes, la méthode n'y a pas de puissance) :
- un alphabet et une clé propres à chaque section : textes trop courts (aucun faux texte de 200 à 700 mots retrouvé) ;
- des « mots » qui ne sont pas de vrais mots (texte courant découpé) : aucun faux texte retrouvé ;
- 10 % de runes de bourrage : 1 faux texte sur 4 retrouvé ;
- un alphabet du CLAIR lui aussi brouillé, ou un clair qui n'est pas de l'anglais.

## 6. Durée
Lot 2 annoncé pour 2 à 4 jours de carte graphique ; fait en 2 h 30 environ, grâce au raccourci des mots de 3 runes
et au noyau de recuit (un fil par chaîne).
