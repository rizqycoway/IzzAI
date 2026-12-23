#!/bin/bash
# fill.sh OUTDIR : re-render only the key frames farm.sh did not finish
O=$1; cd "$(dirname "$0")"
python3 - "$O" <<'P' | xargs -r -P3 -L1 bash -c 'python render.py $0 '"$O"' $1 --scale .7 --spp 8 --threads 1 2>&1 | grep -E "FRAME|Error|Killed"'
import os,sys
for s,r in (('s1',range(0,252,3)),('s2',range(230,492,2)),('s3',range(470,732,2)),('s4',range(711,1203,3))):
    m=[f for f in r if not os.path.exists(f'{sys.argv[1]}/{s}_{f:05d}.exr')]
    for i in range(0,len(m),20): print(s,','.join(map(str,m[i:i+20])))
P
