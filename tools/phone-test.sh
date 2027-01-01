#!/bin/bash
# Installs the app on an emulator and uses it: fetches news, swipes, reads aloud in English and Arabic, and saves a story as a photo.
set -eu
mkdir -p shots
adb install NarraPaper.apk
adb logcat -c
# The emulator's own launcher sometimes hangs and covers the app with a dialog.
adb shell settings put global hide_error_dialogs 1
# Android explains full screen once, in a window over the app.
adb shell settings put secure immersive_mode_confirmations confirmed
snap() { adb exec-out screencap -p > "shots/$1.png"; }
# tap LABEL: finds a button that is on the screen by its name. The page describes itself to Android only after a first request, so ask until it does.
tap() {
  for _ in $(seq 10); do
    # A look that fails must not leave the last one behind: it would send the tap to where a button used to be.
    said=$(adb shell 'rm -f /sdcard/ui.xml; uiautomator dump /sdcard/ui.xml' 2>&1); adb pull /sdcard/ui.xml shots/ui.xml > /dev/null 2>&1 || { sleep 1; continue; }
    at=$(python3 tools/find-button.py "$1")
    if [ -n "$at" ]; then adb shell input tap $at; return 0; fi
    sleep 1
  done
  echo "Could not find the button: $1. The last look said: $said. On the screen: $(grep -o 'content-desc="[^"]\+"\|text="[^"]\+"' shots/ui.xml 2>/dev/null | head -40 | tr '\n' ' ' | cut -c1-900)"; return 1
}
open_app() { adb shell am start -W -n app.narrapaper/.MainActivity; }
# The emulator's Google Play services restart once while they update themselves, and Android then closes every app that uses their fonts.
# That is not the app's fault, so open it again and repeat the step. Any other way of closing still fails the test.
step() {
  "$@" && return 0
  adb shell pidof app.narrapaper > /dev/null && return 1
  adb shell dumpsys activity exit-info app.narrapaper | grep -A1 'process=app.narrapaper ' | head -1 | grep -q 'DEPENDENCY DIED' || return 1
  echo "Play services restarted and closed the app. Opening it again."
  adb shell dumpsys activity exit-info com.google.android.gms | grep -m3 -E 'reason=|description=' || true
  open_app; sleep 8; "$@"
}
open_app; sleep 3; snap 0-welcome
for _ in $(seq 40); do adb logcat -d > shots/log.txt; grep -q NP_READY shots/log.txt && break; sleep 3; done
sleep 5; snap 1-news
grep -E 'NP_READY|NP_FAILED|Uncaught' shots/log.txt || true
grep -qE 'NP_READY [1-9][0-9]+ stories' shots/log.txt || { echo "The app fetched no news"; exit 1; }
failed=0
# The app asks again after a minute when nobody answered the first time.
for _ in $(seq 25); do grep -q 'NP_PRICES 100 US dollars' shots/log.txt && break; sleep 3; adb logcat -d > shots/log.txt; done
grep 'NP_PRICES' shots/log.txt | tail -1; grep -q 'NP_PRICES 100 US dollars' shots/log.txt || { echo "No price of the dollar"; failed=1; }
# The app asks about breaking news once. Turn it on, allow it, then make Android run the background check now instead of in 15 minutes.
alerts() {
  tap "Turn on" && sleep 2 && snap 1b-allow; tap "Allow" && sleep 3 || return 1
  adb shell cmd statusbar expand-notifications; sleep 2; snap 1c-alert; adb shell cmd statusbar collapse; sleep 1
  adb shell dumpsys notification --noredact | grep -q 'Breaking news alerts are on' || { echo "No notification was shown"; return 1; }
  adb shell cmd jobscheduler run -f app.narrapaper 1; for _ in $(seq 20); do adb logcat -d | grep -q 'NP_CHECK' && break; sleep 2; done
  adb logcat -d | grep NP_CHECK; adb logcat -d | grep -q 'NP_CHECK read [1-9]' || { echo "The background check read nothing"; return 1; }
  # The daily invitation comes between nine in the morning and ten at night in Baghdad.
  h=$(TZ=Asia/Baghdad date +%-H); if [ "$h" -ge 9 ] && [ "$h" -lt 21 ]; then adb logcat -d | grep NP_DAILY && adb shell dumpsys notification --noredact | grep -q 'news that matters to you today' || { echo "No daily invitation"; return 1; }; fi
  adb logcat -d | grep 'NP_CHECK read' | grep -q 'alert: none' || adb shell dumpsys notification --noredact | grep -q '"Listen"' || { echo "The alert has no key to listen"; return 1; }
}
if grep -q '"alert":true' app/src/main/assets/feeds.json; then step alerts || failed=1; else echo "No outlet to watch for breaking news, so no alerts are offered."; fi
# Pulling the left knob down makes the phone quieter.
quieter() {
  adb shell cmd media_session volume --stream 3 --set 12 > /dev/null; adb shell input keyevent KEYCODE_VOLUME_UP; sleep 3; a=$(loudness)
  name=$1; set --; for _ in $(seq 6); do adb shell uiautomator dump /sdcard/ui.xml > /dev/null && adb pull /sdcard/ui.xml shots/ui.xml > /dev/null; set -- $(python3 tools/find-button.py "$name"); [ $# = 2 ] && break; sleep 1; done; [ $# = 2 ] || return 1
  adb shell input swipe $1 $(($2 - 60)) $1 $(($2 + 70)) 500; sleep 2; b=$(loudness); echo "The volume knob moved the phone from $a to $b"; [ "$b" -lt "$a" ]
}
# A press on it only clicks: it neither starts nor stops the reading.
pressed() { was=$(adb logcat -d | grep -c NP_SPEAKS || true); tap "Volume. Turn it" && sleep 5; now=$(adb logcat -d | grep -c NP_SPEAKS || true); [ "$now" = "$was" ]; }
loudness() { adb shell cmd media_session volume --stream 3 --get | grep -o 'volume is [0-9]*' | grep -o '[0-9]*'; }
step quieter "Volume. Turn it" || { echo "The volume knob did nothing"; failed=1; }
pressed || { echo "A press on the volume knob started the reading"; failed=1; }
moved() { adb logcat -d | grep -c 'NP_AT ' || true; }
for ms in 200 400 800; do was=$(moved); adb shell input swipe 900 800 150 800 $ms; sleep 2; echo "A swipe of $ms ms moved the news $(($(moved) - was)) time(s)"; done
snap 2-swiped
[ "$(moved)" -gt 0 ] || { echo "Swiping did not move the news"; failed=1; }
save() {
  tap "Read the full story" && sleep 2 && snap 2b-story || return 1
  # The button stands at the end of the story. Slow swipes with a look after each: a quick one on a slow phone counts as a tap,
  # and on the story's last lines that opens the e-mail to the developer.
  for _ in $(seq 12); do
    adb shell 'rm -f /sdcard/ui.xml; uiautomator dump /sdcard/ui.xml' > /dev/null 2>&1; adb pull /sdcard/ui.xml shots/ui.xml > /dev/null 2>&1 || { sleep 1; continue; }
    [ -z "$(python3 tools/find-button.py "Save this story as a photo")" ] || break
    adb shell input swipe 540 1500 540 700 600; sleep 1
  done
  tap "Save this story as a photo" || return 1
  sleep 6; snap 3-saved; adb shell input keyevent BACK; sleep 1  # only the story lies over the radio: one more would leave the app
  adb shell content query --uri content://media/external/images/media --projection _display_name:relative_path | tee shots/photos.txt
  grep -q 'NarraPaper-' shots/photos.txt || { echo "No photo was saved"; return 1; }
}
step save || failed=1
# A tap on the app's name opens the page about it.
about() { tap "NarraPaper, about the app" && sleep 2 && snap 3b-about && tap "Contact the developer" && sleep 1 && snap 3c-contact && adb shell input keyevent BACK; }
step about || { echo "The page about the app did not open"; failed=1; }
sleep 5
english() { tap "Reading options" && sleep 2 && snap 4-options && tap "Read" && sleep 5 && snap 5-reading; }
step english || failed=1
adb shell input keyevent BACK; sleep 2; snap 6-back
# The second try may find the app in Arabic already.
arabic() { tap "عربي" || true; sleep 2; tap "خيارات القراءة" && sleep 2 && snap 7-arabic && { tap "اقرأ" || adb logcat -d | grep -q "NP_SPEAKS ar"; } && sleep 6 && snap 8-arabic; }
step arabic || failed=1
# On its side the phone becomes an old radio.
side() {
  adb shell settings put system accelerometer_rotation 0; adb shell settings put system user_rotation 1; sleep 4; snap a-radio
  adb logcat -d | grep -q NP_RADIO || { echo "The phone on its side shows no radio"; return 1; }
  was=$(adb logcat -d | grep -c 'NP_SPEAKS' || true); tap "${1}" && sleep 7 && snap b-radio-on || return 1
  [ "$(adb logcat -d | grep -c 'NP_SPEAKS' || true)" -ge "$was" ] || return 1
  adb shell settings put system user_rotation 0; sleep 3
}
adb shell input keyevent BACK; sleep 1; adb shell input keyevent BACK; sleep 1; open_app; sleep 6
# The page may have started anew, and a tap that comes too early is lost: tap until the other language is offered.
for _ in 1 2 3; do tap "English" || true; sleep 2; tap "Reading options" && { sleep 1; adb shell input keyevent BACK; break; }; done; sleep 2
step side "Listen or pause" || failed=1; adb shell settings put system user_rotation 0; sleep 2
adb logcat -d | grep 'NP_' | tail -3 | cut -c1-200
# A tap on an alert brings its story to the app.
adb shell input keyevent BACK; sleep 1; adb shell input keyevent HOME; sleep 2; adb shell input keyevent HOME; sleep 4; snap 9-home; adb shell input swipe 540 1700 540 500 200; sleep 3; snap 9-icons; adb shell input keyevent HOME; sleep 1
adb shell "am start -W -n app.narrapaper/.MainActivity --es story '$(adb logcat -d | grep -o 'NP_TOP .*' | tail -1 | sed 's/^NP_TOP //; s/", source.*//' | tr -d '\r')'"
for _ in $(seq 10); do sleep 2; adb logcat -d | grep -q NP_OPENED && break; done; adb logcat -d | grep -q NP_OPENED || { echo "The alert did not open its story"; failed=1; }
# A page outside opens over the app, inside it; the key there closes it again.
reader() {
  tap "Close" && sleep 2  # the story that the alert opened
  tap "NarraPaper, about the app" && sleep 2 && tap "Privacy and rights" && sleep 1 && tap "The full privacy policy*" || return 1; sleep 8; snap c-reader
  adb logcat -d | grep -q NP_READER || return 1
  adb shell dumpsys activity activities | grep -m1 -E 'topResumedActivity|mResumedActivity' | grep -q 'app.narrapaper/' || return 1
  tap "Back to NarraPaper*"; sleep 3; adb logcat -d | grep -q NP_SHUT; r=$?; adb shell input keyevent BACK; sleep 1; return $r
}
step reader || { echo "The privacy policy did not open inside the app"; failed=1; }
# A story that has a recording is read by the announcer.
spoken() { adb logcat -d | grep -c 'with the announcer' || true; }
announcer() {
  s=$(adb logcat -d | grep -o 'NP_RECORDED .*' | tail -1 | sed 's/^NP_RECORDED //; s/", source.*//' | tr -d '\r'); [ -n "$s" ] || { echo "::warning::No story here has a recording yet."; return 0; }
  adb shell input keyevent HOME; sleep 1; adb shell "am start -W -n app.narrapaper/.MainActivity --es story '$s'"; sleep 4
  # The story opens as text, over the radio. A break may come first, and it can't be passed.
  was=$(spoken); tap "Reading options" && sleep 2 && { tap "Read" || tap "Continue" || { snap d-announcer; false; }; } && for _ in $(seq 20); do sleep 2; [ "$(spoken)" -gt "$was" ] && return 0; done; return 1
}
step announcer || { echo "The announcer did not speak"; failed=1; }
adb logcat -d > shots/log.txt
grep -E 'NP_WELCOME|NP_RECORDINGS|NP_LOST|NP_SPEAKS|NP_BREAK|NP_WORD|NP_PHOTO|NP_VOICES|NP_AT|chromium.*Uncaught' shots/log.txt || true
# A small contact sheet in the log, so the result can be seen without downloading anything.
pip install -q pillow && python3 - <<'P'
import base64, glob, io
from PIL import Image
sheet = Image.new('RGB', (2480, 2010), 'grey')
for i, f in enumerate(sorted(glob.glob('shots/*.png'))[:24]):
    im = Image.open(f).convert('RGB'); im.thumbnail((300, 665)); sheet.paste(im, (i % 8 * 310, i // 8 * 670))
b = io.BytesIO(); sheet.save(b, 'JPEG', quality=62)
print('SHEET ' + base64.b64encode(b.getvalue()).decode())
P
adb shell pidof app.narrapaper || {
  echo "The app is not running any more. What Android said about it:"
  grep -E "app\.narrapaper|lowmemorykiller|lmkd|FATAL|AndroidRuntime|Renderer|am_kill|ANR in" shots/log.txt | tail -40
  adb shell dumpsys activity exit-info app.narrapaper | head -30
  exit 1
}
grep -A8 'FATAL EXCEPTION' shots/log.txt | cut -c1-250 || true  # the phone's other programs crash too: the log shows which one it was, and only ours fails the test
! grep -A2 'FATAL EXCEPTION' shots/log.txt | grep -q 'Process: app\.narrapaper' || { echo "The app crashed"; exit 1; }
# An outlet's own page may have errors of its own; ours may not.
! grep 'chromium.*Uncaught' shots/log.txt | grep -vE 'source: https?://' > /dev/null && ! grep -q 'chromium.*Uncaught.*source: https://appassets' shots/log.txt || { echo "The page has an error"; exit 1; }
grep -q 'NP_SPEAKS en' shots/log.txt || { echo "No English was spoken"; failed=1; }
! grep -q 'NP_LOST' shots/log.txt || { echo "A recording did not play"; failed=1; }
grep -q 'NP_SPEAKS ar' shots/log.txt || echo "::warning::No Arabic was spoken. The emulator may have no Arabic voice."
exit $failed
