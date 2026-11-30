# Campagne 7 : les trois idées de l'audit (22/11 → 23/11) — TERMINÉE, NÉGATIVE

Vue d'ensemble. Les détails chiffrés sont dans `REPORT7_seq.md`, `REPORT7_art.md`, `REPORT7_artnum.md`,
`REPORT7_livres.md` (écrit à la fin de la campagne sur les livres) et dans les fichiers `*_results.json`.

Rappel : une alerte n'est PAS une solution. Aucune solution n'est annoncée ici.

## Pourquoi ces trois idées
L'audit du 22/11 a trouvé deux trous dans les campagnes 1 à 6 :
1. **L'orthographe du clair.** Les mots des pages non résolues sont plus longs que ceux des pages résolues
   (moyenne 4,47 runes contre 4,03 ; p = 5e-6). L'écart disparaît presque si le clair est écrit lettre par lettre
   (TH = T + H…). Les tests qui lisaient le clair supposaient l'orthographe runique.
2. **Les interruptions de clé.** Les pages résolues en ont 1 à 2 par page. Les campagnes 1 à 5 supposaient
   qu'il n'y en a aucune : quelques interruptions décalent la clé et rendent le détecteur aveugle.

## Idée 1 : rejouer avec l'orthographe lettre par lettre — NÉGATIF
Quatre orthographes du clair (`bench/spell.py`) : R runique, L lettre par lettre, T runique sauf TH, A latin A–Z.

| test | programme | volume | résultat |
|---|---|---|---|
| Autoclé sur le clair | `autokey2.py` | 72 tests (unités × orthographes), toutes les amorces, d ≤ 100 | meilleur quadrigramme −1,474 (anglais ≈ −0,8) ; p min 0,0012 × 72 = 0,086 |
| Mots probables, clé = suite connue (S) | `cribs2.py` | 20 471 placements × 38 suites × 200 000 termes | 0 trouvé (nul : 0,025 en moyenne) |
| Mots probables, clé = progression (P) | `cribs2.py` | idem | 0 trouvé |
| Mots probables, clé = texte anglais (E) | `cribs2.py` | idem | p famille 0,44 |

Contrôles : autoclé 16/16 (texte exact retrouvé) ; mots probables 8/8, avec 2 % d'interruptions.

## Idée 2 : tolérer les interruptions de clé

### 2A. Suites de nombres, alphabet Gematria (`seqslip.py`) — NÉGATIF
- Noyau GPU : Viterbi sur l'état « décalage de la clé » (dérive ±4), un fil par départ × variante ; les 4 orthographes.
- 38 suites (`seqlib.py` : premiers et dérivés, totient, Fibonacci, chiffres de π, e, √2, φ…) × 1 000 000 de départs
  × 9 sections × 3 formes (z29, chaînée doublons sautés / consommés).
- 787 968 candidats gardés ; les 20 000 meilleurs sont déchiffrés en entier sur CPU et notés en quadrigrammes.
- Résultat : meilleur quadrigramme **−1,640** (médiane −1,716). L'anglais donnerait ≈ −0,8 à −1,0 ; le hasard ≈ −1,6 à −1,7.
  z max 7,50, sans texte lisible derrière.
- Contrôles : 12/12, texte exact retrouvé jusqu'à 4 % d'interruptions. Noyau vérifié contre un calcul direct (0 écart sur 200).
- La suite `premiers_d_indice_premier` avait une queue de zéros (bogue du crible) pendant ce passage ; elle a été corrigée
  et rejouée seule (`--only`, `seqslip_results_premiers_d_indice_premier.json`) : meilleur quadrigramme −1,630, z max 7,00. Négatif.

### 2B. Alphabets quelconques (`blockscan.py`, `campaign7.py`)
- Chaque section est coupée en blocs de 300 symboles ; le noyau v3 note chaque bloc à tous les décalages ; une
  programmation dynamique additionne les blocs en laissant la clé glisser de ±1 cran entre deux blocs.
- Deux lectures par clé : « tout » (clé continue sur les 12 956 runes) et « somme » (la clé recommence à chaque section).
- Contrôles (B = 300) : sans interruption 9/9 (z de 15 à 68) ; 1 interruption pour 600 runes 9/9 (z de 45 à 60) ;
  1 pour 300 : 9/9 (z de 31 à 39) ; 1 pour 150 : 5/9 par section, 3/3 en continu. Bruit ≈ 5 à 7.
- **Limite assumée** : au-delà d'une interruption pour ~150 runes, le test perd sa puissance.

| clés | volume | résultat |
|---|---|---|
| Suites de nombres (`--seq`) | 54 suites non périodiques (mod 29 et 28), 200 000 termes | NÉGATIF : z max 6,64 ; sommes 47 ± 2, max à z = 2,5 |
| Livres (défaut) | 77 581 livres des lots 1 à 4, 2 translittérations × 2 sens, 898 188 tests « tout » | NÉGATIF : z max 9,48 ; sommes : max à z = 4,7 ; 3 alertes faibles, aucune FORTE |

Livres : depuis le 22/11 à 14 h 33, deux processus en parallèle (`--part 0/2` et `--part 1/2`, mémoire CuPy plafonnée par processus) :
373 ko de livre par seconde contre 298 avec un seul, carte graphique à 96 % contre 70 %. Terminée le 23/11 à 12 h 14 (départ le 22/11 à 12 h 57).

**Les 3 alertes, revérifiées à la main contre 12 chiffrés mélangés chacune :**

| livre | lecture | réel | chiffrés mélangés (moyenne / max) |
|---|---|---|---|
| lot3/70427 (clé de 19,6 M symboles) | gp, endroit, tout, chaînée consommés | 9,48 | 8,36 / 9,03 |
| lot3/73639 (3,95 M) | gp, envers, tout, z29 | 9,27 | 7,19 / 8,88 |
| lot4/30102 | gp, envers, somme, chaînée consommés | 57,0 | 55,5 / 60,1 (17 % des mélanges font mieux) |

Lecture : ces livres font monter le score à eux seuls (très longues clés = beaucoup de décalages essayés). L'écart restant (≈ 3 σ)
est celui qu'on attend pour le maximum de près de 900 000 tests. Surtout, une vraie clé donne z ≥ 23 dans les contrôles,
même avec une interruption pour 150 runes (z de 45 à 68 avec des interruptions rares). Rien n'approche. **Conclusion : négatif.**

Les suites périodiques (2^n, factorielle… modulo 28 ou 29) sont sautées : elles faussent le z et sont déjà
exclues, interruptions rares comprises, par le test des diagonales de la campagne 6.

## Idée 3 : les données de Cicada comme clés (`artifacts.py`, `campaign7.py --art`) — NÉGATIF
- 181 fichiers lus comme données (rien n'est exécuté) : fichiers des énigmes 2012–2016 et images des pages.
  122 millions de symboles de clé. Variantes : octets mod 29 / 28, lettres, chiffres hexadécimaux, octets décodés, chiffres décimaux.
- Résultat : 1 770 tests, z max 8,53, aucune alerte (seuil 9).
- Le z de 8,53 vient d'un fichier JSON de longueurs de mots (une valeur par ligne : clé presque périodique). Vérifié :
  le même fichier avec ses valeurs mélangées donne 7,9 en moyenne, jusqu'à 9,65 (15 % des tirages ≥ 8,53). Artefact de mise en page.
- Complément `--artnum` : les listes de nombres de ces fichiers (longueurs de mots de Liber AL, du Mabinogion…) lues comme clés.
  12 fichiers, 72 tests, z max 8,34, aucune alerte. Les longueurs de mots de Liber AL et du Mabinogion restent à z ≤ 5,8 (bruit).
  Le z de 8,34 vient d'un fichier de vecteurs de test d'un autre chercheur qui contient une copie exacte des 240 premières runes
  du chiffré (vérifié) : la « clé » est le chiffré lui-même, c'est trivial. Sur chiffré mélangé : ≤ 4,3.

### Deux faux positifs trouvés et corrigés en route
- Images JPEG : longues plages de zéros + petit paquet final → z jusqu'à 345. Corrigé (paquets égaux, masque des zones mortes).
- Clés très structurées (JSON) : sommes élevées même sur un chiffré mélangé. `campaign7.py` trie maintenant chaque alerte
  contre un chiffré mélangé ; « FORTE » seulement si l'écart est net.

## Commandes
- `python autokey2.py [--controls]`, `python cribs2.py [--controls]`, `python seqslip.py [--controls] [--only SUITE]`
- `python blockscan.py` (contrôles), `python campaign7.py --seq | --art | --artnum | (rien : livres) | --report`
- Pause : créer `STOP`. Reprise : relancer `campaign7.py --part 0/2` et `campaign7.py --part 1/2`
  (le 0 d'abord : c'est lui qui efface STOP ; les livres déjà faits sont sautés). Résultats : `results7_livres.jsonl` et `results7_livres_p1.jsonl`.
- **Ne jamais lancer un autre calcul GPU sans plafond de mémoire pendant la campagne** (`CUPY_GPU_MEMORY_LIMIT=1000000000`) :
  sinon la mémoire de la carte déborde et tout s'arrête presque (constaté le 22/11 de 14 h 14 à 14 h 28).
