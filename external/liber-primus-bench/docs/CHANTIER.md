
## 28/11 02:14 — lot2_mix, orthographe runique (R), vrai Liber Primus : NÉGATIF
- 841 clés × 49 152 chaînes. Médiane −78,3 ; meilleures clés 340 (51,3), 641 (41,4), 258 (40,3). Aucune alerte (seuil 120).
- Témoin hasard R (121 clés × 12 288 chaînes) : meilleur 22,9, médiane −79. L'écart du meilleur s'explique par 7× plus de clés et 4× plus de chaînes (valeur extrême) ; pas de clé isolée nettement au-dessus des autres (51 / 41 / 40), contrairement au texte planté (vraie clé loin devant).
- La famille « alphabet caché + affine par mot + nuls ≤1 par mot + clé (k1,k2) » est donc fermée pour les deux orthographes, dans la limite de la puissance de recherche (~1e-4 par chaîne en R).
- La file automatique (queue.sh) prend le relais : DJU BEI livres, suites, fichiers Cicada, lot 2 bis, DJU BEI large.

## 29/11 13:40 — bilan de la file
- DJU BEI × 77 581 livres (Δ 5000..6600) : NÉGATIF, meilleur 2,0 (bruit ~−6..+5, plantés ~110).
- DJU BEI × suites de nombres (54) : NÉGATIF (−1,8). × archive complète Cicada (1 122) : NÉGATIF (1,1).
- DJU BEI × fichiers Cicada (204) : 108,8 = ARTEFACT. La clé est le Liber Primus lui-même (lp2-corpus.json de FlareZ123) : k ≈ c, donc p = c − k + 3 ≈ « OOOO… » constant, que le modèle de quadrigrammes R note positivement. Faiblesse à corriger si on réutilise le scanner : exclure les clés qui contiennent le LP, pénaliser les suites constantes.
- lot2 bis (≤1 nul par mot) : contrôles plantés FAIBLES — plante1 vraie clé 1re mais de justesse (63,4 contre 61,7), plante2 vraie clé hors du top 10 (39,6 contre 54,2). Avec 4 096 chaînes la méthode n'a pas la puissance voulue ; le passage LP (24 576 chaînes, en cours, meilleur 66) ne pourra être qu'INDICATIF, pas une exclusion.
- 29/11 20:52 lot2 bis LP (24 576 chaînes) : meilleur 66,1 (clé 340), puis 60,3 / 59,5 ; aucune clé détachée. Indicatif seulement (contrôles plantés faibles).

## 30/11 21:42 — fin de la file automatique
- DJU BEI × 77 581 livres, écarts élargis Δ 3000..9000 : NÉGATIF, meilleur 2,8 (plantés ≈ 110, bruit ≤ 3).
- Bilan de la file (27/11 → 30/11) : tout négatif ; seul score élevé = artefact vérifié (clé = le Liber Primus lui-même).
- Temps de calcul total du projet (16/11 → 30/11) : ≈ 190 h d'après les journaux, sur une RTX 4060.
- Code et rapports publiés le 30/11 (dépôt GitHub public liber-primus-bench).
