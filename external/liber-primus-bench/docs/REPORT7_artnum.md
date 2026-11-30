# Campagne 7 (artnum) : rapport

Généré le 2026-11-22 14:36.

Clés testées : 12. Balayage tolérant aux interruptions (blocs de 300 symboles, glissement de ±1 cran entre blocs), alphabets quelconques, formes chaînée (doublons sautés ou consommés) et z29.

## Clé continue sur tout le texte
- tests : 72 ; z max 8.34 ; à z ≥ 9 : 0

| z | clé | variante | forme | décalage |
|---|---|---|---|---|
| 8.34 | FlareZ123_liber-primus/resources/control/duko_round27_vectors.json | num28|fwd | z29|skip | 139 |
| 8.17 | FlareZ123_liber-primus/resources/control/duko_round27_vectors.json | num29|fwd | z29|skip | 146 |
| 7.99 | FlareZ123_liber-primus/resources/control/duko_round27_vectors_s2.json | num28|fwd | z29|skip | 134 |
| 7.91 | FlareZ123_liber-primus/resources/control/duko_round27_vectors_s2.json | num29|fwd | z29|skip | 147 |
| 5.75 | FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json | num29|fwd | chain|skip | 74889 |
| 5.74 | FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json | num28|fwd | chain|skip | 74889 |
| 5.42 | FlareZ123_liber-primus/resources/derived/cicada2013_liber_al_wordlengths.json | num29|fwd | chain|skip | 2637 |
| 5.42 | FlareZ123_liber-primus/resources/derived/cicada2013_liber_al_wordlengths.json | num28|fwd | chain|skip | 2637 |
| 5.21 | FlareZ123_liber-primus/resources/control/english_wordfreq_textblob.txt | num28|rev | chain|skip | 374 |
| 5.17 | FlareZ123_liber-primus/resources/control/orthodox-russian-wordlengths.json | num28|rev | chain|consume | 11430 |
| 5.15 | FlareZ123_liber-primus/resources/control/orthodox-russian-wordlengths.json | num29|rev | chain|consume | 11430 |
| 5.15 | FlareZ123_liber-primus/resources/control/english_wordfreq_textblob.txt | num29|rev | chain|skip | 12533 |
| 4.96 | FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json | num29|rev | z29|skip | 102812 |
| 4.96 | FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json | num28|rev | z29|skip | 102812 |
| 4.74 | FlareZ123_liber-primus/resources/control/english_wordfreq_textblob.txt | num29|fwd | chain|consume | 13151 |

## Clé qui recommence à chaque section (somme des 9 meilleurs z)
- chain|skip : 44 tests, moyenne 41.3, écart-type 3.44, max 50.4 (z = 2.6)
  - 50.4 (z = 2.6) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json num29|fwd
  - 50.4 (z = 2.6) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json num28|fwd
  - 46.7 (z = 1.6) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json num29|rev
  - 46.7 (z = 1.6) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json num28|rev
  - 45.8 (z = 1.3) FlareZ123_liber-primus/resources/control/english_wordfreq_textblob.txt num28|rev
- chain|consume : 44 tests, moyenne 40.9, écart-type 3.10, max 47.8 (z = 2.2)
  - 47.8 (z = 2.2) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json num29|rev
  - 47.8 (z = 2.2) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json num28|rev
  - 46.5 (z = 1.8) FlareZ123_liber-primus/resources/control/english_wordfreq_textblob.txt num29|fwd
  - 46.4 (z = 1.7) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json num29|fwd
  - 46.4 (z = 1.7) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json num28|fwd
- z29|skip : 44 tests, moyenne 59.5, écart-type 62.74, max 340.1 (z = 4.5)
  - 340.1 (z = 4.5) FlareZ123_liber-primus/resources/liber-primus/lp2-corpus.json num29|fwd
  - 339.6 (z = 4.5) FlareZ123_liber-primus/resources/liber-primus/lp2-corpus.json num28|fwd
  - 90.9 (z = 0.5) FlareZ123_liber-primus/resources/control/duko_round27_vectors_s2.json num29|fwd
  - 90.6 (z = 0.5) FlareZ123_liber-primus/resources/control/duko_round27_vectors_s2.json num28|fwd
  - 87.5 (z = 0.4) FlareZ123_liber-primus/resources/control/duko_round27_vectors.json num29|fwd

Une alerte n'est PAS une solution : retrouver l'alphabet, lire un clair propre, ré-encoder jusqu'au chiffré exact, puis faire vérifier par la communauté.
