#!/bin/bash
# Boucle : tant que les collecteurs d'index tournent, hache les nouvelles captures Common Crawl (9 processus).
cd "$(dirname "$0")/../campaign/p56"
while true; do
  cat cc_index.jsonl cc_index_rev.jsonl > cc_all.jsonl
  for k in 0 1 2 3 4 5 6 7 8; do python ../../bench/p56_fetch.py cc cc_all.jsonl 6 $k/9 > /dev/null 2>&1 & done; wait
  echo "$(date +%T) passe finie : $(cat cc_all.jsonl.done* | sort -u | wc -l) traitées / $(wc -l < cc_all.jsonl) captures"
  if [ "$(powershell -NoProfile -c "@(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? CommandLine -match 'p56_cc').Count")" = "0" ]; then
     if [ -f last_pass ]; then break; fi; touch last_pass
  fi
  sleep 60
done
grep -h CORRESP cc_all.jsonl.log* ; echo BOUCLE FINIE
