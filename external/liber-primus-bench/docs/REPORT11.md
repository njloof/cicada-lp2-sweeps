# Piste 1 (et 2) : « torsion » ou « réparation » ? (27/11/2026)

Rien n'est déchiffré. Programme : `bench/mechanisms.py` (CPU, 8 processus, 625 s). Résultats bruts : `mechanisms.json`, `mechanisms.log`.

**Règle annoncée d'avance** : un modèle est « préféré » si son facteur de Bayes approché (ABC, 1 % des tirages les plus proches)
dépasse 10 contre chacun des autres. Contrôles : faux Liber Primus de chaque modèle (100 par modèle) ; textes au hasard qui gardent seulement le taux de doublons (100).

## Méthode
- Les simulations utilisent la vraie mise en page du Liber Primus : longueurs des mots, sections et pages. Elles prennent 20 000 tirages par modèle et par orthographe du clair (R runique, L lettre par lettre).
- Le nombre de nuls par mot est ajusté sur l'histogramme des longueurs de mots. Ce même histogramme est ensuite noté à part, avec une statistique G.
- Chaque modèle est noté sur 14 statistiques :
  - doublons dans un mot et à la coupure entre deux mots ;
  - relation T aux écarts 5, 6 et 7 ;
  - égalités à 5 runes d'écart (« écho à 5 ») ;
  - mots qui contiennent au moins 2 réussites ;
  - nombre de réussites selon la longueur du mot (7, 8, 9, 10 runes et plus) ;
  - réussites qui tombent sur la dernière rune d'un mot ;
  - corrélation, page par page, entre doublons et longueur des mots ;
  - statistique G des longueurs.
- Modèles comparés :

| modèle | description |
|---|---|
| M1 torsion | lot 1 : 6 alphabets par mot, T à chaque tour, doublons évités (q 0,81), sans nul |
| M2 torsion+nul | M1, plus un nul par mot, vu par le contrôle anti-doublon |
| M3 R3 | pnotisdev : q = 1, la réparation écrit T ; nul ajouté après coup, invisible au contrôle |
| M4 R4 | pnotisdev : q = 0,81, la réparation écrit T(c(i−6)) ; nul par mot, vu par le contrôle |
| M5 R4+écho5 | M4, mais la réparation recopie c(i−5) une fois sur quatre |
| M6, M7 | M1 et M2 avec la même recopie de c(i−5), pour comparer à armes égales avec M5 |

## Résultats
| modèle | R : χ² (P) | R : ABC sur 1 400 | L : χ² (P) | L : ABC sur 1 400 |
|---|---|---|---|---|
| M1 torsion | 439 (0,000) | 0 | 31,9 (0,017) | 42 |
| M2 torsion+nul | 37,9 (0,006) | 54 | 33,0 (0,014) | 41 |
| M3 R3 | 39,3 (0,004) | 29 | 279 (0,000) | 0 |
| M4 R4 | 27,6 (0,036) | 240 | 26,7 (0,044) | 146 |
| **M5 R4+écho5** | **22,5 (0,094)** | **761** | **20,6 (0,135)** | **562** |
| M6 torsion+écho5 | 429 (0,000) | 0 | 21,3 (0,121) | 305 |
| M7 torsion+nul+écho5 | 27,8 (0,035) | 316 | 22,5 (0,092) | 304 |

**Verdict : la règle n'est pas remplie, la question n'est pas tranchée.** M5 arrive en tête, mais ne bat M7 (torsion + écho, écriture runique)
que par un facteur 2,4, et M6 (torsion + écho, écriture lettre par lettre) que par un facteur 1,8. On est loin du seuil de 10.

Contrôles :
- **Faux Liber Primus bien reconnus :**
  - écriture runique : de 58 à 83 % selon le modèle ;
  - écriture lettre par lettre : de 52 à 100 %.

  L'objectif de 70 % n'est atteint que pour une partie des modèles. Avec ces statistiques, les modèles sont donc réellement difficiles à séparer. Ce n'est pas un défaut de la méthode.
- **Textes au hasard rejetés :** de 67 à 100 %. Le rejet est plus faible pour les modèles qui ont beaucoup de liberté (M2, M5, M7).

## Ce qu'on apprend malgré tout
1. **L'écho à 5 est indispensable.** Tout modèle qui ne le produit pas est en difficulté : z = +3,6 à +3,9 et P ≤ 0,04. Ni la torsion seule, ni la réparation seule ne suffisent.
   L'écho entre en revanche aussi bien dans l'une que dans l'autre. C'est lui qui faisait gagner R4 dans les tableaux de pnotisdev.
2. **Le bourrage n'est pas obligatoire si le clair est écrit lettre par lettre.** La torsion sans aucun nul colle alors à l'histogramme des longueurs (z +0,6).
   L'argument « il faut un nul par mot » de pnotisdev ne vaut donc que pour l'écriture runique. C'est cohérent avec l'audit du 22/11, qui trouvait que les longueurs de mots vont mieux avec une écriture lettre par lettre.
3. **R3 est très défavorisé :**
   - en écriture lettre par lettre, il est exclu (facteur de Bayes ≈ 0, trop peu de doublons) ;
   - en écriture runique, il est faible.
4. **Deux petites anomalies qu'aucun modèle n'explique :**
   - la relation T à l'écart 5 est en léger déficit (59 contre 72, z −1,5) ;
   - la corrélation par page entre doublons et longueur des mots vaut +0,28 (z +1,8 partout).

   Les deux sont faibles.

## Piste 2 : la grille T (écart 1 à 12 × 0 à 4 coupures, 60 cases)
- Une seule case sort sous les 7 modèles : **écart 5 à travers une coupure de mot**, 307 réussites pour 254 attendues, p ≈ 0,001 sous chaque modèle.
  Après correction pour les 60 cases, cela donne p ≈ 0,06 : c'est **à la limite**.
- Aucun des mécanismes ne la produit.
- Les écarts 3 et 9 (fait 12) ne ressortent pas une fois les modèles pris en compte : ces deux signaux sont **fermés**.
- L'idée « l'espace entre deux mots compte parfois comme une position » reste donc possible, mais non démontrée.

## Conséquences pour la suite
- On ne sait toujours pas si les 80 runes « T » portent du clair. Un décodeur ne peut pas parier sur l'une ou l'autre lecture.
- Tout modèle futur doit produire **à la fois** la relation à 6 et l'écho à 5. Sur le texte chiffré seul, avec ces statistiques, on ne trouvera pas mieux : 80 réussites, c'est trop peu.
- Le bourrage « un nul par mot » n'est nécessaire que si le clair est en écriture runique. En écriture lettre par lettre, l'hypothèse la plus simple est **sans bourrage**.

## Suite (27/11) : l'espace compte-t-il comme une position ? (`bench/space_test.py`, `space_test.log`)
Si l'espace comptait comme une rune, la relation T et l'écho devraient reparaître aux distances virtuelles 6 et 5 à travers des coupures.
Cases prédites, annoncées avant le calcul ; la case (5, 1), qui a donné l'idée, est exclue du test :
- relation T : (4 runes, 2 coupures) et (3, 3) ;
- égalité : (4, 1), (3, 2) et (2, 3).

Ces prédictions ont été mesurées contre 5 modèles, avec 5 000 tirages chacun.

**Résultat : NÉGATIF.** La somme des z vaut −0,4 et P = 0,58 sous chacun des 5 modèles.
- T (4, 2) : 50 observées pour 62 attendues, c'est-à-dire un déficit.
- Égalité (4, 1) : 280 pour 271.

Le contrôle positif fonctionne : sur un faux texte où la mémoire traverse vraiment les coupures, la somme vaut +8,8 et le test le détecte 100 fois sur 100.
La case (5, 1) reste isolée (z +3,4). L'hypothèse « l'espace compte comme une rune » est **fermée**. Cette case est une fluctuation, ou un effet d'une autre nature.
