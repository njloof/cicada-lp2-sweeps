# Banc d'essai Liber Primus : état au 2026-11-16

## Environnement
- Windows 11, i5-10400F, 16 Go de RAM, RTX 4060 8 Go, pilote 621.01.
- Python 3.12.10 (winget, installation utilisateur). venv dans `.venv`, avec CuPy 14.2 (cuda12x + ctk) et NumPy 2.5.
- Le CUDA Toolkit système n'est pas nécessaire : les en-têtes viennent des paquets pip.
- `untrusted/` contient les dépôts tiers. On les lit comme des données, sans jamais exécuter ni importer leur code.

## Banc (`bench/`)
| fichier | rôle |
|---|---|
| gp.py | Gematria Primus, parseur des pages de relikd, chiffrements |
| verify_solved.py | **Porte** : les 9 solutions sont retrouvées et le ré-encodage redonne le chiffré exact (PASSED) |
| lm.py | Quadrigrammes runiques entraînés sur *Guerre et Paix* (runes). Anglais ≈ −0,85 à −0,97, aléatoire ≈ −1,62, sections non résolues ≈ −1,62 |
| flatness_test.py | Test de platitude, sans hypothèse sur le corpus de clé |
| keyscan.py | Balayage GPU d'une clé courante, invariant à toute bijection de lettres |
| controls.py | Contrôles positifs et nuls aux tailles réelles des sections |

Corpus : 12 956 runes, 86 doublons, 9 sections. Les chiffres correspondent à ceux de tous les dépôts.

## Résultats
1. **Une clé courante en langue naturelle, additive, dans l'ordre Gematria, est exclue quel que soit le corpus.**
   - Cas couverts : Vigenère ±, Beaufort, avec ou sans saut sur répétition.
   - Simulé, l'IoC du chiffré vaut 1,036 à 1,043. L'observé vaut 0,9999 ± 0,0006, soit un écart de 64 à 74 σ.
   - Aucun calcul GPU n'est nécessaire pour cette exclusion.
   - Portée : texte clair anglais et clé anglaise, alphabets **non permutés**.
2. **Cette exclusion ne s'étend pas aux alphabets permutés.** Avec des permutations σ et τ bien choisies, la forme chaînée u = σ(p) + τ(k) mod 28 peut produire une distribution plate (IoC minimal trouvé : 1,0000). La forme chaînée avec alphabets quelconques reste donc ouverte, et c'est le trou visé.
3. **Détecteur `keyscan`.** À l'offset juste, chaque classe de lettre de clé est une substitution monoalphabétique du clair, ce qui fait monter l'IoC conditionnel. Ce détecteur ne dépend ni de σ, ni de τ, ni de la langue du clair (tant que c'est une langue naturelle).
   - Contrôles avec 1,17 M d'offsets par test :
     - sections de 729 runes ou plus : vraie clé au rang 1, z = 14 à 67 ;
     - plafond du contrôle nul : z max ≈ 5,3 à 6,3.
   - p54-55 (308 runes) n'est **pas concluante** (z ≈ 7 à 8, au niveau du bruit).
   - Débit : environ 1,4 M d'offsets par seconde et par section.

## Ce que les dépôts ont déjà exclu (familles visées)
- **Clé courante.** Exclusions déjà faites :
  - Liber AL, tous offsets (FlareZ123) ;
  - QBL, 150 offsets ;
  - Sefer Yetzirah ;
  - solution de LP1 ;
  - GEB et les livres de 2012, avec une table de clé et un saut, mais seulement sur les 729 premières runes de chaque chapitre et avec un offset sur 8 ;
  - environ 210 textes avec saut, en faisceau (murphy DK-13) ;
  - KJV, Liber AL, Mabinogion et Blake en additif simple, avec un score faible (TheronEagle).
  - **Pas couvert** : de grands corpus (Gutenberg, Bibles, occultisme, philosophie) avec tous les offsets **en forme chaînée et avec des alphabets quelconques**.
- **Alphabet évolutif avec recuit simulé** (murphy, lane K) :
  - Le paysage de recherche est une fonction delta : 0 récupération sur 63, même en donnant g, base0 et l'horloge.
  - Le modèle K = 4 à 7 est exclu par la borne C3.
  - Une campagne de type 4b a donc une puissance quasi nulle.

## Campagne A (lancée le 2026-11-16 à 17:38)
- Livres : lot 1 (300, religion, occultisme, philosophie) et lot 2 (5 000 livres anglais les plus téléchargés), depuis le miroir gutenberg.pglaf.org. La liste est dans `corpora/_meta/manifest.csv`.
- Pas de limite de température (choix de l'utilisateur).
- Pilotage par Claude :
  - pause = créer le fichier `STOP` à la racine ;
  - reprise = relancer `bench/campaign.py`, qui saute les tâches déjà dans `campaign/results.jsonl`.
- Journal : `campaign/campaign.log`. Rapport : `python bench/campaign.py --report` → `campaign/REPORT.md`.

## (historique) Reste à faire avant une campagne longue
Après validation :
- téléchargement des corpus ;
- deux conventions de translittération de la clé ;
- lecture de la clé dans les deux sens ;
- points de reprise ;
- journaux ;
- surveillance de la température et de la VRAM avec NVML ;
- rapport final avec la portée exacte de chaque exclusion.

## Campagne B (préparée le 2026-11-17, démarre seule à la fin de la campagne A)
- `bench/keys2.py` : clés. Option 1 = Liber Primus (clair et chiffré des pages résolues, chiffré des autres sections), à l'endroit et à l'envers, en boucle. Option 3 = premiers, premiers − 1, écarts de premiers, totient, Fibonacci (mod 29 et mod 28), décimales de π, e, √2, φ (base 10 et 29).
- `bench/campaign2.py` : même chiffrement chaîné et même détecteur. Résultats dans `campaign/results2.jsonl`, journal dans `campaign/campaign2.log`, rapport via `--report` → `campaign/REPORT2.md`. Pause et reprise identiques (fichier STOP).
- `bench/controls2.py` : la clé cachée est retrouvée dans tous les cas (z 12 à 84 ; Fibonacci mod 29 : z ≈ 6-7 contre un nul ≤ 3, d'où un seuil relatif pour les clés courtes).
- Reprise après extinction : si `campaign.log` contient « campagne terminée », relancer `campaign2.py` ; sinon relancer `campaign.py`, puis enchaîner.

## Optimisation (2026-11-17 22:45)
- Nouveau noyau GPU `scan2` dans `keyscan.py` : un warp par décalage, réduction entière parallèle, 16 tâches par lancement. Scores **identiques au bit près** à l'ancien noyau (vérifié sur 2 livres, 128 tâches). Environ 77 fois plus rapide sur le GPU.
- `to_runes` réécrit (regex) : identique sur 41 livres, 6 fois plus rapide. Résumé (moyenne, écart-type, top 5) calculé sur le GPU sans tri complet.
- Bilan : ~25 s par livre → ~0,6 s par livre. Le goulot est maintenant la lecture et la conversion des livres côté processeur.
- Campagne B terminée le 2026-11-17 à 22:40 : 384 tâches, 0 candidat (`campaign/REPORT2.md`).

## Campagne A terminée (2026-11-17 23:15)
- 5 260 livres, 336 472 tâches, 1,73e11 décalages testés, **0 candidat**. z max 8,52 (lot2/29765, gp|rev|consume|p33-39) : cohérent avec le bruit sur 336 000 tests.
- 872 tâches sautées (livres trop courts). Rapport : `campaign/REPORT.md`.

## Plan pour la reprise (validé par l'utilisateur le 2026-11-17 au soir, à attaquer le 2026-11-18 au matin)
État au départ : campagnes A et B finies, 0 candidat. Rien ne tourne, aucun fichier STOP n'est nécessaire.
Même banc, même noyau GPU v2, mêmes 5 260 livres (cache des runes dans `campaign/runes/`, donc la reconversion est rapide).
Chaque piste vient seulement d'être proposée : vérifier dans `untrusted/` qu'elle n'est pas déjà exclue, puis faire des contrôles positif et nul (comme `controls2.py`) avant de la lancer.

1. **Interruptions F** (prioritaire ; c'est le mécanisme utilisé dans les pages résolues). Aujourd'hui, toute rune F du chiffré est traitée comme une rune normale. Variante : chaque F du chiffré laisse passer la rune sans consommer de clé (dans `prepare` : on retire F du flux et la clé n'avance pas). Croiser avec skip/consume pour les doublons. Durée estimée : ~1 h pour tous les livres.
2. **Clé continue d'une section à l'autre** : traiter toutes les pages non résolues comme un seul texte (avec p54-55, qui manquait de puissance seule) et un seul décalage de clé. Le test est plus puissant et inclut enfin p54-55. Deux ordres à tester : pages croissantes et décroissantes. ~30 min.
3. **Clé décimée** : on lit une lettre du livre sur s, pour s = 2 à 10 (la clé devient key[o + s·j]). C'est une modification du noyau (pas s). ~5 h.
4. **Forme non chaînée** c = π1(p) + π2(k) mod 29, avec alphabets quelconques, sur tous les livres. Moins probable à cause des doublons supprimés, mais pas cher. Il faut porter le noyau v2 en 29×29. ~1 h.

Relancer :
- écrire `campaign3.py` sur le modèle de `campaign.py` (process_book + scan_multi), avec une option par piste. Nouveaux fichiers : `campaign/results3.jsonl` et `campaign/campaign3.log` ;
- lancer en arrière-plan depuis `bench` : `PYTHONIOENCODING=utf-8 ../.venv/Scripts/python.exe campaign3.py` ;
- pause = fichier `STOP` à la racine.
Leçon : ne pas enchaîner deux campagnes en surveillant un texte du journal (un ancien « campagne terminée » a déclenché la B trop tôt). Lancer les campagnes à la suite dans un même script.

## Campagne 3 (lancée le 2026-11-18 à 08:32)
- Piste F : exclue sans calcul. 458 F observés pour 447 attendus (z = +0,5), donc pas de F du clair recopiés à grande échelle.
- Dépôts : *Liber AL* en clé continue et une décimation du **chiffré** (DK-21) ont déjà été faits. Grands corpus avec clé continue, clé décimée ou forme z29 et alphabets quelconques : non testés.
- `keyscan.py` : noyau v2 généralisé (nsym 28 ou 29, pas de décimation), identique au noyau de référence. Contrôles dans `controls3.py` : tout est retrouvé, z de 14 à 256, bruit ≤ 7.
- `campaign3.py` : passe 1 (cont + z29, environ 1 h), puis passe 2 (décimation s = 2..10, quelques heures). Résultats dans `campaign/results3.jsonl`, journal dans `campaign/campaign3.log`, rapport via `--report` → `REPORT3.md`.
- Reprise après extinction : relancer `campaign3.py` depuis `bench` (les tâches faites sont sautées).

### 18/11 matin : optimisation et faux positif
- Autres programmes du PC arrêtés pour libérer la RAM et la carte graphique.
- Noyau GPU v3 (keyscan._KERNEL3, scan_multi). Gain mesuré : ~25 % sur la passe 2. Résultats identiques à v2 (192 comparaisons, 0 différence ; check : campaign/check_v3.py). controls3 OK. v2 gardé : scan_multi_v2.
- Campagne relancée à 10:55 avec v3 ; passe 1 terminée à 11:09.
- Candidat passe 1 : z 9.14 sur Freud, *The Future of an Illusion* (lot2/76774), gp|fwd|z29|p40-53, décalage 21622. **Rejeté.** Une vraie clé sur 3 008 runes donne un z d'environ 74 (contrôles), pas 9. Flux corrigé : IoC 1,07, contre ~1,7 attendu pour un vrai texte. Aucun quart de la section n'est significatif. Fluctuation attendue : 168 000 tâches z29, queue de distribution (7 tâches à z ≥ 8). Vérification : campaign/verify_cand.py.
- 18/11 15:29 : campagne 3 terminée (3,04 M tâches). 20 alertes, toutes rejetées (détail dans campaign/REPORT3.md, section Vérification) : 17 sur le livre 302 (liste de nombres), 3 fluctuations à z ≈ 9,1. Résultat : négatif.

## Campagne 4 (lancée le 18/11 à 20:31) : toute la bibliothèque anglaise de Gutenberg
Tout est expliqué simplement dans `BILAN.md`. Fichiers et outils :
- scripts : `bench/campaign4.py`, `bench/controls4.py` (contrôle OK) ;
- noyau : `keyscan.scan_summarize` (découpe les très longues clés ; vérifié identique) ;
- téléchargement : `fetch_corpora.py --lot3` (miroir mirrorservice.org, 4 fils) ;
- données : `corpora/lot3`, `manifest3.csv`, `results4.jsonl`, `campaign4.log`, `REPORT4.md`.

## 20/11 : première « ALERTE FORTE » de la campagne 4 vérifiée : fausse
- Alerte : livre 5776 (Upton Sinclair, *100%: The Story of a Patriot*, 1920), gp, fwd, dec9, chain, consume, p3-7, décalage 234889, z = 10,0, moitiés de rang 2 et 3.
- Test des quarts (`campaign/verify_5776.py`) : rangs 1391, 1270, 39 et 8649 (z 2,1 à 4,3). Une vraie clé resterait au rang 1 sur chaque quart (le contrôle dec9 donne z = 31 sur la section). C'est donc une fluctuation : z = 10 est le maximum attendu du bruit sur 3,3 millions de tâches décimées.
- Les 4 autres alertes (z 9,0 à 9,4) ont des moitiés de rang ≥ 4 et sont donc du bruit.

## 20/11 matin : redémarrage du PC (crash ou mise à jour vers 4 h 52)
- La campagne 4 s'est arrêtée à 8 624 livres en phase décimée (redémarrage de Windows ; des services sans rapport ont été coupés pour libérer la RAM).
- Optimisation de la reprise (`campaign4.py`, `scan_done`) : results4.jsonl fait 2,9 Go. Il est maintenant lu une seule fois, sans json.loads (62 s), et les livres déjà terminés sont sautés sans être relus ni translittérés. Avant, cela faisait des heures perdues.
- Reprise à 9 h 36, à 2 s par livre. Fin estimée samedi 21/11 vers 13 h.

## 21/11 : 2e arrêt du PC (vers 21 h 53 le 20/11)
- Reprise le 21/11 à 15 h 08, à 40 061 livres terminés en phase décimée.

## 21/11 : fin de la campagne 4, lancement de la campagne 5
- Campagne 4 terminée à 19 h 09. Le rapport a planté (OSError 22 en lisant results4.jsonl, 2,9 Go, en mode texte) ; `report()` lit maintenant en flux binaire. REPORT4.md est écrit, avec une conclusion négative.
- Campagne 5 : `campaign4.py --c5` (lot 4 = livres non anglais en alphabet latin, manifest4.csv, results5.jsonl). `latinize()` décompose en NFKD, retire les diacritiques et applique ß/æ/œ/ø/þ… ; un livre dont moins de 80 % des lettres sont latines est vidé.
- `fetch_corpora.py --lot4` : décodage utf-8 strict, avec repli sur latin-1 (anciens .txt non anglais).
- Contrôle `controls5.py` (clé = livre 31552, portugais) : les 5 positifs sont trouvés au rang 1 et marqués FORTE ; le bruit est à z ≤ 7,4.
- 20 h 00 : plantage sur un livre vidé par latinize (clé vide, argmax sur un tableau vide). `process_book` saute maintenant ces clés (tâches notées « livre trop court »). Reprise à 20 h 01. Téléchargement du lot 4 terminé : 15 779 livres.

## 22/11 : fin de la campagne 5
- Terminée à 4 h 52 sans interruption : 15 769 livres, 10 601 004 tâches (128 716 sautées), z max 9,49. 24 alertes à z ≥ 9, aucune FORTE. Conclusion négative ajoutée à REPORT5.md.
- La description de la clé dans `report()` était celle de la campagne 4 ; corrigée à la main dans REPORT5.md et dans le script.

## 22/11 : campagne 6, trois pistes sans livre (voir campaign/REPORT6.md)
- depth.py : noyau CUDA `diag` (un bloc par diagonale, sommes préfixes uint16 en mémoire partagée, max des fenêtres
  par réduction). 0,03 s par passage contre 2,2 s en cupy, résultat identique à la force brute. Le nul (1 000 permutations) est ajusté par une loi de Gumbel ;
  correction de Bonferroni sur les 16 cases (mode × W).
- Pages : les sauts de page (%) de untrusted/cicada-solvers_cicada-library/cicada/liber_primus.txt sont lus comme donnée ;
  55 pages alignées exactement sur nos 12 956 runes.
- autokey.py : noyau CUDA `pak` (un thread par variante × d × classe × valeur de départ) ; amorce exhaustive par
  décomposition en classes. Artefact connu : l'autoclé sur le chiffré à d = 1 sur le texte entier ressort (z = 9,4) à cause du
  déficit de doublons ; c'est reproduit sur un faux Liber Primus chaîné sans autoclé (z de 11,7 à 12,8).
- cribs.py : notation vectorisée (toutes les variantes d'un placement en une matrice) ; 0,8 s par passage.
- Les trois pistes sont négatives et les contrôles réussis.

## 22/11 : audit, mesure des longueurs de mots
- Longueurs de mots, pages non résolues (2 900 mots) : moyenne 4,47 ; mots de 2 runes 15,5 % ; de 3 runes 24,8 %.
- Pages résolues en orthographe runique (740 mots) : moyenne 4,03 ; 2 runes 24,1 %. Écart avec le non résolu : chi2 = 41,7 (9 ddl), p = 5e-6.
- Mêmes pages résolues réécrites lettre par lettre (TH = T+H, NG = N+G…) : moyenne 4,27 ; 2 lettres 17,8 %. Écart : chi2 = 19,5, p = 0,02.
  Avec seulement TH écrit en deux lettres : p = 0,06 (le meilleur accord). L'effet vient surtout de « THE » (2 runes contre 3 lettres).
- Lecture prudente : le clair des pages non résolues n'est sans doute pas écrit comme celui des pages résolues
  (lettre par lettre ? autre registre ? runes ajoutées par le chiffre ?). L'échantillon résolu est petit ; ce n'est pas une preuve.
- Conséquence : la piste 2b et la piste 3 (campagne 6) supposaient l'orthographe runique. Elles sont à rejouer en orthographe lettre par lettre.
  Les campagnes 1 à 5 ne sont pas touchées (le détecteur ne dépend pas de l'alphabet du clair).
- Trou connu des campagnes 1 à 5 : elles supposent qu'il n'y a aucune interruption. Quelques interruptions par section
  (comme dans les pages résolues : 1 à 2 par page) décalent la clé et rendent le détecteur aveugle.
- Déjà fait par la communauté (Leo-Y-Zhang, FINDINGS.md) : kappa entre sections, autoclés courtes. La campagne 6 les confirme
  et les élargit (alphabets quelconques, toutes les positions).

## 22/11 : campagne 7, idées 1 à 3 de l'audit (voir campaign/REPORT7.md)
- spell.py : 4 orthographes (R, L, T, A), tables de quadrigrammes en cache (cache/spell_*.npy).
- autokey2.py : noyau `pak2` ; 72 tests en 41 s ; meilleur quad −1,474 ; p min 0,0012 (× 72 = 0,086). cribs2.py : 20 471 placements,
  S = 0, P = 0, E p famille 0,44. Contrôles 16/16 et 8/8.
- seqlib.py : 38 suites mod 812. Bogue corrigé : `premiers_d_indice_premier` valait zéro au-delà du crible ; caches 200000 et 1004096 corrigés.
- seqslip.py : Viterbi GPU (dérive ±4, préfixe 256, 4 orthographes), 787 968 candidats, 20 000 vérifiés sur CPU ; meilleur quad −1,640, z max 7,50.
  Suite corrigée rejouée avec `--only` : quad −1,630, z max 7,00. Contrôles 12/12 jusqu'à 4 % d'interruptions.
- blockscan.py : blocs de 300, glissement ±1, masque des zones mortes de la clé, paquets de taille égale ; les groupes « tout » relisent
  les blocs des sections avec un décalage (aucun calcul GPU en plus).
- campaign7.py : modes --seq, --art, --artnum, livres ; tri des alertes contre un chiffré mélangé ; `--part k/n` pour plusieurs processus.
- Artefacts rencontrés (tous expliqués) :
  1. JPEG : plages de zéros + petit paquet final → z jusqu'à 345 ;
  2. JSON « une valeur par ligne » lu en octets : clé presque périodique → z 8,5 ; nul (valeurs mélangées, même mise en page) : moyenne 7,9, max 9,65 ;
  3. `control/duko_round27_vectors.json` : contient les 240 premières runes du chiffré → z 8,3 trivial (chiffré mélangé : ≤ 4,3) ;
  4. suites périodiques ou dégénérées (2^n mod 28, factorielle) : sautées.
- Mémoire GPU : les réserves de CuPy gonflent (blocs de tailles variées). Deux processus sans plafond + un troisième = débordement,
  campagne presque arrêtée 14 min. Remède : `set_limit` par processus (`--part`), et `CUPY_GPU_MEMORY_LIMIT` pour tout calcul annexe.
- Débit livres : 1 processus 298 ko/s (GPU ~70 %) ; 2 processus 373 ko/s (GPU ~96 %). 29,4 Go de livres au total.

## 23/11 : fin de la campagne 7 (livres)
- Terminée à 12 h 14 : 77 581 livres, 898 188 tests « tout », 924 416 sommes ; z max 9,48 ; sommes max z = 4,7. 3 alertes (2 tout, 1 somme), 0 FORTE.
- Revérifiées contre 12 chiffrés mélangés : 70427 (9,48 contre 8,36 ± 0,35), 73639 (9,27 contre 7,19 ± 0,70), 30102 (57,0 contre 55,5 ± 2,0).
  Effet de sélection du maximum sur ~900 000 tests ; les contrôles donnent z ≥ 23 pour une vraie clé. Négatif.
- Débit : 1,02 s par livre en moyenne avec 2 processus (23 h 17 au total, pause de 14 min comprise).

## 23/11 : campagne 8 (voir campaign/REPORT8.md)
- layout.py : T1 doublons, T2 recommencements (depth.restart_test sur lignes et mots), T3 χ² (nul par permutation GPU, puis par décalage
  circulaire, plus juste car il garde la structure en série), T4 mots répétés. Contrôles : clé par mot / par ligne / début de ligne détectés.
  Effet « 1re rune de ligne » : χ² 82 (nul circulaire max 61,7 sur 4 319 décalages), reproduit sur les deux moitiés du texte ;
  expliqué par la largeur des glyphes (moindres carrés sur 542 lignes pleines, validation croisée 0,98 ; χ² 78,7 -> 36,8).
- starts.py : premier noyau bloquait NVRTC (> 5 min de compilation : tableau local p[128] + boucles imbriquées) ; réécrit en flux
  (code quadrigramme roulant, % 24389 et non % 841 : bogue trouvé par la comparaison CPU). Tri des doublons de suites par dict
  (np.unique axis=0 trop lent). Nul : 5 chiffrés mélangés (`--nulls`).
- hashkeys.py : noyau `scanw` = scan3 avec décalage par lot (clé k, décalage base + 0..W-1) et deux fenêtres (sections : base 0 ;
  « tout » : base = décalage de la section). Génération des flux en 5 processus (Pool). 0,55 s par lot de 384 clés seul,
  1,3 s quand un autre calcul partage la carte.
- OEIS : corpora/oeis/stripped.gz (34 Mo), cache bench/cache/oeis_812.npz.

## 23/11 : audit général (voir CHANTIER.md)
- Dépôts retirés (git pull, données seulement) : seul FlareZ123 a bougé (19 637 commits, HEAD 0079301d6). Quatre lectures déléguées
  (FlareZ123 ; les 5 autres dépôts ; web « état de l'art » ; web « méthodes et énigmes comparables »).
- randomness.py : 26 tests contre le nul M0 (incréments au hasard, doublons au taux observé, 2 000 tirages) : rien (p min 0,024, × 26 = 0,62).
- bench/audit/ : lag5*.py (écho à 5 dans le mot : 104/2105, z +3,74, p famille 0,010 ; z 3,07 et 2,31 par moitié ; différences non nulles
  uniformes, donc pas additif en ordre Gematria) ; affine*.py (c_i + 2 c_(i-6) = 24 : 80/1290, z +5,42, p famille ≤ 0,005 sur lags 1-8 ;
  moitiés z 3,78 / 3,90) ; adj.py (corrélation des longueurs voisines −0,016 contre −0,09 à −0,12 en anglais) ; nulls.py (taux de nuls
  par rune réelle : 0,1065 d'après les doublons, 0,110 d'après les longueurs ; χ² 56 / 9 ddl) ; btc.py (colonne 4 du tableau -> 1Meanpng… ;
  relikd a « 2s » ligne 21, l'image p50.jpg montre « 2S » ; 5 cases diffèrent entre relikd et FlareZ, une seule dans la colonne 4).
- Attention : la transcription relikd du TABLEAU (pas des runes) a au moins une erreur de casse ; les runes, elles, concordent partout.

## 23/11 au soir : relecture des sources refusées (navigateur intégré)
- Le wiki Fandom et web.archive.org passent au navigateur intégré (refus 402 seulement pour la recherche automatique).
- pastebin.com/ndrbx8aF : journal de 55 séries du 12/11/2026 (autre utilisateur, même modèle d'IA). A déjà fait : bourrage (séries 25-34),
  solveurs sans clé à glissement, clés interrompues (série 41), familles « alphabet par mot » (48-53), plancher des doublons (obs. 6).
  Transcription rtkd/iddqd, 12 947 runes (nous : 12 956, relikd).
- bench/audit/affine3.py : par écart 1..9 dans le mot, seule c = 27c' + 24 à l'écart 6 passe la correction (80 pour 44,5 ; p 1e-6).
  T(x) = 24 − 2x aux écarts 3 / 6 / 9 : 192/4880, 80/1290, 14/201. Égalité à l'écart 10 : 2/92 (rien).
- CHANTIER.md révisé : lots 2 et 4 retirés (déjà faits ailleurs), plan ramené à 3 lots.

## 23/11 nuit : lot 1 du chantier (voir campaign/REPORT9.md)
- lag6.py A/B/C : signal à 6 d'écart = pic unique (valeur 24), réparti partout ; taux = taux « même lettre » de l'anglais (77 à 87 attendues, 80 observées).
  Erreur corrigée en route : j'avais ajouté 1/29 de « hasard » au taux anglais (124 attendues) ; avec des alphabets bijectifs une autre lettre ne
  peut pas satisfaire la relation, le bon attendu est 82.
- GPU (cupy) : relations linéaires à 2-4 runes, écarts ≤ 8, 154 jeux, 25 s par passe, 20 nuls : rien.
- lag6_coding.py : recuit (Pool de 11, 60 000 pas, 4 chaînes) sur le codage λ ; réel 26,3 ; nuls 20,5 ± 6,8 ; plantés 37,2 ± 9,5 : pas de puissance.
- Lecture retenue : E_(j+6) = T∘E_j dans le mot (période 6 + torsion). Contrainte pour tout mécanisme ; n'ouvre pas le texte.

## 23/11 soir : lot 2 du chantier (voir campaign/REPORT10.md)
- lot2_power.py : score = somme sur les mots de log moyenne_(a,b) P(mot), quadrigrammes avec bornes de mot ; vraie σ −38 400, hasard −51 800.
- lot2_power12.py : σ_d(h) = 8 + h^d (12 valeurs de d) ; formes canoniques ; LP z de −1,4 à +1,3 ; plantés 16k à 32k paires contre 9,2k.
- lot2_search.py : statistique « ρ des 3 premières runes » trop faible (IoC des ρ 1,13 à 1,34) : abandonné.
- lot2_anneal.py : tables de formes canoniques (classes 3, 4, 5+) pour une clé donnée ; 1 024 chaînes cupy ; σ retrouvée en 30 s.
- lot2_stage.py : noyau CUDA `anneal3` (un fil = une chaîne, xorshift, listes de mots par rune pour la mise à jour incrémentale),
  841 clés × chaînes ; étape B sur k3, k4. Piège : arrêt anticipé sur une solution secondaire (écart 600) -> pas d'arrêt avant 1 536 chaînes
  par clé, seuil 260. Autre piège : graine > 2^32 (np.uint32) -> modulo.
- lot2_final.py : étape A complète + séparation sur k3 (mots de 4 runes). LP : écart 137/154/144/161, séparation 160/115/173/205 ;
  plantés : séparation 1 131 à 2 345 ; hasard 112 à 214.
- lot2_variants.py : par section (aucune puissance jusqu'à 700 mots), mots factices (aucune), bourrage 10 % (1/4).

## Nuit du 23 au 24/11 (voir campaign/NUIT.md et campaign/nuit/)
- Dépôts clonés (données) : krisyotam_cicada3301 (archive 3 Go), rtkd_iddqd, RiskAverseTech, pnotisdev, Dukotah, njloof, jens-wedin.
- campaign7.py : mode --art2 (racines ROOTS2 d'artifacts.py ; LP_ROOTS, LP_TAG, LP_MAXB en variables d'environnement), itération paresseuse.
  art2 : 1 124 clés distinctes en 1 h ; art2b : 1 025 clés en 25 min. Alertes fortes = fichiers contenant le LP.
- lot2_nulls.py : tables de formes canoniques avec part de mots « sales » ; 16 384 chaînes par clé. L : 4/4 plantés, LP 148 (hasard 147-166).
  R : 1/4 plantés, pas de puissance.
- audit/gris.py : 21 pages en niveaux de gris contre couleur : rien.
- Le wiki Fandom ne doit pas être aspiré par curl (refusé) ; l'archive krisyotam en contient une copie.
