# Pistes suivantes (27/11/2026)

Rien n'est déchiffré. Ce document propose les prochains tests, classés par (chance de faire avancer) × (nouveauté) / coût.
Il s'appuie sur CHANTIER.md, NOTES.md, BILAN.md, NUIT.md, les REPORT*.md, RAPPORT_P56.md, les inventaires et, surtout, une
relecture des dépôts clonés dans `untrusted/` (données seulement, rien d'exécuté). Une recherche web n'a rien trouvé de plus récent ni de plus complet que ces dépôts.

## 0. Ce qu'il faut savoir avant de choisir

### 0.1 Un résultat d'une autre équipe qui manque dans CHANTIER.md
pnotisdev (phase 57, `untrusted/pnotisdev_cicada3301/work/log/phase57_mechanism.md`, 500 simulations par règle) explique
**à la fois** le manque de doublons, la relation à 6 et l'allongement des mots par une règle en deux parties, appelée « R4 » :
- quand une rune allait répéter la précédente, le chiffreur la remplace (dans 81 % des cas) par T(c(i−6)) = 24 − 2·c(i−6),
  si la rune 6 places avant est dans le même mot. **La rune ainsi écrite ne porte pas de lettre du clair** (c'est une « réparation ») ;
- une rune de bourrage, au plus une par mot, dans environ 45 % des mots, à une place quelconque du mot.
R4 passe 9 statistiques à la fois (p = 0,64). Les règles à bourrage **par rune** (comme « 10 % n'importe où ») sont rejetées
par l'histogramme des longueurs de mots (écart z = +6,3). Leur recherche avec ce modèle (1 439 suites de nombres, une fenêtre) est négative.

Notre lot 1 explique la même relation autrement : « l'alphabet de la position j+6 est celui de j tourné par T », donc une
réussite veut dire **deux lettres du clair égales** (le clair est conservé). Les deux lectures donnent le même compte (80).
**Personne n'a encore départagé ces deux lectures.** Or tout décodeur futur dépend de ce choix.

### 0.2 Vérifications rapides faites pour ce document (CPU, quelques minutes ; scripts dans `campaign/pistes_verifs/`)
| vérification | résultat |
|---|---|
| Fuite de la relation T de l'écart 6 vers l'écart 7, si le bourrage est ajouté APRÈS le chiffrement (`chk1.py`, `chk5.py`) | Liber Primus : excès −3 à l'écart 7. Lecture « torsion » + 10 % de bourrage par rune : +12 à +14 attendus (σ ≈ 5). Torsion + un nul dans 45 % des mots : +8 ± 8. Sans bourrage : 0. **La torsion n'aime pas le bourrage** (≈ 2,5 σ pour le bourrage par rune, ≈ 1,5 σ pour le bourrage par mot). pnotisdev a fait le même calcul pour sa règle R3 (34,5 attendues contre 22, −1,8 σ). |
| Taux de doublons et longueur moyenne des mots, page par page (55 pages) (`chk2.py`) | corrélation +0,25 ; p = 0,049 (5 000 tirages, unilatéral). Fenêtre « T7 » (positions 2 787-4 436, 3 doublons au lieu de 11) : mots de 4,33 runes contre 4,49 ailleurs. Va dans le sens « doublons et runes en trop ont une cause commune ». Faible. **Jamais calculé ailleurs** (pnotisdev phase 63 regarde les trois séries séparément). |
| Une « rune indicatrice » en tête ou en fin de mot qui fixerait l'alphabet du mot (`chk4.py`) | Négatif : 1re × 2e rune, avant-dernière × dernière, toutes paires voisines dans le mot : au niveau d'un hasard qui garde le manque de doublons (p 0,27 ; 0,35 ; 0,57). L'écart apparent avec un nul naïf venait seulement des doublons. |

### 0.3 Conséquence immédiate pour `lot2_mix.py`
Le modèle en cours (« ~10 % de bourrage n'importe où ») est le modèle **par rune**, déjà défavorisé par deux faits indépendants :
la forme de l'histogramme des longueurs (pnotisdev, z = +6,3) et l'absence de fuite à l'écart 7 (ci-dessus). Quel que soit
le résultat de l'orthographe runique, il ne faut pas étendre ce modèle. S'il fallait le refaire, ce serait avec « au plus un nul par mot » (piste 3).

---

## Piste 1 — Départager « torsion » (clair conservé) et « réparation » (rune perdue)  ★ recommandée
**Idée.** Deux mécanismes expliquent la relation c(i) + 2·c(i−6) = 24 : notre torsion (lot 1 : la réussite marque deux
lettres égales du clair) et la réparation R4 de pnotisdev (la réussite marque une rune qui aurait doublé la précédente).
Ils prédisent des choses différentes sur d'autres statistiques. On simule les deux (et leurs variantes de bourrage) et on
regarde lequel le Liber Primus suit.

**Pourquoi c'est neuf.** pnotisdev a comparé 9 règles, toutes de la famille « réparation » ; notre lot 1 n'a testé que la
torsion. Personne n'a mis les deux dans le même tribunal. La corrélation doublons × longueurs par page n'a jamais été calculée.

**Faits exploités.** Relation à 6 (80/1 290), écho à 5 (104), manque de doublons, mots plus longs, écart 7 (22/731),
fenêtre T7, mots à plusieurs réussites, place des réussites dans le mot (profil par longueur 8/21/20/31).
Statistiques qui séparent les deux lectures :
1. **Mots à deux réussites ou plus.** Réparation : réussites indépendantes (Poisson, taux q/29 par paire). Torsion : elles
   suivent les lettres répétées des vrais mots anglais (suffixes, mots longs), donc plus groupées.
2. **Écho à 5 et relation à 6 ensemble.** La torsion ne peut pas produire les deux (REPORT9, point 8). Une réparation
   qui écrit tantôt c(i−5), tantôt T(c(i−6)) le peut (pnotisdev « mix_I5_T6 »). Mesure : excès joint attendu sous chaque modèle.
3. **Fuite à l'écart 7** (déjà mesurée ci-dessus) et à l'écart 5, selon où et quand le bourrage est ajouté.
4. **Lien entre une réussite et la rune juste avant.** Réparation : la rune écrite remplace une rune égale à c(i−1), donc
   on attend un léger excès de T(c(i−6)) ≠ c(i−1) et une rune « remplacée » invisible ; torsion : aucun lien. À quantifier en simulation avant de compter.
5. **Corrélation doublons × longueur des mots par page**, et longueur des mots dans la fenêtre T7 : R3 (nul invisible
   au contrôle anti-doublon) prédit une corrélation positive, R4 presque aucune, la torsion sans bourrage aucune.

**Test concret.** `bench/mechanisms.py` (CPU) : 5 modèles générateurs (torsion seule ; torsion + 1 nul par mot ; R3 ; R4 ;
R4 + écho à 5), clair anglais en 2 orthographes (R et L), mise en page réelle du Liber Primus, 2 000 tirages chacun.
Vecteur de 8 statistiques ; score = vraisemblance approchée (χ² des z, comme pnotisdev) ; facteur de Bayes approché par ABC.
- Contrôle positif : un faux Liber Primus fabriqué par chaque modèle doit être rangé sous son propre modèle (matrice de confusion ; viser ≥ 70 %).
- Contrôle nul : un texte au hasard qui garde seulement le taux de doublons doit être rejeté par tous (p < 0,05).
- Règle d'arrêt annoncée d'avance : un modèle est « préféré » si son facteur de Bayes dépasse 10 contre chacun des autres.

**Coût.** ½ journée de code ; calcul : quelques minutes sur CPU (pas de GPU). Rien à télécharger.

**Ce que ça permet de conclure.** Si la réparation gagne : 80 runes ne portent pas de clair, la clé est « plate » et additive
dans l'ordre Gematria (la relation T est affine dans cet ordre, pnotisdev L5) ; les familles « alphabet par mot » (lots 1-2)
deviennent inutiles et on concentre tout sur la clé avec un décodeur qui tolère un nul par mot. Si la torsion gagne :
le clair est conservé, il n'y a sans doute pas de bourrage, et le manque de doublons doit venir d'ailleurs (un vrai trou
d'explication, à signaler). Si rien ne tranche (honnêtement le plus probable : 80 réussites, c'est peu), on le saura en
½ journée et on pourra le dire aux autres équipes. **Chance d'avancer : moyenne** (on gagne une structure, pas du texte).

## Piste 2 — La grille T complète, calibrée sur les modèles (écarts 3 et 9, coupure + 5 runes)
**Idée.** Trois signaux faibles n'ont pas d'explication : T à l'écart 3 (192/4 880, p 0,04), à l'écart 9 (14/201, z +2,7)
et T à 5 runes d'écart à travers UNE coupure de mot (307 pour 254, z +3,4 ; notre lot 1 point 6 et pnotisdev L1).
On calcule toute la grille (écart 1-12 × 0-4 coupures) sous chacun des modèles de la piste 1, pour savoir si ces cases sont des fluctuations attendues.

**Pourquoi c'est neuf.** Proposé par pnotisdev (`work/laptop_review/07_signal_math.md`, leads L1-L3 : « R4-calibrated T grid ...
never computed »), jamais lancé dans le clone. Nous avons déjà les comptes (`bench/lag6.py`, `audit/affine3.py`).

**Faits exploités.** Relation à 6, ses échos aux écarts 3 et 9 (fait 12), l'indice « une coupure + 5 runes ».

**Test concret.** Réutiliser les tirages de la piste 1 ; pour chaque case, la part des tirages qui atteint la valeur
observée ; correction pour 60 cases. Contrôle positif : un modèle où la mémoire franchit une coupure dans 25 % des cas
doit faire ressortir la case (5, 1). Contrôle nul : R4 sans franchissement ne doit rien faire ressortir au-delà de 5 % des cases.

**Coût.** 1 à 2 h, CPU, à faire dans la foulée de la piste 1.

**Conclusion possible.** Si la case (5, 1) reste anormale sous tous les modèles : l'espace entre mots compte parfois comme
une position, c'est-à-dire que les coupures ne remettent pas toujours l'état à zéro ; c'est une indication directe sur la
façon dont le chiffreur avance (idée « espaces comptés comme runes » du wiki, jamais tranchée). Sinon, on ferme ces trois signaux. **Chance : faible à moyenne ; coût minime.**

## Piste 3 — Lot 2 bis : alphabet caché + affine par mot + AU PLUS UN nul par mot (conditionnelle)
**Idée.** Refaire `lot2_stage`/`lot2_final` avec le bourrage sous la forme que les longueurs de mots demandent : au plus une
rune de trop par mot, dans ~45 % des mots, à une place quelconque. La vraisemblance d'un mot fait la somme sur « pas de nul »
et « nul à la place s » (L+1 cas) ; les runes qui satisfont la relation T peuvent être traitées comme jokers.

**Pourquoi c'est neuf.** Notre lot 2 n'avait pas de bourrage ; `lot2_nulls`/`lot2_mix` ont un bourrage par rune (forme
défavorisée, voir 0.3). Le décodeur « mid-word » de pnotisdev a bien un nul par mot, mais avec des clés tirées d'une
bibliothèque et l'alphabet Gematria, pas avec un alphabet caché et une transformation libre par mot.

**Faits exploités.** Longueurs des mots (+1 rune dans ~45 % des mots), manque de doublons, structure dans les mots.

**Test concret.** D'abord la puissance : 8 faux textes (4 orthographes × 2) chiffrés par ce modèle, 4 textes au hasard,
seuil fixé avant de toucher au Liber Primus. On ne lance le vrai texte que si ≥ 6 faux textes sur 8 sont retrouvés
(lot2_nulls R n'en retrouvait que 1 sur 4 avec du bourrage par rune ; avec un seul nul par mot l'espoir est meilleur, mais non garanti).

**Coût.** 1 journée de code (somme sur la place du nul dans le noyau `anneal3`, ×4 à ×6 sur le calcul) ; GPU 6 à 12 h
avec les contrôles. **À ne faire que si la piste 1 ne donne pas l'avantage à la réparation** (sinon cette famille n'a plus de raison d'être).

**Conclusion possible.** Exclut (ou non) la dernière variante raisonnable de la famille « alphabet par mot ». Chance de
déchiffrer : faible ; c'est surtout un bouclage propre du lot 2.

## Piste 4 — DJU BEI comme ancre, avec les 93 000 livres comme clé
**Idée.** DJU BEI (la seule paire de mots répétée, alignée sur les mots, la 2e copie est la fin du livre) n'est produite par
aucune règle à clé au hasard (p ≤ 0,002, pnotisdev). Si c'est le même clair chiffré deux fois avec le même morceau de clé, la
clé contient la même suite de 6 valeurs à deux endroits séparés d'environ 5 700 à 6 500 pas (6 395 runes moins les nuls).
Avec un livre comme clé, cela se teste sans connaître l'alphabet (une égalité reste une égalité). Chaque paire trouvée dans un
livre fixe le point de départ ; on vérifie seulement autour des deux ancres, avec un décodeur qui tolère un nul par mot.

**Pourquoi c'est neuf.** pnotisdev l'a fait pour ses 1 439 suites de nombres (« partly », négatif). Pour des livres : jamais.
Nos campagnes 1-7 sur les livres sont aveugles dès qu'il y a plus d'une interruption pour ~150 runes, donc aveugles au monde R4 (≈ 1 nul pour 10 runes).

**Faits exploités.** DJU BEI ; nuls par mot ; matériel déjà en cache (`campaign/runes/`, 93 000 livres).

**Test concret.** (a) Filtre : pour chaque livre, toutes les paires de 6-grammes égaux à distance 5 700-6 500 (CPU/GPU, tri par
hachage) ; (b) pour chaque paire, déchiffrement local (±300 runes autour de chaque copie) en alphabet Gematria et en chaîné à
alphabets quelconques, avec Viterbi sur la dérive due aux nuls (base : `seqslip.py`). Contrôle positif : un faux Liber
Primus (clé = un livre, règle R4, DJU BEI planté) doit ressortir au rang 1. Contrôle nul : mêmes livres contre un chiffré mélangé.

**Coût.** Le filtre donne de l'ordre de 10^3 à 10^4 paires par livre (estimation, à mesurer sur 100 livres d'abord) ; la
vérification locale est le poste lourd : 1 à 3 jours de GPU si elle tient en ~50 µs par paire. 1 à 2 jours de code.

**Conclusion possible.** Exclut « clé = un livre Gutenberg » dans le monde avec bourrage par mot, que rien n'a encore couvert.
**Chance : faible** (il faut que la clé soit un livre ET que DJU BEI soit une répétition de clé). Nouveauté : forte.

## Piste 5 — Le matériel jamais utilisé comme ALPHABETS, pas comme clés
**Idée.** Les quatre chaînes de 256 octets (761, 1033, 3301 et le tableau des pages 49-51), les deux « cookies » de 2013, le
nombre de 131 chiffres de 2012, `wisdom`/`folly` : on les a testés comme clés (négatif), jamais comme **ordres de l'alphabet**
(rang des octets mod 29, ordre de première apparition, permutation de 29 éléments). Avec une liste courte d'alphabets (~10^3),
les variantes du lot 2 qui manquaient de puissance (clé par section, 200-700 mots) redeviennent testables.

**Pourquoi c'est neuf.** INVENTAIRE_2014_PLUS (N1) : « use as a 256-entry lookup/permutation table for runes ... not recorded as tried ».
Aucune équipe ne l'a fait.

**Test concret.** Générer ~1 000 alphabets candidats ; pour chacun, test « formes canoniques » de `lot2_power12.py` (sans
clé, sans modèle de langue) et étape A de `lot2_stage` par section. Contrôle positif : un faux texte chiffré avec un de ces
alphabets doit sortir au rang 1 ; contrôle nul : 1 000 alphabets au hasard.

**Coût.** ½ journée ; GPU < 1 h.

**Conclusion possible.** Ferme une case d'inventaire. **Chance : très faible** : rien n'indique que Cicada ait fait ça, et
la relation T est affine dans l'ordre Gematria naturel (pnotisdev L5), ce qui plaide contre un alphabet de sortie brouillé. Pas cher, donc à garder pour une soirée creuse.

## Piste 6 — Décodeur « un nul par mot » sur les livres, sans ancre (à ne pas lancer tel quel)
**Idée.** Rejouer les livres avec un décodeur qui suit la dérive due aux nuls (au plus un par mot). C'est la version complète
de la piste 4. **Coût** : la Viterbi sur la dérive multiplie le calcul par ~30 par rapport à la campagne 7 (23 h) : plusieurs
semaines de GPU. RiskAverseTech (§69-70) et pnotisdev (arc « mid-word ») l'ont fait pour des suites de nombres et quelques
livres, négatif. **À n'envisager que si la piste 1 donne nettement l'avantage à R4, et seulement sur une liste courte de
livres** (les ~300 du lot 1 : religion, occultisme, philosophie). Chance : faible.

---

## Pistes examinées et écartées
| idée | pourquoi on la laisse |
|---|---|
| Page 56 : Wayback 2015-2017 (193 000 pages, ~7 jours) | la page date de janvier 2014 ; nos archives 2013-2019 (Common Crawl) sont déjà négatives |
| Page 56 : autres fonctions (Skein, Grøstl, Streebog), texte runique des pages | Dukotah a fait Skein/Whirlpool/Streebog ; un hachage du texte du livre n'a pas de sens tant qu'il n'est pas déchiffré |
| « 1Meanpng » | FlareZ123 y met ~50 agents et a déjà calculé le hasard (1e-12 à 8e-9 selon la famille) ; notre rôle reste de vérifier |
| Rune indicatrice par mot | testée ici : négative (0.2) |
| Les 5 suites répétées de 5-6 runes | au niveau du hasard (≈ 4 attendues pour des 5-grammes) ; DJU BEI est traitée en piste 4 |
| Générateurs pseudo-aléatoires restants (PHP mt_rand, Py2.7…) | njloof a fermé l'espace 2^32 pour 3 générateurs ; le reste ne colle pas avec un mécanisme qui « regarde le message » (fait 10) |

## Recommandation n°1 : la piste 1 (avec la piste 2 dans la foulée)
C'est la seule qui soit à la fois neuve, presque gratuite (CPU, quelques minutes de calcul) et qui oriente tout le reste :
elle dit si les 80 runes « T » portent du clair, si le bourrage existe et sous quelle forme, et donc quel décodeur coder
ensuite (piste 3 si la torsion gagne, pistes 4/6 si la réparation gagne). Elle ne déchiffrera rien. Si elle ne tranche pas, on l'aura appris pour ½ journée.

À coder (`bench/mechanisms.py`, CPU, sans GPU) :
1. Un générateur commun : clair anglais (orthographes R et L, depuis `spell.py`), mise en page réelle du Liber Primus
   (`layout.layout()` : longueurs de mots, sections, pages), clé plate au hasard.
2. Cinq règles de chiffrement : torsion seule ; torsion + 1 nul par mot (45 %) ajouté après ; R3 ; R4 (q = 0,81) ; R4 +
   écho c(i−5) (mélange 1/4, comme pnotisdev). Reprendre exactement les définitions de pnotisdev phase 57 (lire, ne pas exécuter leur code).
3. Huit statistiques : doublons dans le mot / à la coupure ; T à l'écart 6, 7 et 5 ; écho à 5 ; mots à ≥ 2 réussites ;
   profil des réussites par longueur 7/8/9/10+ ; corrélation doublons × longueur par page ; grille T (écart × coupures) pour la piste 2.
4. 2 000 tirages par règle ; z de chaque statistique ; χ² combiné ; ABC (rejet) pour un facteur de Bayes approché ;
   matrice de confusion sur 50 faux Liber Primus par règle (contrôle positif) et 50 textes « doublons seuls » (contrôle nul).
5. Sortie : `campaign/REPORT11.md`, avec la règle d'arrêt annoncée en tête (facteur de Bayes > 10).
