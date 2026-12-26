#!/bin/bash
# Builds the replay-only public page into the folder given. The video is not in git: it is copied from data/web.
set -e
cd "$(dirname "$0")"
[ -d "$1/.vercel" ] && cp -r "$1/.vercel" ../data/web/
VITE_HOSTED=1 VITE_API="${TEEKA_SERVER:-https://teeka-calls.onrender.com}" npx vite build --outDir "$1" --emptyOutDir --logLevel warn
cp ../data/web/teeka-demo.mp4 ../data/web/poster.jpg "$1/"
[ -d ../data/web/.vercel ] && cp -r ../data/web/.vercel "$1/"
