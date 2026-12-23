#!/usr/bin/env bash
# xmove.sh -- move the sink-input of OUR dosbox-x (stage under gusbisect/xtmp) to the gusbisect null sink.
for _ in $(seq 1 3600); do
  for pid in $(pgrep -x dosbox-x); do
    tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null | grep -q 'gusbisect/xtmp' || continue
    si=$(pactl list sink-inputs | awk -v p="\"$pid\"" '/^Sink Input #/{id=substr($3,2)} /application.process.id = /{if ($3==p) print id}' | head -1)
    if [[ -n "$si" ]]; then pactl move-sink-input "$si" gusbisect && echo "$(date +%T) moved $si (pid $pid)"; exit 0; fi
  done
  sleep 0.5
done
