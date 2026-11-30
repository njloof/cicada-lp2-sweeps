# Lot 1 du chantier : la relation à 6 runes d'écart dans les mots (23/11/2026)

Relation étudiée : dans un même mot, c(i) + 2·c(i−6) = 24 (mod 29), soit c(i) = T(c(i−6)) avec T(x) = 24 − 2x.
Observé : 80 paires sur 1 290, pour 44,5 attendues au hasard (p ≤ 0,005 sur la famille des relations affines).
Programmes : `bench/lag6.py` (A, B, C), `bench/lag6_coding.py`, `bench/audit/lag6_*.py`. Rien n'est déchiffré.

## Ce qu'on a appris
1. **Forme du signal.** Seule la valeur 24 sort : le reste de la loi de c(i) + 2·c(i−6) est plat (χ² = 36,5 pour 27 ddl).
   Les 80 paires sont réparties sur toutes les runes, toutes les sections, toutes les positions dans le mot, avec ou sans
   coupure de ligne ; elles sont indépendantes entre elles (3 paires voisines doubles pour 2,8 attendues).
2. **Lecture la plus simple, qui colle au chiffre près.** « Dans un mot, l'alphabet de la position j + 6 est celui de la
   position j transformé par T. » Alors la relation est vraie exactement quand les deux lettres du clair sont les mêmes.
   En anglais cela arrive 6,1 à 6,7 % du temps, soit 77 à 87 paires ; on en observe 80. Simulation complète
   (6 alphabets au hasard par mot + torsion T) : 82 ± 10. Aucun paramètre n'a été ajusté.
3. **Conséquence : le clair a les fréquences d'une langue.** Le taux observé (6,2 % ± 0,7) est celui de deux lettres
   d'anglais prises au hasard ; des données aléatoires ou compressées donneraient 3,45 %. Si la relation est réelle, le texte caché est bien du texte.
4. **Ce que le signal ne dit pas.** Il ne distingue pas de vrais mots anglais (82 attendues), un texte courant découpé
   n'importe où (80) ou des lettres mélangées (79). La forme par (longueur, position) ne tranche pas (corrélation +0,16, p = 0,18).
5. **Rien d'autre dans le mot.** Recherche exhaustive sur GPU de relations linéaires entre 2, 3 ou 4 runes, écarts ≤ 8 :
   154 jeux d'écarts, jusqu'à 614 656 jeux de coefficients chacun, 20 textes nuls : le meilleur est à +3,1 σ de son propre
   nul, ce qu'on attend du maximum de 154 essais. Aucune seconde relation.
6. **Hors du mot.** Rien si on ignore les coupures de mot (227 pour 224). Un indice faible si l'espace compte pour une
   position (une coupure + 5 runes : 307 pour 254, p ≈ 6e-4), mais pas avec deux coupures (50 pour 62). Non concluant.
7. **Mécanisme « multiplication autour de la rune H (8) ».** T s'écrit (c − 8) → −2·(c − 8) : un chiffre du type
   c − 8 = a_j · u(lettre), avec a_(j+6) = −2·a_j, produirait la relation. Testé avec un codage fixe u cherché par recuit
   simulé : gain 26,3 sur le vrai texte, 20,5 ± 6,8 sur des textes nuls, 37,2 ± 9,5 sur des textes plantés. Entre les deux : ni confirmé ni exclu.
   Aucune suite simple ne donne a_(j+6) = −2·a_j pas à pas : −2 n'a pas de racine sixième modulo 29, et T n'est la puissance sixième d'aucune permutation.
8. **Ce que le modèle n'explique pas** : le manque de doublons (il en donne 450), et l'écho à 5 d'écart (73 ± 7 pour 104 observés).
   Écho à 5 et relation à 6 ne peuvent pas être deux lois exactes à la fois (cela imposerait une relation à 3 d'écart qu'on ne voit pas).
9. Curiosité, sans valeur de preuve : 3301 = 24 modulo 29. La relation s'écrit donc aussi c(i) + 2·c(i−6) = 3301 (mod 29). Une chance sur 29.

## Portée et limites
- Tout repose sur 36 paires en excès : c'est un signal à p ≈ 0,005, pas une certitude. Une dizaine d'équipes ont fait des
  centaines de tests sur ce texte ; un faux positif à ce niveau reste possible.
- Même vraie, la relation n'ouvre pas le texte : 81 % des mots ont 6 runes ou moins et ne contiennent aucune paire ;
  dans les autres, les 6 premiers alphabets de chaque mot restent libres.
- Elle fixe en revanche une contrainte pour tout mécanisme proposé : période 6 dans le mot, torsion T à chaque tour.

## Conséquence pour le lot 2
Le test du point 7 montre le problème annoncé par le journal du 12/11 : avec ~1 200 paires utiles, un modèle à 28
paramètres se sur-ajuste presque autant sur du bruit que sur un vrai texte. Avant de lancer plusieurs jours de GPU sur
« alphabet caché + règle libre par mot », il faut d'abord mesurer sur des textes plantés si la méthode peut gagner.
