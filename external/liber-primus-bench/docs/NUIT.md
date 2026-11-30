# Travail de la nuit du 23 au 24/11/2026

Demande : retracer tout ce que Cicada a publié depuis 2012, chercher des pistes, tester, éliminer.
Rien n'est déchiffré. Une alerte n'est PAS une solution.

## 1. Ce qui a été rassemblé (dossier `untrusted/`, données seulement, rien n'est exécuté)
- `krisyotam_cicada3301` : archive complète de Cicada (3 Go : énigmes 2012, 2013, 2014, messages 2015-2017, fichiers d'origine).
- `rtkd_iddqd` : transcriptions et fichiers d'origine (dont l'image disque de 2013 avec le fichier 560.13 complet).
- Cinq dépôts d'autres équipes : RiskAverseTech, pnotisdev, Dukotah, njloof, jens-wedin.

## 2. Trois inventaires écrits (dossier `campaign/nuit/`)
- `INVENTAIRE_2012_2013.md` : 33 étapes retracées, tout le matériel réutilisable, ce qui n'a jamais servi.
- `INVENTAIRE_2014_PLUS.md` : parcours 2014, sortie du Liber Primus page par page, messages 2015-2017, candidats pour le hachage de la page 56.
- `AUTRES_EQUIPES.md` : ce que chaque équipe a testé, ce qu'elle a laissé de côté, les données réutilisables, les erreurs à ne pas reprendre.

## 3. Ce qui ressort du parcours de Cicada
- **La méthode maison de 2013** : un gros fichier sert de masque, on y lit à une position donnée (9 cas). Les clés des pages
  résolues (DIVINITY, CIRCUMFERENCE) viennent du poème caché dans le fichier son 761.MP3.
- **Matériel jamais utilisé** : les fichiers jumeaux `wisdom` et `folly` (3 368 octets, identiques, d'apparence aléatoire) ;
  le fichier 560.13 (118 Mo, dont 92 octets seulement ont servi) ; 560.17 ; la fin de 761.MP3 ; les deux « cookies » de 256 bits ;
  le grand nombre de 131 chiffres du message final de 2012 ; les 180 nombres premiers absents de la liste telnet ;
  les suites d'espaces en fin de ligne des messages signés ; les nombres 10 / 12 / 14 cachés dans les pages 10 à 13.
- **Curiosités vérifiées** : les tailles de 560.13 et 560.17 (118818811 et 1183811) sont des nombres premiers palindromes ;
  21 pages du Liber Primus sont en niveaux de gris, les autres en couleur.
- **Page 56** : aucun des fichiers archivés (1 739) ni des 124 chaînes candidates ne donne le hachage, avec quatre fonctions.

## 4. Tests faits cette nuit
| test | résultat |
|---|---|
| Pages grises contre pages en couleur : doublons, platitude, relation à 6, écho à 5, longueur des mots | aucune différence |
| Toute l'archive de Cicada comme clé : 1 124 fichiers distincts (2,9 Go), 11 322 tests, alphabets quelconques, interruptions tolérées (`campaign7_art2.log`, `REPORT7_art2.md`) | NÉGATIF |
| Collections de textes des autres équipes comme clés : 1 025 fichiers (`campaign7_art2b.log`) | NÉGATIF |
| Alphabet caché + transformation libre par mot, AVEC 10 % de runes de bourrage (`bench/lot2_nulls.py`) | orthographe lettre par lettre : NÉGATIF net ; orthographe runique : non tranché |

Détail des alertes des deux campagnes de clés : toutes expliquées.
- Alertes fortes : uniquement des fichiers qui CONTIENNENT le Liber Primus (transcriptions en nombres ou en runes :
  `LPinPrimes.txt`, `PAGES.json`, `pages.json`, un export du wiki). La « clé » est le chiffré lui-même.
- Alertes faibles : PDF, images et pages HTML très structurés, qui donnent le même score sur un chiffré mélangé.
- Les fichiers jamais utilisés par la communauté (`wisdom`, `folly`, 560.13 complet via l'image disque, 560.17, 761.MP3) sont dans le lot : rien.

Détail du test avec bourrage (écart entre la meilleure clé et la médiane des 841 clés) :
| orthographe | faux textes avec bourrage | texte au hasard | Liber Primus |
|---|---|---|---|
| L (lettre par lettre) | 536, 453, 508, 529 : alphabet retrouvé 4 fois sur 4 | 147, 166 | **148** |
| R (runique) | 95, 234, 95, 161 : retrouvé 1 fois sur 4 | 129, 124 | 127 |

## 5. Ce qui reste ouvert d'après les autres équipes
- Runes de bourrage combinées à la structure dans les mots : personne n'a de décodeur qui gère les deux.
- Générateurs pseudo-aléatoires : seulement testés depuis le début du flux et sur 120 runes.
- Hachage de la page 56 : archive.today, Common Crawl et tor2web jamais interrogés.

## 6. Bilan de la nuit
- Le parcours complet de Cicada est retracé et rangé dans trois inventaires. Aucun élément jamais utilisé ne sert de clé.
- Deux familles de plus sont exclues : « tout fichier de l'archive de Cicada comme clé courante », et « alphabet caché
  + transformation libre par mot + bourrage » si le clair est écrit lettre par lettre.
- Aucune piste nouvelle. Le constat de la veille tient : la clé n'est très probablement pas dans le matériel publié.
- Pistes restantes, par ordre d'intérêt : (1) le hachage de la page 56 dans les archives du web jamais interrogées
  (archive.today, Common Crawl) ; (2) un décodeur qui gère à la fois le bourrage et la structure dans les mots ;
  (3) suivre l'équipe FlareZ123 sur l'adresse « Meanpng ».

## Suite (24-26/11) : hachage de la page 56 dans les archives du web
Fait : archive.today (136 recherches), Wayback (onions de Cicada + 10 573 pages des passerelles tor2web 2013-2014),
Common Crawl (99 963 contenus distincts, toutes passerelles 2013-2019). **Aucune correspondance.** Détail : `p56/RAPPORT_P56.md`.
Pistes restantes : (1) décodeur bourrage + structure dans les mots ; (2) FlareZ123 / « Meanpng ».
