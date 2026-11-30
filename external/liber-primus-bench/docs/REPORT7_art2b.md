# Campagne 7 (art2b) : rapport

Généré le 2026-11-24 02:51.

Clés testées : 1025. Balayage tolérant aux interruptions (blocs de 300 symboles, glissement de ±1 cran entre blocs), alphabets quelconques, formes chaînée (doublons sautés ou consommés) et z29.

## Clé continue sur tout le texte
- tests : 14964 ; z max 16.85 ; à z ≥ 9 : 1

| z | clé | variante | forme | décalage |
|---|---|---|---|---|
| 16.85 | Dukotah_cicada3301/corpus/B-liber-primus/PAGES.json | gp|fwd | z29|skip | 28551 |
| 8.44 | Dukotah_cicada3301/liber-primus/data/keys/armada18/poe_complete_works.txt | b29|fwd | chain|consume | 2907600 |
| 8.23 | Dukotah_cicada3301/corpus/D-archives/TIMELINE.json | b28|rev | z29|skip | 8260704 |
| 8.09 | Dukotah_cicada3301/liber-primus/data/keys/armada18/poe_complete_works.txt | b29|fwd | chain|skip | 2901712 |
| 8.05 | RiskAverseTech_cicada-ioc/data/processed/registers_text.npz | b29|fwd | chain|consume | 3050480 |
| 8.01 | Dukotah_cicada3301/liber-primus/data/keys/armada19/stoker_dracula.txt | b29|rev | chain|skip | 6176 |
| 7.93 | Dukotah_cicada3301/liber-primus/data/keys/armada19/cervantes_don_quixote_ormsby.txt | b29|rev | chain|skip | 6180 |
| 7.81 | Dukotah_cicada3301/corpus/C-community/forums/cicadasolvers_com/wp_pages_p2.json | gp|fwd | z29|skip | 125064 |
| 7.78 | Dukotah_cicada3301/corpus/D-archives/TIMELINE.json | b29|fwd | z29|skip | 22402 |
| 7.60 | Dukotah_cicada3301/corpus/D-archives/TIMELINE.json | b28|fwd | z29|skip | 19601 |
| 7.60 | Dukotah_cicada3301/corpus/D-archives/TIMELINE.json | b28|fwd | chain|skip | 17316 |
| 7.55 | Dukotah_cicada3301/corpus/D-archives/TIMELINE.json | b28|rev | chain|consume | 8255781 |
| 7.55 | Dukotah_cicada3301/corpus/D-archives/TIMELINE.json | b28|fwd | chain|consume | 17216 |
| 7.50 | Dukotah_cicada3301/liber-primus/data/keys/armada18/poe_complete_works.txt | b29|rev | z29|skip | 2009 |
| 7.42 | Dukotah_cicada3301/liber-primus/data/keys/armada19/grimm_fairy_tales.txt | b29|rev | chain|skip | 6175 |

## Clé qui recommence à chaque section (somme des 9 meilleurs z)
- chain|skip : 7190 tests, moyenne 43.0, écart-type 5.10, max 119.2 (z = 14.9)
  - 119.2 (z = 14.9) RiskAverseTech_cicada-ioc/data/processed/registers_text.npz b29|fwd
  - 102.7 (z = 11.7) RiskAverseTech_cicada-ioc/data/processed/registers_text.npz b28|fwd
  - 90.4 (z = 9.3) RiskAverseTech_cicada-ioc/data/processed/registers_text.npz b29|rev
  - 76.2 (z = 6.5) RiskAverseTech_cicada-ioc/data/processed/registers_text.npz b28|rev
  - 74.0 (z = 6.1) Dukotah_cicada3301/corpus/B-liber-primus/PAGES.json b29|rev
- chain|consume : 7174 tests, moyenne 43.0, écart-type 4.98, max 72.1 (z = 5.8)
  - 72.1 (z = 5.8) Dukotah_cicada3301/corpus/B-liber-primus/PAGES.json b29|fwd
  - 69.9 (z = 5.4) Dukotah_cicada3301/corpus/B-liber-primus/PAGES.json b29|rev
  - 68.2 (z = 5.1) Dukotah_cicada3301/corpus/B-liber-primus/PAGES.json b28|rev
  - 68.2 (z = 5.1) Dukotah_cicada3301/corpus/B-liber-primus/PAGES.json b28|fwd
  - 66.5 (z = 4.7) Dukotah_cicada3301/corpus/C-community/twitter/1231507051321_user_tweets.xlsx b28|rev
- z29|skip : 7178 tests, moyenne 43.3, écart-type 12.75, max 499.9 (z = 35.8)
  - 499.9 (z = 35.8) Dukotah_cicada3301/corpus/C-community/wikis/uncovering-cicada/export_cur_00280.xml num29|fwd
  - 499.2 (z = 35.8) Dukotah_cicada3301/corpus/C-community/wikis/uncovering-cicada/export_cur_00280.xml num28|fwd
  - 424.5 (z = 29.9) Dukotah_cicada3301/corpus/B-liber-primus/PAGES.json num28|fwd
  - 391.1 (z = 27.3) Dukotah_cicada3301/corpus/B-liber-primus/PAGES.json num29|fwd
  - 355.9 (z = 24.5) RiskAverseTech_cicada-ioc/data/processed/pages.json num29|fwd

Une alerte n'est PAS une solution : retrouver l'alphabet, lire un clair propre, ré-encoder jusqu'au chiffré exact, puis faire vérifier par la communauté.
