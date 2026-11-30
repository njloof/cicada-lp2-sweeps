# Page 56 : recherche du hachage dans les archives du web (24-26/11/2026, terminé)

Cible (64 octets) : `36367763ab73…c2a8b4`. Fonctions testées : SHA-512, SHA3-512, BLAKE2b-512, Whirlpool (pages ≤ 300 Ko),
à l'endroit et à l'envers. Variantes de chaque page : brute, réécriture de la passerelle annulée (`.onion.to` → `.onion`, etc.),
sans fin de ligne, sans espaces aux bords, LF↔CRLF ; pour Common Crawl aussi la réponse HTTP complète et le corps décodé ; plus l'adresse elle-même.
Contrôle positif : une page plantée, réécrite par une passerelle, est retrouvée (SHA-512 et Whirlpool). Code : `bench/p56_*.py`.

Pourquoi les passerelles tor2web : les sites .onion ne sont pas archivés directement par Common Crawl ni par archive.today ;
ils le sont quand un robot les a visités via une passerelle publique (onion.to, onion.city, onion.link, tor2web.org…).
Aucune équipe ne l'avait fait (pnotisdev l'indique comme non couvert).

## Résultats
| source | ce qui a été fait | résultat |
|---|---|---|
| archive.today | 8 adresses .onion de Cicada × 17 écritures (direct + 16 passerelles) = 136 recherches | aucune copie. Liste complète des passerelles bloquée par un CAPTCHA (non contourné) |
| Wayback, adresses de Cicada via passerelles | 275 captures listées, 13+ contenus distincts hachés ; 3 copies de janvier 2014 jamais archivées ailleurs (page « Patience is a virtue » de cu343l33…, servie par onion.to) | aucune correspondance |
| Common Crawl, toutes passerelles, 2013-2019 | index complet : 1 560 tranches (collection × passerelle), 234 891 captures, 99 963 contenus distincts, tous hachés (26/11, 8 h 53) | aucune correspondance |
| Wayback, toutes passerelles, 2013-2014 | 10 572 pages texte distinctes sur 10 574 (2 illisibles) | **aucune correspondance** |
| Wayback, 2015-2017 | 193 000 pages texte : ~7 jours au débit permis par Wayback | non fait (abandonné : la page 56 date de janvier 2014) |

## Limites
- Common Crawl a bloqué l'adresse après un débit trop élevé (54 requêtes simultanées) : reprise automatique plus douce dès la levée.
- Wayback limite à ~20 pages/minute : 2013-2014 (~13 000 pages) en ~11 h ; tout (~204 000) en ~7 jours.
- Une copie archivée n'est pas forcément identique octet pour octet à la page d'origine (passerelle, compression) : un négatif ici
  n'exclut pas la page, il exclut seulement ces copies.

## Bilan (26/11/2026)
Recherche terminée : archive.today, Wayback (onions de Cicada + toutes passerelles 2013-2014) et Common Crawl (toutes passerelles 2013-2019) : **aucune correspondance**.
Limite : une copie archivée peut différer octet pour octet de la page d'origine ; le négatif n'exclut que ces copies. Non fait : Wayback 2015-2017 (~193 000 pages, jugé peu utile).
- 28/11 : la liste Wayback complète (toutes passerelles, toutes années) est finie : 429 383 captures listées dans `wb_all.jsonl` ; seules celles de 2013-2014 ont été téléchargées et hachées.
