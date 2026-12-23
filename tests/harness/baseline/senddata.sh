#!/usr/bin/env bash
# senddata.sh DESTDIR FILE... -- one verified vcctrl transfer to the target (two reboots, back to the menu default).
# Hold rig.gateway2000 first. Exit 0 only if every file verified byte for byte and the machine is not left in NET.
set -u
VC=~/git/vcctrl/bin/vcctrl; D=$1; shift
S=$(mktemp)
trap 'rm -f "$S"' EXIT
n=$("$VC" file-queue list | python3 -c 'import json,sys; print(json.load(sys.stdin)["count"])')
[[ "$n" == 0 ]] || { echo "refused: $n files are already staged, not by this script"; exit 2; }
for f in "$@"; do "$VC" stage-file "$f" "$(basename "$f")" > "$S" || { cat "$S"; exit 2; }; done
"$VC" send-file --return --dest "$D" > "$S" || { cat "$S"; exit 2; }
ID=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["status"]["id"])' "$S")
echo "job $ID started $(date +%T)"
while sleep 10; do
  "$VC" file-status 3 --job "$ID" > "$S" 2>/dev/null || true
  r=$(python3 -c 'import json,sys
try: print(json.load(open(sys.argv[1]))["job"]["running"])
except Exception: print("?")' "$S")
  [[ "$r" == False ]] && break
done
python3 - "$S" <<'PY'
import json, sys
j = json.load(open(sys.argv[1]))['job']
for f in j['files']: print('%-13s %s %s' % (f['name'], 'ok' if f['ok'] else 'FAILED', f.get('why') or ''))
print({k: j.get(k) for k in ('ok', 'complete', 'left_in_net', 'remaining', 'why')}, '%.0f s' % (j['finished_at'] - j['started_at']))
sys.exit(0 if j['ok'] and j['complete'] and not j['left_in_net'] else 1)
PY
