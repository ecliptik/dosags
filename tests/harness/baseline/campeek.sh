#!/usr/bin/env bash
# campeek.sh LOG OUTDIR EVERY COUNT -- a room camera photo every EVERY s until LOG shows the cell's end. Sends no input.
set -u
mkdir -p "$2"
for i in $(seq 1 "$4"); do
  grep -q "^end " "$1" && break
  ~/git/vcctrl/bin/vcctrl camera shot --out "$2/$(date +%H%M%S).jpg" > /dev/null 2>&1
  sleep "$3"
done
tail -3 "$1"; ls "$2" | tail -3
