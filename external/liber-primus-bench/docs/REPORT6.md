# Campagne 6 : trois pistes sans livre (22/11/2026)

Ces trois tests ne supposent **aucun livre-clé**. Ils couvrent donc des clés que les campagnes 1 à 5 ne pouvaient pas
voir : texte récent ou non publié, autre langue, suite de nombres, ou le message lui-même.
Scripts : `bench/depth.py`, `bench/autokey.py`, `bench/cribs.py`. Résultats bruts : `depth_*.json`, `autokey_*.json`,
`cribs_*.json` dans ce dossier.

**Résultat : les trois pistes sont NÉGATIVES, et chaque contrôle positif est réussi.**

## Piste 1 : la même clé utilisée deux fois (`depth.py`)
Si deux passages partagent le même morceau de clé, les symboles « nettoyés » coïncident chaque fois que les deux
clairs ont la même lettre (6,0 % au lieu de 3,6 %). Ce test vaut pour tous les alphabets (σ, τ, π1, π2 quelconques), en forme chaînée
(doublons sautés ou consommés) et non chaînée.
On balaie **toutes** les paires de positions des 12 956 runes : diagonales (clé relue dans le même sens) et
anti-diagonales (clé relue à l'envers), avec des fenêtres de 100 à 6 400 runes et des diagonales entières.
Le calcul passe par un noyau CUDA dédié : 0,03 s pour un passage complet, contre 2,2 s pour la version cupy (×60). Il est vérifié exact
contre un calcul de force brute.

| test | contrôle positif | Liber Primus |
|---|---|---|
| clé périodique, toute période (jusqu'à ~8 000), tout alphabet | P = 50 … 8 000 : p de 1e-10 à 1e-19 | p famille 0,75 / 1,0 / 1,0 : **rien** |
| morceau réutilisé (même sens ou à l'envers) | détecté à partir de ~2 000 à 3 000 runes (2/4 à 3/4 des cas) ; pas en dessous | **rien** |
| chaque **page** (55) recommence la même clé (décalage −3…+3) | toutes les pages : z = 68 ; 30 % des pages : p = 2e-5 ; 10 % : non vu | p = 0,40 / 0,60 / 0,024 (non significatif après correction pour 6 tests) |
| chaque **section** (9) recommence la même clé | – | p = 0,27 / 0,91 / 0,61 : **rien** |

Contrôle sur une vraie page résolue : jpg107-167 (clé FIRFUMFERENFE, période 13). Les 5 meilleures diagonales sont 65, 104, 117, 78 et 39,
toutes des multiples de 13. (Sur 0_welcome, la clé DIVINITY n'est pas vue : ses 11 F « interrompus » décalent
la clé. Le test suppose qu'il n'y a pas d'interruptions, ce que confirme pour le Liber Primus le comptage des F de la campagne 3.)

**Limite** : une réutilisation plus courte que ~2 000 runes reste invisible pour ce test.

## Piste 2 : le message se chiffre lui-même (`autokey.py`)
**2a. Autoclé sur le chiffré, alphabets quelconques.** La clé de la rune i est la rune chiffrée c(i−d), ou son incrément.
On teste 5 variantes, toutes les distances d = 1 … 2 000, chaque section seule et le texte entier : 50 tests.
- Contrôles : 11/12 retrouvés au bon d (z de 4 à 31). Le cas manqué est une section de 308 runes à d = 222 ;
  il est quand même signalé avec p = 4e-5.
- Liber Primus : un seul signal, sur le texte entier à d = 1 (z = 9,4). **C'est un artefact connu** : les doublons sont
  rares (86 observés pour 447 attendus). Un faux Liber Primus chiffré en chaîne **sans** autoclé donne le même signal (z de 11,7 à 12,8).
  Hors cet artefact, le meilleur test vaut p = 0,0078 sur 50 tests, soit 0,39 après correction : **rien**.

**2b. Autoclé sur le clair, alphabets Gematria** (a, b = ±1, tout décalage s, formes z29 et chaînée, d = 1 … 100).
L'amorce inconnue est essayée **en entier** : chaque classe de positions r, r+d, r+2d… ne dépend que de sa
première lettre, donc 29 essais par classe couvrent les 29^d amorces. Un noyau CUDA note chaque classe,
puis une ascension en quadrigrammes affine le texte entier.
- Contrôles : 6/6 retrouvés (bon d, bonne variante, **texte exact** retrouvé). Les quadrigrammes donnent −0,78 à −0,86 pour l'anglais
  et −1,51 au mieux pour le hasard.
- Liber Primus : meilleur texte à −1,50, au niveau du hasard, dans les 18 cas (9 sections × 2 formes). **Rien.**

## Piste 3 : mots probables (`cribs.py`)
On utilise 89 phrases du vocabulaire de Cicada (titres et phrases des pages résolues). Chacune n'est placée que là où les longueurs de
mots correspondent exactement (8 834 placements). Pour chacune des 228 variantes d'alphabet Gematria, on calcule le
morceau de clé nécessaire. Si la clé est un texte anglais, **quel qu'il soit**, ce morceau doit ressembler à de l'anglais.
Le nul est le même calcul sur 200 chiffrés mélangés, avec la même structure de mots.
- Contrôles : 6/6, avec le bon placement et la bonne variante au rang 1. La vraie clé se lit (« THE PRIMES ARE SACRED » → clé
  « TFORSHOWREMARCEDA »). 5/6 sont significatifs à eux seuls.
- Liber Primus : p famille = 0,75. Les meilleurs fragments (« ATIONOF », « MBSAND »…) font 6 ou 7 lettres et sont au niveau
  du hasard. **Rien.**

## Ce que cela élimine
- Toute clé **périodique**, de n'importe quelle période jusqu'à ~8 000, avec n'importe quel alphabet, en forme chaînée ou non.
- La **même clé redémarrée** au début de chaque page ou de chaque section (ou d'au moins ~30 % des pages).
- Une **autoclé sur le chiffré**, avec n'importe quel alphabet et toute distance jusqu'à 2 000.
- Une **autoclé sur le clair** avec un alphabet Gematria (atbash, Beaufort, décalé), toute amorce et toute distance jusqu'à 100.
- Une clé « texte anglais quelconque » en alphabet Gematria, si l'une des 89 phrases de Cicada figure dans le clair.

## Ce qui reste ouvert
- Une réutilisation de clé plus courte que ~2 000 runes.
- Une autoclé sur le clair avec un alphabet mélangé.
- Des mots probables absents de la liste, ou un clair dans une autre langue.
- Les transpositions, les pages mélangées, les interruptions F irrégulières.
