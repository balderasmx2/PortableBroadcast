#!/bin/bash
set -eu
cd "$(dirname "$0")"
id=$(./go scan demo "$(bash fixture.sh 29.996633)")
HEADLESS=1 ./launch.sh "$id" > "runs/$id/url" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
sleep 1
echo "$id"
node check_learn.cjs "$(head -1 "runs/$id/url")" "runs/$id/ui"
