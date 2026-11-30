# Campagne 7 (livres) : rapport

Généré le 2026-11-23 12:14.

Clés testées : 77581. Balayage tolérant aux interruptions (blocs de 300 symboles, glissement de ±1 cran entre blocs), alphabets quelconques, formes chaînée (doublons sautés ou consommés) et z29.

## Clé continue sur tout le texte
- tests : 898188 ; z max 9.48 ; à z ≥ 9 : 2

| z | clé | variante | forme | décalage |
|---|---|---|---|---|
| 9.48 | corpora/lot3/70427.txt | gp|fwd | chain|consume | 19050784 |
| 9.27 | corpora/lot3/73639.txt | gp|rev | z29|skip | 245857 |
| 8.80 | corpora/lot3/70427.txt | gp|fwd | chain|skip | 19049363 |
| 8.76 | corpora/lot3/10599.txt | letters|fwd | chain|skip | 72571 |
| 8.58 | corpora/lot3/70427.txt | letters|rev | chain|consume | 519506 |
| 8.57 | corpora/lot3/73639.txt | gp|rev | chain|skip | 247017 |
| 8.46 | corpora/lot4/28042.txt | gp|fwd | chain|skip | 349374 |
| 8.43 | corpora/lot3/51294.txt | gp|fwd | z29|skip | 315832 |
| 8.41 | corpora/lot2/79291.txt | gp|rev | chain|consume | 241522 |
| 8.34 | corpora/lot3/2762.txt | letters|fwd | z29|skip | 356893 |
| 8.34 | corpora/lot3/2709.txt | gp|fwd | chain|consume | 210431 |
| 8.33 | corpora/lot3/55388.txt | letters|rev | chain|consume | 218249 |
| 8.32 | corpora/lot3/24920.txt | gp|rev | z29|skip | 140307 |
| 8.32 | corpora/lot3/11800.txt | letters|rev | chain|consume | 4922040 |
| 8.30 | corpora/lot4/18415.txt | letters|rev | z29|skip | 20412 |

## Clé qui recommence à chaque section (somme des 9 meilleurs z)
- chain|skip : 308148 tests, moyenne 47.6, écart-type 3.46, max 63.4 (z = 4.6)
  - 63.4 (z = 4.6) corpora/lot3/673.txt letters|rev
  - 62.7 (z = 4.4) corpora/lot3/70427.txt gp|rev
  - 61.7 (z = 4.1) corpora/lot3/70427.txt letters|rev
  - 61.4 (z = 4.0) corpora/lot2/29765.txt letters|rev
  - 61.1 (z = 3.9) corpora/lot3/70427.txt gp|fwd
- chain|consume : 308136 tests, moyenne 47.6, écart-type 3.46, max 63.7 (z = 4.7)
  - 63.7 (z = 4.7) corpora/lot3/70427.txt gp|fwd
  - 62.5 (z = 4.3) corpora/lot3/673.txt letters|fwd
  - 62.4 (z = 4.3) corpora/lot2/29765.txt gp|rev
  - 62.2 (z = 4.2) corpora/lot3/11800.txt gp|fwd
  - 62.1 (z = 4.2) corpora/lot3/70427.txt letters|rev
- z29|skip : 308132 tests, moyenne 47.4, écart-type 3.44, max 62.6 (z = 4.4)
  - 62.6 (z = 4.4) corpora/lot3/70427.txt gp|rev
  - 62.1 (z = 4.3) corpora/lot3/11800.txt gp|fwd
  - 62.0 (z = 4.2) corpora/lot2/29765.txt gp|fwd
  - 61.5 (z = 4.1) corpora/lot3/673.txt gp|fwd
  - 61.2 (z = 4.0) corpora/lot2/29765.txt gp|rev

Une alerte n'est PAS une solution : retrouver l'alphabet, lire un clair propre, ré-encoder jusqu'au chiffré exact, puis faire vérifier par la communauté.
