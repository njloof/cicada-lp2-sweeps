# Campagne 7 (art) : rapport

Généré le 2026-11-22 12:57.

Clés testées : 181. Balayage tolérant aux interruptions (blocs de 300 symboles, glissement de ±1 cran entre blocs), alphabets quelconques, formes chaînée (doublons sautés ou consommés) et z29.

## Clé continue sur tout le texte
- tests : 1770 ; z max 8.53 ; à z ≥ 9 : 0

| z | clé | variante | forme | décalage |
|---|---|---|---|---|
| 8.53 | FlareZ123_liber-primus/resources/external/cicada2013-crowley-book-of-law-2013-gp-wordlengths.json | b29|fwd | chain|skip | 9 |
| 7.38 | FlareZ123_liber-primus/resources/external/cicada2013-crowley-book-of-law-2013-gp-wordlengths.json | b29|rev | chain|skip | 16939 |
| 6.92 | FlareZ123_liber-primus/resources/control/latin-vulgate-latin26-normalized.txt | gp|rev | chain|skip | 4350 |
| 6.66 | FlareZ123_liber-primus/resources/control/emerson_essays_2944.txt | b28|fwd | z29|skip | 229464 |
| 6.63 | FlareZ123_liber-primus/resources/external/cicada2013-crowley-book-of-law-2013-gp-wordlengths.json | b29|rev | chain|consume | 58668 |
| 6.55 | FlareZ123_liber-primus/resources/liber-primus/13.jpg | b28|rev | chain|skip | 1942517 |
| 6.53 | FlareZ123_liber-primus/resources/external/cicada2013-crowley-book-of-law-2013-gp-wordlengths.json | b29|fwd | chain|consume | 14874 |
| 6.51 | FlareZ123_liber-primus/resources/control/duko_round27_english_quadgrams.txt | gp|rev | chain|consume | 241957 |
| 6.47 | FlareZ123_liber-primus/resources/control/latin-vulgate-latin26-wholewords.txt | gp|rev | chain|skip | 4348 |
| 6.39 | FlareZ123_liber-primus/resources/liber-primus/13.jpg | b29|fwd | z29|skip | 1600455 |
| 6.38 | FlareZ123_liber-primus/resources/control/beowulf_oe_gp_profile_corrected.json | gp|rev | chain|skip | 45458 |
| 6.32 | FlareZ123_liber-primus/resources/cicada2013-twitter-hex-stream.txt | hb29|fwd | chain|consume | 13005 |
| 6.28 | FlareZ123_liber-primus/resources/external/cicada2013-crowley-book-of-law-2013-gp-wordlengths.json | b28|rev | chain|skip | 16879 |
| 6.25 | FlareZ123_liber-primus/resources/liber-primus/03.jpg | b28|fwd | chain|consume | 59769 |
| 6.24 | FlareZ123_liber-primus/resources/derived/2012-bookcode-gp-wordlengths.json | b28|rev | chain|skip | 105698 |

## Clé qui recommence à chaque section (somme des 9 meilleurs z)
- chain|skip : 838 tests, moyenne 46.6, écart-type 9.91, max 113.7 (z = 6.8)
  - 113.7 (z = 6.8) FlareZ123_liber-primus/resources/external/cicada2013-crowley-book-of-law-2013-gp-wordlengths.json b29|fwd
  - 110.5 (z = 6.5) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json b29|fwd
  - 108.3 (z = 6.2) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json b29|rev
  - 103.7 (z = 5.8) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json b28|rev
  - 103.7 (z = 5.8) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json b28|fwd
- chain|consume : 838 tests, moyenne 46.6, écart-type 9.52, max 107.8 (z = 6.4)
  - 107.8 (z = 6.4) FlareZ123_liber-primus/resources/external/cicada2013-crowley-book-of-law-2013-gp-wordlengths.json b29|fwd
  - 107.0 (z = 6.4) FlareZ123_liber-primus/resources/external/cicada2013-crowley-book-of-law-2013-gp-wordlengths.json b28|fwd
  - 102.7 (z = 5.9) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json b29|rev
  - 95.7 (z = 5.2) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json b29|fwd
  - 92.2 (z = 4.8) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json b28|rev
- z29|skip : 838 tests, moyenne 46.6, écart-type 10.09, max 123.3 (z = 7.6)
  - 123.3 (z = 7.6) FlareZ123_liber-primus/resources/external/cicada2013-crowley-book-of-law-2013-gp-wordlengths.json b29|fwd
  - 112.3 (z = 6.5) FlareZ123_liber-primus/resources/external/cicada2013-crowley-book-of-law-2013-gp-wordlengths.json b28|fwd
  - 107.7 (z = 6.1) FlareZ123_liber-primus/resources/external/cicada2013-crowley-book-of-law-2013-gp-wordlengths.json b29|rev
  - 103.2 (z = 5.6) FlareZ123_liber-primus/resources/external/cicada2013-crowley-book-of-law-2013-gp-wordlengths.json b28|rev
  - 95.0 (z = 4.8) FlareZ123_liber-primus/resources/external/cicada2012-mabinogion-gutenberg5160-gp-wordlengths.json b29|fwd

Une alerte n'est PAS une solution : retrouver l'alphabet, lire un clair propre, ré-encoder jusqu'au chiffré exact, puis faire vérifier par la communauté.
