# Campagne 7 (art2) : rapport

Généré le 2026-11-24 02:10.

Clés testées : 1122. Balayage tolérant aux interruptions (blocs de 300 symboles, glissement de ±1 cran entre blocs), alphabets quelconques, formes chaînée (doublons sautés ou consommés) et z29.

## Clé continue sur tout le texte
- tests : 11322 ; z max 12.80 ; à z ≥ 9 : 22

| z | clé | variante | forme | décalage |
|---|---|---|---|---|
| 12.80 | krisyotam_cicada3301/archives/cijhho/2017/additional docs/4chan threads/_x_ - Paranormal » Thread #18491379.pdf | b29|fwd | z29|skip | 6951549 |
| 12.38 | krisyotam_cicada3301/archives/cijhho/2017/additional docs/4chan threads/_x_ - Paranormal » Thread #18491379.pdf | b28|fwd | z29|skip | 6928245 |
| 12.11 | krisyotam_cicada3301/archives/cijhho/2017/additional docs/4chan threads/_x_ - Paranormal » Thread #18491379.pdf | b28|fwd | chain|skip | 6931791 |
| 12.04 | krisyotam_cicada3301/archives/cijhho/2017/additional docs/4chan threads/_x_ - Paranormal » Thread #18491379.pdf | b28|fwd | chain|consume | 6955667 |
| 11.91 | krisyotam_cicada3301/archives/cijhho/2017/additional docs/4chan threads/_x_ - Paranormal » Thread #18491379.pdf | b29|fwd | chain|consume | 6948782 |
| 11.73 | krisyotam_cicada3301/archives/cijhho/2017/additional docs/4chan threads/_x_ - Paranormal » Thread #18491379.pdf | b29|fwd | chain|skip | 6944460 |
| 11.17 | krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/cypherpunk connection/Julian Assange - Wikipedia.pdf | b29|fwd | z29|skip | 2971843 |
| 10.92 | krisyotam_cicada3301/archives/cijhho/2017/additional docs/4chan threads/_x_ - Paranormal » Thread #18491379.pdf | b29|rev | chain|consume | 753592 |
| 10.91 | krisyotam_cicada3301/archives/cijhho/2017/additional docs/4chan threads/_x_ - Paranormal » Thread #18491379.pdf | b29|rev | z29|skip | 739870 |
| 10.43 | krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/cypherpunk connection/Julian Assange - Wikipedia.pdf | b28|fwd | z29|skip | 2973698 |
| 10.41 | krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/cypherpunk connection/Julian Assange - Wikipedia.pdf | b29|fwd | chain|consume | 2968611 |
| 10.31 | krisyotam_cicada3301/archives/cijhho/2017/additional docs/4chan threads/_x_ - Paranormal » Thread #18491379.pdf | b28|rev | z29|skip | 745265 |
| 10.25 | krisyotam_cicada3301/archives/cijhho/2017/additional docs/4chan threads/_x_ - Paranormal » Thread #18491379.pdf | b29|rev | chain|skip | 736495 |
| 10.16 | krisyotam_cicada3301/archives/cijhho/2017/additional docs/4chan threads/_x_ - Paranormal » Thread #18491379.pdf | b28|rev | chain|skip | 733445 |
| 10.13 | krisyotam_cicada3301/archives/cijhho/2017/additional docs/4chan threads/_x_ - Paranormal » Thread #18491379.pdf | b28|rev | chain|consume | 749686 |

## Clé qui recommence à chaque section (somme des 9 meilleurs z)
- chain|skip : 5041 tests, moyenne 46.0, écart-type 8.67, max 149.8 (z = 12.0)
  - 149.8 (z = 12.0) krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/Michael D. stiber/twitter snapchot - 2016.bmp b28|fwd
  - 145.9 (z = 11.5) krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/Michael D. stiber/twitter snapchot - 2016.bmp b29|fwd
  - 133.1 (z = 10.1) krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/Michael D. stiber/twitter snapchot - 2016.bmp b29|rev
  - 121.9 (z = 8.8) krisyotam_cicada3301/archives/cijhho/2012/additional media/images/cicada's reddit user.bmp b29|rev
  - 121.6 (z = 8.7) krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/Michael D. stiber/twitter snapchot - 2016.bmp b28|rev
- chain|consume : 5038 tests, moyenne 46.0, écart-type 8.49, max 140.1 (z = 11.1)
  - 140.1 (z = 11.1) krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/Michael D. stiber/twitter snapchot - 2016.bmp b29|fwd
  - 133.6 (z = 10.3) krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/Michael D. stiber/twitter snapchot - 2016.bmp b28|fwd
  - 121.3 (z = 8.9) krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/Michael D. stiber/twitter snapchot - 2016.bmp b28|rev
  - 114.1 (z = 8.0) krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/Michael D. stiber/twitter snapchot - 2016.bmp b29|rev
  - 105.5 (z = 7.0) krisyotam_cicada3301/archives/cijhho/2012/additional media/images/cicada's reddit user.bmp b29|rev
- z29|skip : 5036 tests, moyenne 46.0, écart-type 13.74, max 585.3 (z = 39.2)
  - 585.3 (z = 39.2) krisyotam_cicada3301/archives/cijhho/Archive/Media coverage/cicada3301.boards.net/Tools/LPinPrimes.txt num29|fwd
  - 571.9 (z = 38.3) krisyotam_cicada3301/archives/cijhho/Archive/Media coverage/cicada3301.boards.net/Tools/LPinPrimes.txt num28|fwd
  - 146.6 (z = 7.3) krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/Michael D. stiber/twitter snapchot - 2016.bmp b29|fwd
  - 146.5 (z = 7.3) krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/Michael D. stiber/twitter snapchot - 2016.bmp b28|fwd
  - 128.4 (z = 6.0) krisyotam_cicada3301/archives/cijhho/EXTRA WIKI PAGES/We found traces of some Cicada Crypto group from 90S/Michael D. stiber/twitter snapchot - 2016.bmp b28|rev

Une alerte n'est PAS une solution : retrouver l'alphabet, lire un clair propre, ré-encoder jusqu'au chiffré exact, puis faire vérifier par la communauté.
