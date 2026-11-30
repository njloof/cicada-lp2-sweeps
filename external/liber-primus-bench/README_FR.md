# Liber Primus : banc d'essai GPU et résultats négatifs

*(English summary below.)*

Banc de cryptanalyse GPU pour les pages non résolues du **Liber Primus** de Cicada 3301 : pages 0 à 55, 12 956 runes, Gematria Primus à 29 runes.

**Rien n'est déchiffré.** Ce dépôt publie surtout des **résultats négatifs vérifiés**. Chaque campagne est accompagnée :
- d'un contrôle positif : un faux texte chiffré avec une solution cachée, que le programme doit retrouver ;
- d'un contrôle nul : des textes au hasard, qui fixent le niveau du bruit.

Le but est d'éviter aux autres de refaire ces essais et de leur permettre de les reproduire.

Travail mené du 16/11/2026 au 30/11/2026, environ 190 h de calcul sur une seule RTX 4060 (8 Go).

## Règles suivies
- Le banc retrouve d'abord les 9 sections déjà résolues, et leur ré-encodage redonne exactement le chiffré (`bench/verify_solved.py`).
- Une piste ne devient une solution que si elle redonne exactement tout le texte chiffré. Quelques mots anglais isolés ne prouvent rien.
- Les dépôts tiers sont lus comme des données : leur code n'est jamais exécuté ni importé.

## Résultats principaux
Chaque résultat a son rapport détaillé dans `docs/`.

| Hypothèse | Résultat | Rapport |
|---|---|---|
| Clé courante tirée d'un livre anglais (Project Gutenberg, ~78 000 livres), clé continue, chaînée par section, décimée s = 2..10, plusieurs translittérations | négatif | REPORT.md → REPORT5.md, REPORT7_livres.md |
| Clés tirées des fichiers de Cicada 2012-2016, de suites de nombres (OEIS, premiers, totients…) et de l'archive complète | négatif | REPORT7_*.md |
| Autokey, cribs, profondeur, interruptions rares | négatif | REPORT6.md, REPORT7.md, REPORT8.md |
| Alphabet caché + transformation affine libre par mot + clé (famille « lot 2 »), deux orthographes du clair | famille exclue (dans la limite de puissance mesurée) | REPORT10.md, CHANTIER.md |
| Même famille avec au plus un nul par mot | indicatif seulement : contrôles plantés trop faibles | CHANTIER.md |
| « Torsion » contre « réparation » (pnotisdev R3/R4) pour la relation T(x) = 24 − 2x à 6 runes d'écart | non tranché ; **l'écho à 5 runes est indispensable** ; R3 exclu en orthographe lettre par lettre | REPORT9.md, REPORT11.md |
| L'espace entre deux mots compte comme une position | négatif (contrôle positif détecté 100 fois sur 100) | REPORT11.md |
| DJU BEI (seule répétition de 6 runes, positions 6 555 et 12 950) comme ancre d'une clé tirée d'un livre : 77 581 livres, écarts 5 000-6 600 puis 3 000-9 000 | négatif (plantés ≈ 110, bruit ≤ 3) | CHANTIER.md |
| Page 56 originale : copies dans Common Crawl, Wayback et archive.today | aucune correspondance | RAPPORT_P56.md |

Le bilan général et les questions ouvertes sont dans `docs/BILAN.md` et `docs/CHANTIER.md`. Les pistes non testées sont dans `docs/PISTES_SUIVANTES.md`.

Faux positif connu : un score de 108,8 dans la recherche DJU BEI sur les fichiers de Cicada. La « clé » était le Liber Primus lui-même, ce qui donne un clair constant (« OOOO… ») que le modèle de quadrigrammes note à tort positivement.

## Organisation
- `bench/` : tout le code (Python, NumPy, CuPy et noyaux CUDA).
- `bench/audit/` : petits tests statistiques.
- `docs/` : rapports en français, un par campagne.
- `results/` : journaux et résumés JSON des campagnes. Les fichiers lourds (> 2 Mo, `.npz`, `.jsonl` complets) sont exclus.

## Reproduire
1. Installer Python 3.12, puis `pip install -r requirements.txt`. Il faut une carte NVIDIA et CuPy pour CUDA 12.
2. Cloner les données tierces dans `untrusted/`. Elles sont lues comme des données uniquement. Commits utilisés :

   | Dossier | Dépôt | Commit |
   |---|---|---|
   | `untrusted/cicada-solvers_cicada-library` | https://github.com/cicada-solvers/cicada-library | 8974594 |
   | `untrusted/relikd_LiberPrayground` | https://github.com/relikd/LiberPrayground | 719380e |
   | `untrusted/FlareZ123_liber-primus` | https://github.com/FlareZ123/liber-primus | 0079301d6 |
   | `untrusted/pnotisdev_cicada3301` | https://github.com/pnotisdev/cicada3301 | 15200c6 |
   | `untrusted/krisyotam_cicada3301` | https://github.com/krisyotam/cicada3301 | 76d3ee8 |

   Consultés aussi : Dukotah/cicada3301, Leo-Y-Zhang/LiberPrimusAnalysis, RiskAverseTech/cicada-ioc, TheronEagle/liber-primus-research, jens-wedin/liber-primus, murphyaidanbusiness-ux/liberprimus, njloof/cicada-lp2-sweeps, rtkd/iddqd.
3. Télécharger les livres : `python bench/fetch_corpora.py`. Ils vont dans `corpora/`.
4. Vérifier le banc : `python bench/verify_solved.py` doit afficher PASSED.
5. Lancer les campagnes : voir l'en-tête de chaque script. `bench/queue.sh` enchaîne les dernières. Le fichier `STOP` à la racine met tout en pause proprement.

Les commentaires et rapports sont en français.

---

## English summary

GPU cryptanalysis bench for the unsolved Liber Primus pages (0–55, 12,956 runes). **Nothing is decrypted.** This repo publishes **verified negative results**. Every campaign has:
- a positive control: a planted ciphertext that must be recovered;
- a null control: random texts that set the noise floor.

The bench first reproduces the 9 solved sections exactly (`bench/verify_solved.py`).

Excluded, within the tested conventions:
- running keys from ~78k Project Gutenberg books (continuous, chained, decimated);
- Cicada 2012–2016 files and number sequences as keys;
- the "hidden alphabet + per-word affine + key" family;
- the "word space counts as a position" hypothesis;
- the DJU BEI repeat (positions 6555/12950) explained by a book running key, for gaps 3000–9000;
- page 56 copies in Common Crawl, Wayback and archive.today.

Other findings:
- Torsion vs. repair (pnotisdev R3/R4) is undecided, but any mechanism must also produce the lag-5 echo.

Reports, in French, are in `docs/`. The table above links each result to its report.

Licence : MIT (code). Les données tierces gardent leurs licences d'origine.
