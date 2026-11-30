# Campagne 7 (seq) : rapport

Généré le 2026-11-22 12:45.

Clés testées : 54. Balayage tolérant aux interruptions (blocs de 300 symboles, glissement de ±1 cran entre blocs), alphabets quelconques, formes chaînée (doublons sautés ou consommés) et z29.

## Clé continue sur tout le texte
- tests : 156 ; z max 6.64 ; à z ≥ 9 : 0

| z | clé | variante | forme | décalage |
|---|---|---|---|---|
| 6.64 | n-totient(n)_mod28 | num|fwd | chain|skip | 76312 |
| 6.44 | e_base29_mod28 | num|fwd | chain|skip | 184315 |
| 5.99 | n*premier_mod28 | num|fwd | chain|consume | 45833 |
| 5.99 | e_base29_mod29 | num|fwd | chain|skip | 184315 |
| 5.89 | phi_base29_mod29 | num|fwd | chain|consume | 19959 |
| 5.88 | n*premier_mod29 | num|fwd | z29|skip | 111687 |
| 5.76 | p(p-1)_mod28 | num|fwd | chain|skip | 167791 |
| 5.75 | sigma(n)_mod28 | num|fwd | chain|skip | 717 |
| 5.74 | premiers^2_mod28 | num|fwd | z29|skip | 71249 |
| 5.69 | p(p-1)_mod29 | num|fwd | z29|skip | 144263 |
| 5.66 | phi_base29_mod29 | num|fwd | z29|skip | 29785 |
| 5.63 | sqrt2_base10_mod29 | num|fwd | chain|skip | 132325 |
| 5.63 | sqrt2_base10_mod28 | num|fwd | chain|skip | 132325 |
| 5.62 | sqrt2_base10_mod29 | num|fwd | chain|consume | 53926 |
| 5.62 | sqrt2_base10_mod28 | num|fwd | chain|consume | 53926 |

## Clé qui recommence à chaque section (somme des 9 meilleurs z)
- chain|skip : 52 tests, moyenne 47.2, écart-type 2.12, max 51.5 (z = 2.1)
  - 51.5 (z = 2.1) ecarts_premiers_mod28 num|fwd
  - 51.0 (z = 1.8) e_base10_mod29 num|fwd
  - 51.0 (z = 1.8) e_base10_mod28 num|fwd
  - 50.7 (z = 1.7) sigma(n)_mod28 num|fwd
  - 49.4 (z = 1.1) ecarts_premiers_mod29 num|fwd
- chain|consume : 52 tests, moyenne 47.5, écart-type 1.97, max 52.4 (z = 2.5)
  - 52.4 (z = 2.5) sigma(n)_mod28 num|fwd
  - 50.6 (z = 1.6) nb_diviseurs(n)_mod29 num|fwd
  - 50.0 (z = 1.3) nb_diviseurs(n)_mod28 num|fwd
  - 49.8 (z = 1.1) premiers^2_mod28 num|fwd
  - 49.7 (z = 1.1) somme_premiers_mod28 num|fwd
- z29|skip : 52 tests, moyenne 47.0, écart-type 2.00, max 52.1 (z = 2.5)
  - 52.1 (z = 2.5) sigma(n)_mod28 num|fwd
  - 50.0 (z = 1.5) nb_diviseurs(n)_mod29 num|fwd
  - 49.9 (z = 1.4) ecarts_premiers_mod29 num|fwd
  - 49.7 (z = 1.3) totient(n)_mod28 num|fwd
  - 49.5 (z = 1.2) n-totient(n)_mod29 num|fwd

Une alerte n'est PAS une solution : retrouver l'alphabet, lire un clair propre, ré-encoder jusqu'au chiffré exact, puis faire vérifier par la communauté.
