# Campagne 8 : quatre pistes sans livre (23/11)

Après la campagne 7, les livres sont abandonnés : le chiffré est plat et 93 000 livres n'ont rien donné.
Quatre pistes jamais testées ici, dans l'ordre demandé. Une alerte n'est PAS une solution.

## Piste 1 : audit de la mise en page (`bench/layout.py`) — rien de cryptographique, un effet typographique expliqué
Aucune hypothèse sur la clé. 12 956 runes, 2 900 mots, 594 lignes, 55 pages (les débuts de ligne sont identiques
dans les transcriptions de relikd et de cicada-solvers, vérifié rune par rune).

| test | résultat |
|---|---|
| T1 : où tombent les 86 doublons (frontière de mot, de ligne, de page ; position et longueur du mot) | comme des paires au hasard (p de 0,26 à 1) |
| T2 : la clé recommence-t-elle à chaque mot ? | non (p 0,69 à 0,73) |
| T2 : … à chaque ligne ? | non sur les incréments (p 0,30 à 0,51) ; léger sur les runes (p = 0,009 : effet ci-dessous) |
| T3 : runes et incréments selon la position dans le mot, la longueur du mot, la phrase, la page | rien (16 tests ; p ≥ 0,06 avec un nul par décalage circulaire) |
| T3 : runes selon la position dans la LIGNE | **oui** : la 1re rune de chaque ligne n'est pas au hasard (χ² = 82 pour 28 attendu ; p < 0,0003) |
| T4 : mots chiffrés répétés | comme au hasard (p 0,03 à 1, plusieurs tests) |

Contrôles : une clé qui recommence à chaque mot ou à chaque ligne est détectée (p < 0,001) ; une clé spéciale au début des lignes aussi.

**L'effet « 1re rune de ligne » est typographique, pas cryptographique :**
- 420 lignes sur 594 commencent au milieu d'un mot : les lignes sont pleines et coupées n'importe où.
- Une rune large qui ne tient plus en fin de ligne passe à la ligne suivante. Les runes larges sont donc en excès en début de ligne
  (ᛠ EA 38 au lieu de 20, ᛈ P 33, ᛞ D 32) et les étroites en défaut (ᚱ R 6, ᛁ I 9).
- Preuve : la largeur de chaque rune a été estimée par la longueur des lignes pleines (moindres carrés ; les deux moitiés des lignes
  donnent les mêmes largeurs, corrélation 0,98 ; ᛁ la plus étroite 0,46, ᛠ la plus large 1,73). Le modèle « une rune commence
  une ligne en proportion de sa fréquence × sa largeur » ramène le χ² de 78,7 à 36,8 (28 ddl), et de 46,3 à 25,6 sur des lignes
  qui n'ont pas servi à estimer les largeurs. Corrélation largeur / excès : 0,74.
- Le reste de la ligne, les mots, les phrases et les pages ne montrent rien.
- Les pages résolues ne montrent pas l'effet (157 lignes, 57 % de coupures dans les mots) ; échantillon plus petit, à garder en tête.

Conclusion : la mise en page ne porte pas d'information de chiffrement visible. Effet de bord utile : on connaît la largeur relative des 29 runes.

## Piste 2 : lecture « multiplicative » — déjà couverte en grande partie, le reste testé avec la piste 3
- Avec un alphabet QUELCONQUE, multiplier ou additionner revient au même pour notre détecteur : l'IoC conditionnel regroupe
  les positions par valeur de clé et ne regarde que l'égalité des symboles. Toute règle « pour une valeur de clé fixée, chaque
  lettre donne un symbole différent » est couverte (produit mod 29, puissance mod 29, etc.). Les campagnes 3 et 7 (livres,
  suites de nombres, données de Cicada) couvraient donc déjà le produit.
- Seul cas neuf : l'alphabet Gematria FIXE avec une clé numérique. Il est testé dans la piste 3 (variantes « mult » :
  c = (p + 1 + s) · k^(±1) mod 29 sur les runes, et Δ = ((p + s) mod 28 + 1) · k^(±1) mod 29 sur les incréments).

## Piste 3 : suites OEIS au début des pages et des sections (`bench/starts.py`) — NÉGATIF
- Fichier `stripped.gz` de oeis.org (téléchargé le 23/11, lu comme donnée) : 278 410 suites d'au moins 24 termes
  (jusqu'à 128 termes gardés, réduits mod 812 = 28 × 29), + les 38 suites de seqlib ; 277 556 distinctes.
- Hypothèse : comme la clé « totient des premiers » d'une page résolue, la suite commence au début d'une page ou d'une section
  (55 débuts), au terme 0, 1 ou 2. 684 variantes : additive ou multiplicative ; z29 (F normal ou F laissé en clair) ou chaînée
  (doublon sauté ou consommé). Jusqu'à 120 runes déchiffrées, notées en quadrigrammes dans les 4 orthographes (R, L, T, A).
- Noyau GPU : 1 fil par (suite, début, t0), 684 variantes en boucle ; vérifié identique au calcul CPU (0 écart sur 160).
  4 min 20 s pour les 277 556 suites (5,7 × 10^10 déchiffrements).
- Contrôles (`starts_controls.json`) : un début de page remplacé par de l'anglais chiffré avec une suite OEIS au hasard ressort à
  z = 7,8 à 11,7 (bruit ≈ 5 sur 20 000 suites), au bon début ; 5 fois sur 8 la bonne suite est en tête, les 3 autres fois des
  suites équivalentes trouvent le même texte.
- Résultat :

| orthographe | meilleur z réel | maximum des 5 chiffrés mélangés |
|---|---|---|
| R | 5,86 | 5,50 · 5,41 · 5,24 · 5,58 · 5,83 |
| L | 5,72 | 5,12 · 5,24 · 5,47 · 5,15 · 5,54 |
| T | 5,82 | 5,37 · 5,56 · 5,14 · 5,24 · 5,61 |
| A | 5,26 | 6,22 · 5,97 · 5,56 · 5,76 · 5,92 |

  Le meilleur réel est au niveau des maxima du bruit (p ≈ 0,05 à 0,12 avant correction pour les 4 orthographes).
  Il vient d'une suite courte (A189737, 26 termes) : 26 runes déchiffrées, « AEFAEOETMTWOYOUSHISSUMHAEMJUST ». Ce n'est
  pas de l'anglais ; quelques mots courts (YOU, JUST) ne prouvent rien. Les suivants sont du même type. **Négatif.**

## Piste 4 : clés fabriquées par hachage (`bench/hashkeys.py`) — NÉGATIF
- Graines : 4 384 (mots probables, phrases et mots des pages résolues, chaînes de Cicada, hachage de la dernière page,
  entiers 0 à 3301), en 4 formes (telle quelle, majuscules, minuscules, sans espaces).
- 12 fonctions (md5, sha1, sha224, sha256, sha384, sha512, sha512_256, sha3_256, sha3_512, blake2b, blake2s, ripemd160)
  × 3 façons de prolonger (haché itéré sur les octets, sur l'hexadécimal, compteur) + shake_128 / shake_256 :
  166 592 flux de 16 384 octets, lus de 3 façons (octet mod 29, mod 28, chiffres hexadécimaux) : 499 776 clés.
  Whirlpool n'est pas disponible dans Python ici : non testé.
- Détecteur de la campagne 7 (blocs de 300, glissement ±1, alphabet quelconque), pour une clé qui commence au début du
  texte ou de chaque section (décalages 0 à 1 023). Nouveau noyau GPU par lots de 384 clés : 26 min (calcul partagé).
- Contrôles (`hashkeys_controls.json`) : 6/6, la vraie clé en tête (clé continue : z = 15,6 à 31,7 contre ≤ 3,8 ;
  clé qui recommence à chaque section : somme 68 à 127 contre ≤ 40), même avec 1 interruption pour 300 runes.
- Résultat : clé continue, z max 4,91 (formes chaînée sautée), 4,55, 4,66 ; somme par section : max 43,9 pour une moyenne
  de 30,4 ± 6,3 (z = 2,2). **Négatif.**

## Bilan de la campagne 8
Quatre pistes testées, aucune piste nouvelle. Exclu en plus :
- une clé liée à la mise en page (mot, ligne, page, phrase) ;
- une suite OEIS (≥ 24 termes) qui commence au début d'une page ou d'une section, alphabet Gematria, somme ou produit ;
- un flux haché (12 fonctions, 4 384 graines) qui commence au début du texte ou des sections.
Limites : suites OEIS au-delà de 128 termes non vues (fichier « stripped ») ; Whirlpool absent ; graines limitées à notre liste.
