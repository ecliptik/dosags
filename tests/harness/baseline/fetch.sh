#!/usr/bin/env bash
# fetch.sh OUTDIR FROMDIR NAME... -- get files off the target (reboots it twice) and copy them to OUTDIR.
set -u
VC=~/git/vcctrl/bin/vcctrl; O=$1 F=$2; shift 2; mkdir -p "$O"; S=$(mktemp); trap 'rm -f "$S"' EXIT
"$VC" get-file "$@" --return --from "$F" > "$S" || { cat "$S"; exit 2; }
ID=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["status"]["id"])' "$S")
while sleep 6; do
  "$VC" file-status 3 --job "$ID" > "$S" 2>/dev/null || true
  r=$(python3 -c 'import json,sys
try: print(json.load(open(sys.argv[1]))["job"]["running"])
except Exception: print("?")' "$S")
  [[ "$r" == False ]] && break
done
python3 - "$S" <<'PY'
import json, sys
j = json.load(open(sys.argv[1]))['job']
print({k: j.get(k) for k in ('ok', 'complete', 'left_in_net', 'remaining', 'reason', 'why')}, '%.0f s' % (j['finished_at'] - j['started_at']))
print('not fetched:', [f['name'] for f in j['files'] if not f.get('ok')])
PY
for n in $(python3 -c 'import json,sys; print(" ".join(f["name"] for f in json.load(open(sys.argv[1]))["job"]["files"] if f.get("ok")))' "$S"); do
  "$VC" pulled save "$n" --out "$O/$n" > /dev/null 2>&1 || echo "save failed: $n"; done
