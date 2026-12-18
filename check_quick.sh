#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p runs
d=$(mktemp -d runs/quick-XXXXXXXX)
echo "$d"
/usr/bin/python3 -B -c 'from demo_spec import demo_bytes;import sys;open(sys.argv[1],"wb").write(demo_bytes(["MOV or MXF","Audio PCM stereo 24 bits 48 kHz"]))' "$d/multiple.pdf"
HEADLESS=1 ./launch.sh > "$d/url" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
sleep 1
node check_quick.cjs "$(head -1 "$d/url")" "$d/ui" "$d/multiple.pdf"
