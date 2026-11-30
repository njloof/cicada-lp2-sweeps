#!/bin/bash
# Attend la levée du blocage Common Crawl (1 essai / 15 min), puis : index (2 sens) + hachage doux (2 processus x 3 fils).
cd "$(dirname "$0")/../campaign/p56"
until [ "$(curl -s -m 60 -o /dev/null -w '%{http_code}' -A research-bench/1.0 https://index.commoncrawl.org/collinfo.json)" = "200" ]; do sleep 900; done
echo "$(date +%T) Common Crawl de nouveau accessible"
( cd ../../bench; until python p56_cc.py >> ../campaign/p56/cc_index.log 2>&1; do sleep 300; done ) & C1=$!
( cd ../../bench; until python p56_cc.py rev >> ../campaign/p56/cc_index_rev.log 2>&1; do sleep 300; done ) & C2=$!
last=0
while true; do
  kill -0 $C1 2>/dev/null || kill -0 $C2 2>/dev/null; running=$?
  cat cc_index.jsonl cc_index_rev.jsonl > cc_all.jsonl
  python ../../bench/p56_fetch.py cc cc_all.jsonl 3 0/2 > /dev/null 2>&1 & F1=$!
  python ../../bench/p56_fetch.py cc cc_all.jsonl 3 1/2 > /dev/null 2>&1 & F2=$!
  wait $F1 $F2
  echo "$(date +%T) passe : $(cat cc_all.jsonl.done* | sort -u | wc -l) traitées / $(wc -l < cc_all.jsonl) captures"
  if [ $running -ne 0 ]; then last=$((last+1)); [ $last -ge 2 ] && break; fi
  sleep 300
done
grep -h CORRESP cc_all.jsonl.log* ; echo "CC FINI"
