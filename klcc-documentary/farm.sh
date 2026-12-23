#!/bin/bash
# farm.sh OUTDIR : renders every key frame, 4 single-thread workers, resumable
O=$1; cd "$(dirname "$0")"
{ for a in $(seq 0 45 225); do echo s1 $a:$((a+45<252?a+45:252)):3; done
  for a in $(seq 230 30 470); do echo s2 $a:$((a+30<492?a+30:492)):2; done
  for a in $(seq 470 30 710); do echo s3 $a:$((a+30<732?a+30:732)):2; done
  for a in $(seq 711 45 1161); do echo s4 $a:$((a+45<1203?a+45:1203)):3; done; } | xargs -P4 -L1 bash -c 'python render.py $0 '"$O"' $1 --scale .7 --spp 8 --threads 1 2>&1 | grep -E "FRAME|Error|Killed"'
echo FARM DONE
