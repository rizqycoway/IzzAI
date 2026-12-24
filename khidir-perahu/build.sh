#!/bin/bash
# bina semula semuanya -> out/khidir-perahu.mp4
set -e; cd "$(dirname "$0")"; mkdir -p out
python3 -W ignore rig.py; python3 data.py >/dev/null; python3 audio.py &
rm -rf frames; node render.mjs frames 0-1501; wait
I=$(ffmpeg -hide_banner -i out/audio.wav -af ebur128 -f null - 2>&1 | grep -oP '^\s+I:\s+\K-[0-9.]+' | tail -1)
G=$(python3 -c "print(-14-($I))"); echo "LUFS $I gain $G"
ffmpeg -v error -y -framerate 30 -i frames/f%04d.jpg -i out/audio.wav -af "volume=${G}dB,alimiter=limit=0.89:level=false,apad" -t 50.07 -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a aac -b:a 192k -ar 44100 -movflags +faststart out/khidir-perahu.mp4
