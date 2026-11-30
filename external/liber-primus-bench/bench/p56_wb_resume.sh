#!/bin/bash
# Wayback 2013-2014 à cadence douce (1 processus, 2 fils) ; attend que Wayback accepte de nouveau les connexions ; repasse sur les erreurs.
cd "$(dirname "$0")/../campaign/p56"
for pass in 1 2 3; do
  until [ "$(curl -s -o /dev/null -m 60 -A research-bench/1.0 -w '%{http_code}' https://web.archive.org/web/20150601000000id_/http://onion.to/)" != "000" ]; do sleep 600; done
  python ../../bench/p56_fetch.py wb wb_1314.jsonl 2 > /dev/null 2>&1
  echo "$(date +%T) passe Wayback $pass : $(cat wb_1314.jsonl.done* | sort -u | wc -l) traitées"
done
grep -h CORRESP wb_1314.jsonl.log* wb_prio.jsonl.log*; echo "WB FINI"
