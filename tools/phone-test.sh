#!/bin/bash
# Installs the app on an emulator, checks that it fetches news, then taps "Read this to me".
set -eu
mkdir -p shots
adb install NarraPaper.apk
adb logcat -c
adb shell am start -W -n app.narrapaper/.MainActivity
for _ in $(seq 40); do adb logcat -d > shots/log.txt; grep -q NP_READY shots/log.txt && break; sleep 3; done
sleep 5
adb exec-out screencap -p > shots/1-news.png
grep -E 'NP_READY|NP_FAILED|Uncaught' shots/log.txt || true
grep -qE 'NP_READY [1-9][0-9]+ stories' shots/log.txt || { echo "The app fetched no news"; exit 1; }
! grep -q Uncaught shots/log.txt || { echo "The page has an error"; exit 1; }
adb shell input swipe 900 1100 150 1100 200; sleep 2
adb exec-out screencap -p > shots/2-swiped.png
adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml shots/ui.xml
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
adb shell pidof app.narrapaper
adb logcat -d > shots/log.txt
! grep -q 'FATAL EXCEPTION' shots/log.txt || { echo "The app crashed"; exit 1; }
