#!/bin/bash
# The edition for Google Play on Android 16: it opens, keeps clear of the phone's bars, turns on its side and back, answers the back key, reads aloud, and never asks for an update.
set -u
mkdir -p shots; bad=0; fail() { echo "PLAY FAIL $1"; bad=1; }; ok() { echo "ok   $1"; }
snap() { adb exec-out screencap -p > "shots/$1.png"; }
adb install play.apk || exit 1
adb shell settings put global hide_error_dialogs 1; adb shell settings put secure immersive_mode_confirmations confirmed; adb logcat -c
adb shell am start -W -n app.narrapaper/.MainActivity; sleep 3; snap p0-welcome
for _ in $(seq 40); do adb logcat -d | grep -q 'NP_READY [1-9]' && adb logcat -d | grep -q 'NP_RECORDINGS [1-9]' && break; sleep 2; done
adb logcat -d | grep -q 'NP_READY [1-9]' && ok "it fetches news" || fail "no news"; sleep 5; snap p1-news
tap() {
  for _ in $(seq 12); do adb shell 'rm -f /sdcard/ui.xml; uiautomator dump /sdcard/ui.xml' > /dev/null 2>&1; adb pull /sdcard/ui.xml shots/ui.xml > /dev/null 2>&1 || { sleep 1; continue; }
    at=$(python3 tools/find-button.py "$1"); if [ -n "$at" ]; then adb shell input tap $at; return 0; fi; sleep 1; done; echo "Could not find: $1"; return 1
}
tap "Not now"; sleep 1; tap "Listen or pause" || tap "Volume*"
for _ in $(seq 10); do sleep 2; adb logcat -d | grep -q 'NP_SPEAKS' && break; done; adb logcat -d | grep -q 'NP_SPEAKS' && ok "it reads aloud" || fail "it is silent"; snap p2-reads
grep -q 'Ads. Will be here' shots/ui.xml && fail "it shows empty places for advertisements" || ok "no empty places for advertisements"
adb shell dumpsys window displays | grep -m2 -E 'cur=|mRotation='
# The page itself must begin under the clock of the phone and end above its lower bar.
python3 - <<'P' && ok "it keeps clear of the bars" || fail "it lies under the bars"
import re, sys, xml.etree.ElementTree as E
b = [list(map(int, re.findall(r'\d+', n.get('bounds')))) for n in E.parse('shots/ui.xml').iter('node') if n.get('class') == 'android.webkit.WebView']
print('     the page:', b[:1]); sys.exit(not b or b[0][1] < 60 or b[0][3] > 2390)
P
adb shell settings put system accelerometer_rotation 0; adb shell settings put system user_rotation 1; sleep 4; snap p3-side; sleep 6; snap p3-side-later; adb logcat -d | grep -q NP_RADIO && ok "it turns on its side" || fail "it does not turn"
adb shell settings put system user_rotation 0; sleep 3; tap "NarraPaper, about the app"; sleep 2; snap p4-about; tap "Privacy and rights"; sleep 1; tap "The full privacy policy*" && sleep 6; snap p5-privacy; adb logcat -d | grep -q 'NP_READER narrapaper' && ok "the privacy policy opens inside the app" || fail "no privacy policy"
adb shell input keyevent BACK; sleep 2; adb logcat -d | grep -q NP_SHUT && ok "the back key closes it" || fail "the back key does nothing"
adb shell input keyevent BACK; sleep 1; adb shell dumpsys activity activities | grep -m1 -E 'topResumedActivity|mResumedActivity' | grep -q 'app.narrapaper/' && ok "and does not leave the app at once" || fail "the back key leaves the app"; snap p6-back
adb logcat -d | grep -q NP_UPDATE && fail "it looks for updates" || ok "it leaves updates to the store"
adb logcat -d | grep -E 'NP_|FATAL' | cut -c1-200 | tail -20; adb logcat -d | grep -A2 'FATAL EXCEPTION' | grep -q 'Process: app\.narrapaper' && fail "it crashed"
rm -f shots/ui.xml; pip install -q pillow; python3 - <<'P'
import base64, glob, io
from PIL import Image
fs = sorted(glob.glob('shots/p*.png')); sheet = Image.new('RGB', (410 * len(fs), 900), 'grey')
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGB'); im.thumbnail((400, 890)); sheet.paste(im, (i * 410, 0))
b = io.BytesIO(); sheet.save(b, 'JPEG', quality=62); print('PLAYSHEET ' + base64.b64encode(b.getvalue()).decode())
P
exit $bad
