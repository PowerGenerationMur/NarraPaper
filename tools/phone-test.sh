#!/bin/bash
# Installs the app on an emulator, checks that it fetches news, then taps "Read this to me".
set -eu
mkdir -p shots
adb install NarraPaper.apk
adb logcat -c
# The emulator's own launcher sometimes hangs and covers the app with a dialog.
adb shell settings put global hide_error_dialogs 1
adb shell am start -W -n app.narrapaper/.MainActivity
for _ in $(seq 40); do adb logcat -d > shots/log.txt; grep -q NP_READY shots/log.txt && break; sleep 3; done
sleep 5
adb exec-out screencap -p > shots/1-news.png
grep -E 'NP_READY|NP_FAILED|Uncaught' shots/log.txt || true
grep -qE 'NP_READY [1-9][0-9]+ stories' shots/log.txt || { echo "The app fetched no news"; exit 1; }
! grep -q Uncaught shots/log.txt || { echo "The page has an error"; exit 1; }
adb shell input swipe 900 1100 150 1100 200; sleep 2
adb exec-out screencap -p > shots/2-swiped.png
# The page describes itself to Android only after the first request, so ask until it does.
for _ in 1 2 3 4 5; do adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml shots/ui.xml; grep -q 'Read this to me' shots/ui.xml && break; sleep 2; done
python3 - <<'P' > shots/tap || true
import re
s = open('shots/ui.xml', encoding='utf8').read()
for m in re.finditer(r'text="Read this to me"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', s):
    a, b, c, d = map(int, m.groups())
    if a >= 0 and c <= 1080 and c > a: print((a + c) // 2, (b + d) // 2); break
P
if [ -s shots/tap ]; then
  adb shell input tap $(cat shots/tap); sleep 4; adb exec-out screencap -p > shots/3-reading.png; sleep 4; adb exec-out screencap -p > shots/4-reading.png
else echo "::warning::Could not find the read button to tap"; fi
# A small contact sheet in the log, so the result can be seen without downloading anything.
pip install -q pillow && python3 - <<'P'
import base64, glob, io
from PIL import Image
sheet = Image.new('RGB', (1240, 690), 'grey')
for i, f in enumerate(sorted(glob.glob('shots/*.png'))[:4]):
    im = Image.open(f).convert('RGB'); im.thumbnail((300, 690)); sheet.paste(im, (i * 310, 0))
b = io.BytesIO(); sheet.save(b, 'JPEG', quality=60)
print('SHEET ' + base64.b64encode(b.getvalue()).decode())
P
adb logcat -d > shots/log.txt
adb shell pidof app.narrapaper || {
  echo "The app is not running any more. What Android said about it:"
  grep -E "app\.narrapaper|lowmemorykiller|lmkd|FATAL|AndroidRuntime|Renderer|am_kill|ANR in" shots/log.txt | tail -40
  adb shell dumpsys activity exit-info app.narrapaper | head -30
  exit 1
}
! grep -q 'FATAL EXCEPTION' shots/log.txt || { echo "The app crashed"; exit 1; }
grep -E 'NP_WORD' shots/log.txt || echo '::warning::The voice did not report its words'
