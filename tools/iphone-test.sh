#!/bin/bash
# Starts the test build on an iPhone simulator, lets iphone-test.js use the app, and takes the screenshots it asks for.
set -eu
app=$1; mkdir -p shots
lim() { perl -e 'alarm shift; exec @ARGV' "$@"; } # lim SECONDS COMMAND: simctl can hang for ever when the machine is short of memory
# The job's machine is small and the simulator fills it; searching its disk for Spotlight is work nobody needs.
[ -z "${CI:-}" ] || sudo mdutil -a -i off > /dev/null 2>&1 || true
id=$(xcrun simctl list devices available -j | python3 -c "
import json,sys
d=[(k,x) for k,v in json.load(sys.stdin)['devices'].items() if 'iOS' in k for x in v if x['name'].startswith('iPhone')]
k,x=max(d,key=lambda y:([int(n) for n in y[0].split('iOS-')[1].split('-')], 'Pro' in y[1]['name']))
print(x['udid']);print(k,x['name'],file=sys.stderr)")
xcrun simctl boot "$id"; xcrun simctl bootstatus "$id" -b > /dev/null
xcrun simctl install "$id" "$app"
xcrun simctl privacy "$id" grant photos-add app.narrapaper
export SIMCTL_CHILD_NP_TEST=$(base64 < tools/iphone-test.js | tr -d '\n')
use() { # use LOG: runs the app until the steps are done
  xcrun simctl launch --console-pty --terminate-running-process "$id" app.narrapaper > "$1" 2>&1 & pid=$!
  seen=0
  for _ in $(seq 360); do
    sleep 1; n=$(grep -c NP_SNAP "$1" || true)
    if [ "$n" -gt "$seen" ]; then seen=$n; sleep 1; lim 30 xcrun simctl io "$id" screenshot "shots/$(grep NP_SNAP "$1" | tail -1 | awk '{print $2}' | tr -d '\r').png" > /dev/null 2>&1 || true; fi
    grep -q 'NP_TEST done' "$1" && break
  done
  sleep 2; lim 60 xcrun simctl terminate "$id" app.narrapaper || pkill -x NarraPaper || true; sleep 1; kill $pid 2> /dev/null || true; wait $pid || true
}
use shots/log.txt; use shots/log2.txt
lim 30 xcrun simctl io "$id" screenshot shots/9-home.png > /dev/null 2>&1 || true
cat shots/log.txt shots/log2.txt | grep -E 'NP_|Uncaught' | cut -c1-300 || true
pip3 install -q --break-system-packages pillow && python3 - <<'P'
import base64, glob, io
from PIL import Image
f = sorted(glob.glob('shots/*.png'))[:14]; sheet = Image.new('RGB', (2170, 1340), 'grey')
for i, x in enumerate(f):
    im = Image.open(x).convert('RGB'); im.thumbnail((300, 665)); sheet.paste(im, (i % 7 * 310, i // 7 * 670))
b = io.BytesIO(); sheet.save(b, 'JPEG', quality=62); print('SHEET ' + base64.b64encode(b.getvalue()).decode())
P
for l in shots/log.txt shots/log2.txt; do grep -q 'NP_TEST done' $l || { echo "The steps did not finish"; tail -40 $l; exit 1; }; done
! grep -hE 'NP_TEST FAIL|Uncaught|NP_CHECK failed' shots/log.txt shots/log2.txt || exit 1
grep -q 'NP_CHECK read' shots/log.txt && grep -q 'NP_ALERTED' shots/log.txt || { echo "The breaking news check did not work"; exit 1; }
