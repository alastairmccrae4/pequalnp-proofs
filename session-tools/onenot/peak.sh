#!/bin/bash
# usage: peak.sh file.lean log ; runs lean, samples total lean RSS every 2s, prints peak and exit
f=$1; log=$2; cd /home/user/pequalnp-proofs/lean
/root/.elan/bin/lake env lean $f > $log.out 2>&1 &
pid=$!; peak=0; s=$(date +%s)
while kill -0 $pid 2>/dev/null; do m=$(ps aux | grep -v grep | grep "lean .*$(basename $f)" | awk '{s+=$6} END{print int(s/1024)}'); [ "$m" -gt "$peak" ] && peak=$m; echo "$(( $(date +%s)-s ))s ${m}MB" >> $log.mem; sleep 2; done
wait $pid; echo "EXIT $? secs $(( $(date +%s)-s )) peakMB $peak errors $(grep -c ': error' $log.out)" > $log
