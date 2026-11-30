#!/bin/bash
# File d'attente autonome (27/11/2026) : enchaîne les recherches sans intervention, plusieurs jours.
# Pause : créer le fichier STOP (chaque programme s'arrête proprement, la file aussi).
# Reprise : relancer ce script ; chaque étape reprend là où elle s'était arrêtée (fichiers .npz / .done).
# Journal : campaign/QUEUE.log
cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8
PY=../.venv/Scripts/python.exe
LOG=../campaign/QUEUE.log
say() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> $LOG; }
stop() { [ -f ../STOP ] && { say "PAUSE (fichier STOP)"; exit 0; }; }
running() { powershell -NoProfile -c "@(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? { \$_.CommandLine -match '$1' }).Count" 2>/dev/null | tr -d '\r'; }

say "=== file démarrée"
# 0. attendre la fin du calcul en cours (lancé avant la file), sans le dupliquer
while [ "$(running lot2_mix.py)" != "0" ]; do stop; sleep 300; done
# 1. lot 2 ter : finir / reprendre la série (rien à refaire si déjà fini)
export LOT2_KMAX=1
for job in "R hasard0 12288 7" "L hasard0 12288 7" "L plante1 4096 1" "L lp 16384 1" "R lp 49152 1"; do
  set -- $job; stop
  for t in 1 2 3; do $PY -W ignore lot2_mix.py --full $1 --text $2 --chains $3 --kstride $4 >> ../campaign/queue_lot2.out 2>&1 && break; say "lot2_mix $job : échec $t, nouvel essai"; sleep 60; stop; done
done
say "lot2_mix (bourrage par rune) : fini"
# 2. DJU BEI × livres (Δ 5000..6600) ; on relance tant qu'il reste des livres (arrêts inattendus)
for t in 1 2 3 4 5 6; do
  stop; $PY -W ignore djubei.py --procs 6 >> ../campaign/queue_djubei.out 2>&1
  n=$(wc -l < ../campaign/djubei.done 2>/dev/null || echo 0); say "DJU BEI livres : $n livres faits (essai $t)"
  [ "$n" -ge 77581 ] && break; sleep 60
done
# 3. DJU BEI × suites de nombres et fichiers de Cicada
stop; DJU_TAG=djubei_seq $PY -W ignore djubei.py --keys seq >> ../campaign/queue_djubei.out 2>&1; say "DJU BEI suites : fait"
stop; DJU_TAG=djubei_art $PY -W ignore djubei.py --keys art >> ../campaign/queue_djubei.out 2>&1; say "DJU BEI fichiers Cicada : fait"
stop; LP_TAG=art2 DJU_TAG=djubei_art2 $PY -W ignore djubei.py --keys art >> ../campaign/queue_djubei.out 2>&1; say "DJU BEI archive complète Cicada : fait"
# 4. lot 2 bis : alphabet caché + affine par mot + AU PLUS UN nul par mot (32 % des mots), orthographe runique
export LOT2_NULLS=word LOT2_R=0.324 LOT2_TAG=_mot
for job in "R hasard0 12288 7" "R plante1 4096 1" "R plante2 4096 1" "R lp 24576 1"; do
  set -- $job; stop
  for t in 1 2 3; do $PY -W ignore lot2_mix.py --full $1 --text $2 --chains $3 --kstride $4 >> ../campaign/queue_lot2.out 2>&1 && break; say "lot2 bis $job : échec $t"; sleep 60; stop; done
  say "lot2 bis $job : fait"
done
unset LOT2_NULLS LOT2_R LOT2_TAG
# 5. DJU BEI × livres, plage d'écarts élargie (Δ 3000..9000 : interruptions plus nombreuses, ou ordre de lecture différent)
for t in 1 2 3 4 5 6; do
  stop; DJU_TAG=djubei_large DJU_DLO=3000 DJU_DHI=9000 $PY -W ignore djubei.py --procs 6 >> ../campaign/queue_djubei.out 2>&1
  n=$(wc -l < ../campaign/djubei_large.done 2>/dev/null || echo 0); say "DJU BEI large : $n livres faits (essai $t)"
  [ "$n" -ge 77581 ] && break; sleep 60
done
say "=== FILE TERMINÉE"
