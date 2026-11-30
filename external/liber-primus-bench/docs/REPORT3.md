# Campagne 3 : rapport

Généré le 2026-11-18 15:30.

## Hypothèses testées (toutes avec σ, τ ou π1, π2 quelconques, clé = un des livres)
- **cont** : forme chaînée, clé continue sur les 12 956 runes non résolues (p0 à p55 bout à bout), un seul décalage.
- **z29** : forme non chaînée c = π1(p) + π2(k) mod 29, section par section.
- **dec** : forme chaînée, clé décimée (une lettre sur s, s = 2..10), section par section.
- Clé lue à l'endroit et à l'envers, translittérations gp et letters, doublon skip/consume (chaîné).

## Interruptions F (sans calcul)
Dans les pages résolues, des F du clair passent en clair. Si c'était le cas ici, le chiffré aurait un excès de F. Observé : 458 F sur 12 956 runes, pour 447 attendus au hasard (z = +0,5). Le mécanisme « F du clair recopiés tels quels » est donc absent à grande échelle. Quelques interruptions isolées restent possibles.

## Bilan
- cont : 41410 tâches, 5179 livres, z max 7.85
- dec : 2995568 tâches, 5259 livres, z max 13.09
- z29 : 168268 tâches, 5261 livres, z max 9.14
- Candidats (z ≥ 9) : 20.

- z 13.1 corpora\lot2\302.txt 89baae91ad4aad03|letters|rev|dec3|chain|skip|p23-26 décalage 3175
- z 12.0 corpora\lot2\302.txt 89baae91ad4aad03|letters|fwd|dec3|chain|skip|p0-2 décalage 69
- z 11.4 corpora\lot2\302.txt 89baae91ad4aad03|gp|fwd|dec3|chain|skip|p3-7 décalage 4
- z 11.1 corpora\lot2\302.txt 89baae91ad4aad03|gp|fwd|dec3|chain|skip|p0-2 décalage 71
- z 11.1 corpora\lot2\302.txt 89baae91ad4aad03|letters|rev|dec3|chain|skip|p0-2 décalage 4025
- z 10.9 corpora\lot2\302.txt 89baae91ad4aad03|gp|rev|dec3|chain|skip|p3-7 décalage 2759
- z 10.8 corpora\lot2\302.txt 89baae91ad4aad03|letters|fwd|dec3|chain|skip|p23-26 décalage 113
- z 10.7 corpora\lot2\302.txt 89baae91ad4aad03|gp|fwd|dec3|chain|skip|p23-26 décalage 79
- z 10.6 corpora\lot2\302.txt 89baae91ad4aad03|letters|rev|dec3|chain|skip|p3-7 décalage 2752
- z 10.3 corpora\lot2\302.txt 89baae91ad4aad03|gp|rev|dec3|chain|consume|p0-2 décalage 4012
- z 10.1 corpora\lot2\302.txt 89baae91ad4aad03|gp|rev|dec3|chain|skip|p0-2 décalage 3992
- z 10.1 corpora\lot2\302.txt 89baae91ad4aad03|gp|rev|dec3|chain|consume|p23-26 décalage 3119
- z 9.9 corpora\lot2\302.txt 89baae91ad4aad03|letters|rev|dec3|chain|consume|p0-2 décalage 3982
- z 9.6 corpora\lot2\302.txt 89baae91ad4aad03|letters|rev|dec3|chain|consume|p23-26 décalage 3145
- z 9.6 corpora\lot2\302.txt 89baae91ad4aad03|letters|fwd|dec3|chain|skip|p33-39 décalage 0
- z 9.5 corpora\lot2\302.txt 89baae91ad4aad03|letters|fwd|dec3|chain|skip|p3-7 décalage 52
- z 9.2 corpora\lot2\302.txt 89baae91ad4aad03|gp|rev|dec3|chain|skip|p23-26 décalage 3030
- z 9.1 corpora\lot2\76774.txt 77e159769a05b1f7|gp|fwd|z29|-|p40-53 décalage 21622
- z 9.1 corpora\lot2\3608.txt 4f5bb09998188479|gp|rev|dec6|chain|consume|p0-2 décalage 718830
- z 9.1 corpora\lot2\24430.txt af98549a5f04fe23|letters|fwd|dec7|chain|consume|p3-7 décalage 380709

## Vérification des 20 alertes (18/11, 15 h 30) : toutes rejetées
- **17 alertes, livre lot2/302** (« Fibonacci's Numbers - the first 1000 »). Ce n'est pas un texte : une fois les chiffres retirés, il ne reste que « digit(s) » répété. Une clé presque périodique fausse le score : artefact.
- **Freud, lot2/76774, z29 p40-53, z 9.14.** Une vraie clé sur 3 008 runes donne un z d'environ 74 (contrôles). Flux corrigé : IoC 1,07, contre ~1,7 pour un vrai texte. Aucun quart significatif.
- **lot?/24430 dec7 p3-7 et 3608 dec6 p0-2, z 9.1.** Une vraie clé donne un z de 14 à 20 sur une section de cette taille, et chaque moitié serait au rang 1. Ici les moitiés sont aux rangs 192/66 et 59/7. La queue de distribution est régulière : 136 tâches à z ≥ 8, 20 à z ≥ 8,5 et 2 à z ≥ 9, sur 3 millions de tâches. Ce sont des fluctuations attendues.
- Scripts : campaign/verify_cand.py, campaign/verify_dec.py.

**Conclusion : campagne 3 négative.** Clé continue, forme z29 et clé décimée (s = 2..10) : aucune ne chiffre ces pages avec un des 5 260 livres, sous les conventions testées.
