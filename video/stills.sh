#!/bin/bash
# Check frames: ./stills.sh NAME second second ...   writes out/NAME.jpg, three frames a row
name=$1; shift; dir=out/stills-$name; mkdir -p "$dir"; i=0; in=()
for t in "$@"; do f=$(python -c "print(round($t*30))"); in+=(-i "$dir/$t.jpg"); i=$((i+1))
  npx remotion still out/bundle Main "$dir/$t.jpg" --frame=$f --scale=0.4 --log=error & (( i % 3 == 0 )) && wait; done; wait
ffmpeg -v error -y "${in[@]}" -filter_complex "$(python -c "
n=$#; rows=n//3
print(''.join(f'[{3*r}][{3*r+1}][{3*r+2}]hstack=3[r{r}];' for r in range(rows))+(''.join(f'[r{r}]' for r in range(rows))+f'vstack={rows}' if rows>1 else '[r0]null'))")" out/$name.jpg
