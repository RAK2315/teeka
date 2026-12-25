#!/bin/bash
# Final loudness: about -15.5 LUFS, peaks under -1.5 dB. ./master.sh in.mp4 out.mp4
I=$(ffmpeg -hide_banner -i "$1" -af ebur128=peak=true -f null - 2>&1 | grep -E "^ +I:" | tail -1 | awk '{print $2}')
G=$(python -c "print(round(-15.5-($I),2))")
ffmpeg -y -v error -i "$1" -c:v copy -af "volume=${G}dB,alimiter=limit=0.79:attack=5:level=0" -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$2"
ffmpeg -hide_banner -i "$2" -af ebur128=peak=true -f null - 2>&1 | grep -E "^ +(I|Peak):|Duration"
