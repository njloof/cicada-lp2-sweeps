#!/bin/bash
# Lot 2 ter : enchaîne les recherches ; pause = fichier STOP ; reprise = relancer ce script.
cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8 LOT2_KMAX=1
PY=../.venv/Scripts/python.exe
rm -f ../STOP
for job in "R hasard0 12288 7" "L hasard0 12288 7" "L plante1 4096 1" "L lp 16384 1" "R lp 49152 1"; do
  set -- $job
  [ -f ../STOP ] && { echo "PAUSE"; exit 0; }
  $PY -W ignore lot2_mix.py --full $1 --text $2 --chains $3 --kstride $4 2>&1 | grep -v -i warn
done
[ -f ../STOP ] && echo "PAUSE" || echo "LOT2MIX FINI"
