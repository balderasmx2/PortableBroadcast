#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p runs
d=$(mktemp -d runs/spot-XXXXXXXX)
ffmpeg -loglevel error -nostdin -f lavfi -i 'testsrc2=s=640x360:r=60000/1001' -f lavfi -i 'aevalsrc=0.29*sin(2*PI*440*t)|0.23*sin(2*PI*625*t):s=44100' -t "${1:-6.006}" -c:v libx264 -preset veryfast -pix_fmt yuv420p -c:a aac -b:a 160k "$d/Spot-V1.mp4"
echo "$d/Spot-V1.mp4"
