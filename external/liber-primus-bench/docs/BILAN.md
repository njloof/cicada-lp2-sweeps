# Liber Primus : bilan complet (mis à jour le 22/11/2026)

## Le but
Les pages 0 à 55 du Liber Primus (12 956 runes) ne sont pas déchiffrées. On ne cherche pas à « résoudre Cicada ».
On cherche à **éliminer proprement** des familles de chiffrement entières, avec des preuves, et à repérer
une vraie piste si elle existe.

## Les règles qu'on suit
- Le banc retrouve d'abord les **9 solutions connues** : chaque chiffré est retrouvé exactement par ré-encodage.
- Chaque test est validé par des **contrôles** :
  - **positif** : on cache une vraie clé dans un faux chiffré, et le programme doit la retrouver au bon endroit ;
  - **nul** : du bruit pur ne doit rien déclencher.
- Une alerte n'est **jamais** une solution. Il faut retrouver l'alphabet, lire un anglais propre, ré-encoder
  jusqu'au chiffré exact, puis faire vérifier par la communauté.
- Le code des dépôts téléchargés (dossier `untrusted/`) est lu comme une donnée, jamais exécuté.

## Comment ça marche, en simple
L'hypothèse : chaque rune a été chiffrée avec une lettre d'un livre (la « clé »), qu'on lit à partir d'un
certain endroit. Pour un livre donné, le programme essaie **tous** les points de départ, sans en sauter aucun,
dans les deux sens de lecture. Il mesure à chaque fois si le résultat « ressemble à une langue ».
Ce test marche quel que soit l'ordre de l'alphabet utilisé par Cicada, ce que les essais publiés ne couvraient pas.
Le calcul tourne sur la carte graphique (RTX 4060) : des centaines de millions d'essais par seconde.

## Ce qui est éliminé (résultats négatifs, contrôles réussis)
| campagne | ce qui est testé | volume | résultat |
|---|---|---|---|
| exclusion directe | clé = texte anglais, alphabet dans l'ordre normal | sans calcul (écart de 64 à 74 σ) | exclu quel que soit le livre |
| A | 5 260 livres (religion, occultisme, philosophie + les 5 000 plus lus), chiffrement « chaîné », alphabets quelconques, page par page | 336 000 tests, 173 milliards de points de départ | 0 alerte |
| B | le Liber Primus comme clé (pages résolues ou chiffrées), nombres premiers, π, e, √2, φ, Fibonacci, indicatrice d'Euler | 384 tests | 0 alerte |
| piste F | des F du clair recopiés tels quels, comme dans les pages résolues | simple comptage : 458 F observés pour 447 attendus | absent à grande échelle |
| 3 | mêmes 5 260 livres : une seule clé pour toutes les pages ; autre forme de chiffrement (non chaînée) ; clé qui saute des lettres (1 sur 2 … 1 sur 10) | 3 millions de tests | 20 alertes, **toutes fausses** (voir REPORT3.md) |
| 4 | **toute la bibliothèque anglaise Gutenberg** (56 340 livres de plus), toutes les méthodes : A, clé continue, non chaînée, décimée | 37,4 millions de tests | 21 alertes, **toutes fausses** (voir REPORT4.md) |
| 5 | **les 15 769 livres Gutenberg non anglais en alphabet latin** (français, allemand, latin, finnois…), mêmes méthodes | 10,6 millions de tests | 24 alertes, **toutes fausses** (voir REPORT5.md) |
| 6 | **sans livre** : clé réutilisée ou périodique (tout alphabet), même clé à chaque page ou section, autoclé (chiffré : tout alphabet ; clair : famille Gematria, toute amorce), 89 mots probables de Cicada | toutes les paires de positions, d jusqu'à 2 000, 8 834 placements | **rien** ; contrôles réussis (voir REPORT6.md) |

Les détails sont dans `campaign/REPORT.md`, `REPORT2.md`, `REPORT3.md`, `REPORT4.md`, `REPORT5.md` et `REPORT6.md`.

## Ce qui n'est PAS éliminé (honnêtement)
- Un livre hors du Project Gutenberg (livre récent, texte non publié, langue en alphabet non latin), ou une autre édition du même livre.
- Une clé qui change de livre en cours de route, ou qui n'est pas un texte.
- Une autre méthode de translittération du livre en runes, ou un clair dans une autre langue que l'anglais.
- La section p54-55 seule : trop courte. Elle est incluse dans le test « une seule clé pour toutes les pages ».
- Des mécanismes complètement différents (transposition, pages mélangées…).

## Campagne 4 (18/11 → 21/11) : terminée, résultat négatif
**Pourquoi ce choix.** C'est la piste avec le meilleur rapport chances / preuve :
- Cicada a utilisé des textes existants (Vigenère, suite d'Euler) dans les pages résolues.
- Notre test est le seul à couvrir des alphabets quelconques.
- Il ne restait que **10 %** de la bibliothèque anglaise testée.

La campagne 4 teste **toute la bibliothèque anglaise du Project Gutenberg**, soit les ~56 700 livres restants,
avec **toutes** les méthodes validées (A, une seule clé, non chaînée, clé décimée).
- **Phase rapide** (au fil du téléchargement, livres les plus lus d'abord) : méthodes A, clé continue et non chaînée.
- **Phase décimée** ensuite : c'est la plus longue.
- **Tri automatique des alertes** :
  - chaque alerte est revérifiée sur les deux moitiés des pages ;
  - les faux livres (listes de nombres) sont repérés ;
  - seule une « ALERTE FORTE » mérite qu'on s'y arrête ;
  - le contrôle de bout en bout est réussi (`bench/controls4.py`).
- Le téléchargement passe par un miroir universitaire (mirrorservice.org), car le serveur Gutenberg habituel était saturé.

## Commandes (pilotées par Claude)
- **Pause** : créer le fichier `STOP` à la racine (`STOP`).
- **Reprise**, depuis `bench` :
  `PYTHONIOENCODING=utf-8 ../.venv/Scripts/python.exe campaign4.py`. Le travail déjà fait est sauté.
- **Téléchargement** (reprend tout seul) : `... fetch_corpora.py --lot3`.
- **Rapport** : `campaign4.py --report`, qui écrit `campaign/REPORT4.md`.
- **Journal** : `campaign/campaign4.log` (les alertes y sont marquées `*** ALERTE`).

## Les chances, honnêtement
Faibles. Des milliers de personnes ont cherché pendant plus de 10 ans. Mais chaque campagne élimine pour de bon
une grande famille d'hypothèses, et le banc est prêt à reconnaître une vraie solution si on tombe dessus :
les contrôles montrent qu'une vraie clé ressort avec un z de 15 à 220, bien au-dessus du bruit (5 à 6).

**Durée mesurée au départ** :
- téléchargement : ~100 livres par minute ;
- phase rapide : 0,9 s par livre, soit ~14 h, fin prévue jeudi 19/11 vers 11 h ;
- phase décimée : ~3,3 s par livre, soit ~52 h.

Fin estimée : **samedi 21/11, en fin d'après-midi**.

## Campagne 5 (21/11 → 22/11) : terminée, résultat négatif
**Pourquoi.** Tout Gutenberg anglais est éliminé. Notre test ne dépend pas de la langue de la clé : l'ordre des
lettres de Cicada est quelconque, et seul le clair est supposé anglais. Les livres en d'autres langues n'ont jamais été testés.
- **Clés** : les 15 821 livres Gutenberg non anglais en alphabet latin (français, finnois, allemand, néerlandais,
  italien, espagnol, portugais, latin…). Les accents sont retirés (é → E, ß → SS) ; le chinois, le grec, le russe… sont exclus.
- **Méthodes** : les mêmes que pour la campagne 4, avec le même tri des alertes.
- **Contrôle** : réussi avec un livre portugais comme clé (`bench/controls5.py`). Les 5 clés cachées sont retrouvées (z de 17 à 250) et le bruit reste ≤ 7,4.
- **Commandes** : `campaign4.py --c5` (reprise identique), `campaign4.py --c5 --report` qui écrit `campaign/REPORT5.md`.
  Téléchargement : `fetch_corpora.py --lot4`. Journal : `campaign/campaign5.log`.
- **Résultat** : terminée le 22/11 à 4 h 52. 15 769 livres, 10,6 millions de tests, 24 alertes à z ≤ 9,5 (niveau du bruit), aucune FORTE. Négatif.

## Campagne 6 (22/11) : trois pistes sans livre, terminée, résultat négatif
**Pourquoi.** Les campagnes 1 à 5 cherchaient *quel livre* est la clé. Ces trois tests marchent sans livre.
- **Piste 1** (`bench/depth.py`) : la même clé a-t-elle servi deux fois ? On teste toutes les paires de positions,
  dans les deux sens et avec n'importe quel alphabet. Négatif : aucune clé périodique, aucune page ni section ne recommence la même clé.
  Limite : une réutilisation de moins de ~2 000 runes est invisible.
- **Piste 2** (`bench/autokey.py`) : autoclé. Sur le chiffré, avec n'importe quel alphabet, d ≤ 2 000 : négatif (le seul signal, à d = 1, vient des
  doublons rares, c'est vérifié). Sur le clair, avec l'alphabet Gematria, toutes les amorces, d ≤ 100 : négatif.
- **Piste 3** (`bench/cribs.py`) : 89 phrases de Cicada placées partout où les longueurs de mots collent. Pour une
  clé « texte anglais quelconque » en alphabet Gematria : négatif (p = 0,75).
- Commandes : `python depth.py [--controls]`, `python autokey.py [--controls]`, `python cribs.py [--controls]`.

## Campagne 7 (22/11 → 23/11) : les trois idées de l'audit, terminée, résultat négatif (voir campaign/REPORT7.md)
**Pourquoi.** L'audit a trouvé deux trous : le clair est peut-être écrit lettre par lettre (les mots non résolus sont plus longs),
et aucun test ne tolérait les interruptions de clé (il y en a 1 à 2 par page dans les pages résolues).
- **Idée 1** (`spell.py`, `autokey2.py`, `cribs2.py`) : autoclé et mots probables rejoués avec 4 orthographes. Négatif.
- **Idée 2, suites de nombres** : avec l'alphabet Gematria (`seqslip.py`, 38 suites × 1 million de départs, 4 orthographes) : négatif,
  le meilleur déchiffrement reste du bruit (−1,63 ; l'anglais donnerait −0,8 à −1,0). Avec un alphabet quelconque (`campaign7.py --seq`) : négatif.
- **Idée 3** (`artifacts.py`, `campaign7.py --art` et `--artnum`) : 181 fichiers de Cicada (énigmes 2012–2016, images des pages) comme clés. Négatif.
  Trois faux positifs ont été trouvés et expliqués (zéros dans les images, mise en page de fichiers JSON, fichier contenant une copie du chiffré).
- **Idée 2, livres** (`campaign7.py`) : les 77 581 livres rejoués avec un test qui tolère une interruption pour ~300 runes. Terminée le 23/11 à 12 h 14.
  **Négatif** : z max 9,48 (une vraie clé donnerait ≥ 23), 3 alertes faibles expliquées, aucune FORTE. Détails : `campaign/REPORT7.md`.
- **Pause** : créer `STOP`. **Reprise**, depuis `bench` : `campaign7.py --part 0/2` puis `campaign7.py --part 1/2`.
- Limite assumée : au-delà d'une interruption pour ~150 runes, le test sur les livres perd sa puissance.

## Campagne 8 (23/11) : quatre pistes sans livre, terminée, résultat négatif (voir campaign/REPORT8.md)
- **Piste 1, mise en page** (`layout.py`) : rien de cryptographique. La 1re rune des lignes n'est pas au hasard, mais c'est
  la typographie : une rune large qui ne tient plus en fin de ligne passe à la suivante (largeurs estimées, effet expliqué).
- **Piste 2, produit au lieu de somme** : déjà couverte par nos tests à alphabet quelconque ; le seul cas neuf (alphabet Gematria fixe) est dans la piste 3.
- **Piste 3, suites OEIS** (`starts.py`) : 277 556 suites au début des 55 pages / sections, 684 variantes, 4 orthographes. Négatif (au niveau du bruit, texte illisible).
- **Piste 4, clés par hachage** (`hashkeys.py`) : 499 776 clés (12 fonctions, 4 384 graines). Négatif (z max 4,9 ; une vraie clé donne 16 à 32).

## Audit du 23/11 : état du monde et plan (voir CHANTIER.md)
- Personne n'a déchiffré de page. Une dizaine d'équipes (agents IA) ont refait les mêmes familles que nous : tout est négatif.
- Faits nouveaux, revérifiés ici : structure à l'intérieur des mots (écho à 5 runes, relation à 6 runes), longueurs de mots
  voisins indépendantes (pas de syntaxe anglaise), adresse Bitcoin « 1Meanpng… » dans le tableau des pages 49-51.
- Scénario le plus économe : ≈ 1 250 runes de bourrage (9,6 %). Il explique à la fois les 86 doublons et l'allongement des mots,
  et il rendrait aveugles toutes nos campagnes. Plan en 5 lots dans CHANTIER.md.

## Chantier, lots 1 et 2 (23/11) : terminés (voir campaign/REPORT9.md et REPORT10.md)
- **Lot 1** : la relation à 6 runes d'écart dans les mots s'explique par « l'alphabet de la 7e rune est celui de la 1re, transformé »
  (80 cas observés, 77 à 87 attendus). Le texte caché a donc les fréquences d'une langue. Cela ne permet pas de déchiffrer.
- **Lot 2** : la dernière famille « un alphabet par mot » encore ouverte (alphabet caché + transformation libre par mot) est exclue
  pour de l'anglais aux vrais mots : la méthode retrouve tout sur de faux textes, et rien sur le Liber Primus.
- Reste ouvert : une clé différente par section, des mots factices, des runes de bourrage, ou une clé hors du livre.
