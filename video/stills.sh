#!/bin/bash
# Check frames: ./stills.sh sheet.jpg second second ...   (two at a time)
out=$1; shift; mkdir -p out/s; rm -f out/s/*.jpg; i=0
for t in "$@"; do f=$(python -c "print(round($t*30))"); printf -v n "%03d" $i; i=$((i+1))
  npx remotion still out/bundle Main out/s/$n.jpg --frame=$f --scale=0.4 --log=error & (( i % 3 == 0 )) && wait; done; wait
ffmpeg -v error -y -i out/s/%03d.jpg -vf tile=3x$(( (i+2)/3 )) -frames:v 1 $out
