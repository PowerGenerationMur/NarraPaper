#!/bin/bash
# The car and the app are one radio. The app is on the phone's screen, cartest.apk plays the car on a second one: both must show the same story at the same second,
# the car's keys must work the app, and the news must go on in the car when the app leaves the screen, and in the app when it comes back.
set -u
mkdir -p shots; bad=0
adb install NarraPaper.apk && adb install cartest.apk || exit 1
adb shell pm grant app.narrapaper android.permission.POST_NOTIFICATIONS; adb shell settings put global overlay_display_devices 720x480/160; sleep 3; adb logcat -c
adb shell am start -W -n app.narrapaper/.MainActivity; for _ in $(seq 40); do adb logcat -d | grep -q NP_READY && adb logcat -d | grep -q 'NP_RECORDINGS [1-9]' && break; sleep 1; done; sleep 5
screen=$(adb shell dumpsys display | grep -o 'mDisplayId=[0-9]*' | cut -d= -f2 | sort -un | tail -1)
adb shell am start -W --display "$screen" -n app.narrapaper.cartest/.Car --es link 1; sleep 3
# The keys and the look at the screen go to the display that was touched last: make that the phone's own.
front() { adb shell am start --display 0 -n app.narrapaper/.MainActivity > /dev/null; sleep 3; }
front
# Waits until the car shows this state.
until_state() { for _ in $(seq 10); do car > /dev/null; [ "$state" = "$1" ] && break; sleep 1; done; car; [ "$state" = "$1" ]; }
key() { adb shell am broadcast -a app.narrapaper.cartest.KEY -p app.narrapaper.cartest --es key "$1" > /dev/null; sleep "$2"; }
# What the car shows now: its state (3 plays, 2 is paused), the second, the length, the headline.
car() { read -r state second length title <<< "$(adb logcat -d -s CarTest | grep -o 'LINK .*' | tail -1 | cut -c6- | tr -d '\r')"; echo "     the car: $state at $second of $length s, $title"; }
fail() { echo "LINK FAIL $1"; bad=1; }
same() {
  car; for _ in $(seq 6); do adb shell 'rm -f /sdcard/ui.xml; uiautomator dump /sdcard/ui.xml' > /dev/null 2>&1; adb pull /sdcard/ui.xml shots/ui.xml > /dev/null 2>&1; car > /dev/null
    title="$title" python3 -c "
import os, sys, html; import xml.etree.ElementTree as E
w = ' '.join(os.environ['title'].split()); t = ' '.join((n.get('text') or '') + ' ' + (n.get('content-desc') or '') for n in E.parse('shots/ui.xml').iter('node'))
sys.exit(not w or w not in ' '.join(t.split()))" 2> /dev/null && { echo "ok   $1"; return; }; sleep 1; done; fail "$1"
}
same "the car shows the app's story"
key play 4; until_state 3 && echo "ok   the car's key starts the app" || fail "the app does not start"
# A story that the announcer has read, so that the car can go on with it.
for _ in 1 2 3; do [ "${length:-0}" -gt 0 ] && break; key next 6; car; done
was=$title; key next 5; until_state 3 && [ "$title" != "$was" ] && echo "ok   the car's key turns to the next story" || fail "the next story does not come"
for _ in 1 2; do [ "${length:-0}" -gt 0 ] && break; key next 7; car; done
same "which the app shows as well"; adb exec-out screencap -p > shots/g-link.png
car; was=$title; from=$second; adb shell input -d 0 keyevent HOME; sleep 6; car
[ "$state" = 3 ] && { [ "$title" != "$was" ] || [ "$second" -gt "$from" ]; } && adb logcat -d | grep -q 'NP_CAR goes on' && echo "ok   the car goes on without the app" || fail "the car does not go on"
adb shell am start -W -n app.narrapaper/.MainActivity > /dev/null; sleep 7; until_state 3 && adb logcat -d | grep -q 'NP_CAR gives .* to the app$' && echo "ok   the app goes on when it is back" || fail "the app does not go on"
same "with the story of the car"
key pause 1; until_state 2 && echo "ok   the car's key stops the app" || fail "the app does not stop"
adb logcat -d | grep -E 'NP_CAR|NP_KEY|NP_SPEAKS|NP_BREAK|FATAL|Uncaught|CarTest: KEY' | cut -c1-200 | tail -40
adb shell settings delete global overlay_display_devices; sleep 1; adb uninstall app.narrapaper; adb uninstall app.narrapaper.cartest; rm -f shots/ui.xml
python3 -c "
import base64, io; from PIL import Image
im = Image.open('shots/g-link.png').convert('RGB'); im.thumbnail((900, 1600)); b = io.BytesIO(); im.save(b, 'JPEG', quality=70); print('LINKSHEET ' + base64.b64encode(b.getvalue()).decode())"
exit $bad
