#!/bin/bash
# The radio on a car's screen (Car.java). cartest.apk plays the car: it asks for the sections and the stories, plays, turns on five times, meets the break, tries to pass it, and holds.
# old.apk is this version too, but asks this computer instead of the site, where a few made-up stories wait for it.
set -u
rm -rf web-car; mkdir -p web-car/car web-car/voice web-car/pics shots; cp -r web/breaks web-car/breaks; python3 -c "from PIL import Image; Image.open('app/src/main/assets/guide-en.webp').convert('RGB').crop((42, 150, 398, 292)).resize((890, 355)).save('web-car/pics/ltest1.webp')"
node -e '
const fs = require("fs"), b = JSON.parse(fs.readFileSync("web/breaks/breaks.json")), stories = lang => [...Array(9)].map((_, i) => ({ id: "s" + i, key: lang + "test" + i, h: lang === "ar" && !i ? "مثال: افتتاح جسر جديد على نهر دجلة في بغداد بعد عامين من العمل" : (lang === "ar" ? "خبر تجريبي رقم " : "Test story number ") + (i + 1), region: i < 8 ? "iraq" : "world", time: Date.now() - (i * 50 + 3) * 6e4, pic: "pics/ltest1.webp", sec: 8.2 }));
for (const l of ["ar", "en"]) { fs.writeFileSync(`web-car/car/${l}.json`, JSON.stringify({ stories: stories(l), breaks: { music: b.music, parts: b[l] } })); for (const s of stories(l)) fs.copyFileSync("web/breaks/" + b.music.src, `web-car/voice/${s.key}.mp3`) }'
(cd web-car && exec python3 -m http.server 8000 > ../shots/car-server.txt 2>&1) & server=$!
trap 'kill $server' EXIT
adb uninstall app.narrapaper > /dev/null 2>&1; adb install old.apk && adb install cartest.apk || exit 1
adb shell pm grant app.narrapaper android.permission.POST_NOTIFICATIONS; adb logcat -c; adb shell am start -W -n app.narrapaper.cartest/.Car
for i in $(seq 45); do sleep 1; adb logcat -d -s CarTest > shots/car.txt; [ $i = 9 ] && adb exec-out screencap -p > shots/e-car.png; grep -q DONE shots/car.txt && break; done
adb logcat -d | grep -E 'CarTest|NP_CAR|FATAL|AndroidRuntime' | cut -c1-230; bad=0
want() { grep -qE "$2" shots/car.txt && echo "ok   $1" || { echo "CAR FAIL $1"; bad=1; }; }
want "the car sees four sections" 'SECTIONS 4 '
want "and the stories" 'STORIES en-iraq 8'
want "with their pictures" 'PICTURE [0-9]+x'
want "it shows the radio with the story" 'SHOWS Test story number 1 .*cover 640'
want "speed and section have keys" 'STATE 3 next true extra 2'
want "the next story follows" 'SHOWS Test story number 5'
want "the break comes after five stories" 'BREAK'
[ "$(grep -c 'NEXT ' shots/car.txt)" = 5 ] && echo "ok   and not before" || { echo "CAR FAIL the break came after $(grep -c 'NEXT ' shots/car.txt)"; bad=1; }
grep -q 'SHOWS Test story number 6' shots/car.txt && { echo "CAR FAIL the break was passed"; bad=1; } || echo "ok   nobody passes it"
want "it holds" 'DONE 2'
# "Listen" on a notification: that story is read without the app, and then the radio goes away. One that the announcer has not read yet is waited for, until the listener stops it.
adb shell am force-stop app.narrapaper.cartest; adb shell am force-stop app.narrapaper; sleep 1; adb logcat -c
hear() { adb shell "am start-foreground-service -n app.narrapaper/.Car -a $1 --es story '{\"id\":\"$2\",\"lang\":\"en\",\"iraq\":true,\"h\":\"Test story number 4\"}' --ei note 5" > /dev/null; }
sees() { for _ in $(seq "$2"); do adb logcat -d | grep -q "$1" && return 0; sleep 1; done; return 1; }
gone() { for _ in $(seq "$1"); do adb shell dumpsys activity services app.narrapaper | grep -q 'ServiceRecord.*/.Car' || return 0; sleep 1; done; return 1; }
hear app.narrapaper.HEAR s3; sees 'NP_CAR plays voice/entest3.mp3' 12 && echo "ok   a story is heard from its notification" || { echo "CAR FAIL the notification's key is silent"; bad=1; }
adb shell cmd statusbar expand-notifications; sleep 2; adb exec-out screencap -p > shots/h-hear.png; adb shell cmd statusbar collapse
gone 20 && ! adb logcat -d | grep -q 'NP_CAR plays voice/entest4' && echo "ok   only that one, and the radio goes away" || { echo "CAR FAIL the radio stays after the story"; bad=1; }
hear app.narrapaper.HEAR none; sees 'NP_HEAR waits' 12 && hear app.narrapaper.KEY none && gone 8 && echo "ok   it waits for the announcer, and stops when asked" || { echo "CAR FAIL waiting for the announcer"; bad=1; }
adb logcat -d | grep -E 'NP_HEAR|NP_CAR|FATAL|AndroidRuntime|ForegroundService' | cut -c1-220 | tail -30
# The radio on the home screen (Widget.java). cartest.apk plays the home screen too, with the widget in the usual size and in the smallest. Before the app was opened it speaks Arabic, so this shows that side.
adb shell am force-stop app.narrapaper.cartest; adb shell appwidget grantbind --package app.narrapaper.cartest --user 0; adb logcat -c
adb shell am start -W -n app.narrapaper.cartest/.Home > /dev/null
press() { for _ in $(seq 6); do adb shell uiautomator dump /sdcard/ui.xml > /dev/null 2>&1; adb pull /sdcard/ui.xml shots/ui.xml > /dev/null 2>&1; at=$(python3 tools/find-button.py "$1"); [ -n "$at" ] && { adb shell input tap $at; return 0; }; sleep 1; done; echo "no key: $1"; return 1; }
sees 'NP_WIDGET s0 1/8 does 0 with its picture' 25 && echo "ok   the widget shows the newest story with its picture" || { echo "CAR FAIL the widget is empty"; bad=1; }
sees 'NP_WIDGET .*dollar [0-9]' 10 && echo "ok   and the dollar" || echo "::warning::The widget has no dollar. Its source may not have answered."
sleep 1; adb exec-out screencap -p > shots/i-widget.png
press "الخبر التالي" && sees 'NP_WIDGET s1 2/8' 8 && echo "ok   its knob turns the news" || { echo "CAR FAIL the widget's knob"; bad=1; }
press "استمع إلى الخبر" && sees 'NP_CAR plays voice/artest1.mp3' 12 && sees 'NP_WIDGET s1 2/8 does 1' 4 && echo "ok   its key reads the story" || { echo "CAR FAIL the widget's key is silent"; bad=1; }
adb exec-out screencap -p > shots/j-widget-on.png
sees 'NP_WIDGET s2 3/8 does 1' 15 && echo "ok   the news goes on, and the widget with it" || { echo "CAR FAIL the widget did not follow"; bad=1; }
press "الخبر التالي" && sees 'NP_WIDGET s3 4/8 does 1' 10 && echo "ok   the knob turns the radio while it reads" || { echo "CAR FAIL the knob while it reads"; bad=1; }
press "أوقف القراءة" && sees 'NP_WIDGET s[34] ./8 does 0' 6 && echo "ok   the key stops it" || { echo "CAR FAIL the widget's key did not stop the reading"; bad=1; }
adb logcat -d | grep -E 'NP_WIDGET|NP_CAR|FATAL|AndroidRuntime|ForegroundService|AppWidget' | cut -c1-200 | tail -40
# The app speaks the phone's English, and the widget learns it.
adb logcat -c; adb shell am start -W -n app.narrapaper/.MainActivity > /dev/null; for _ in $(seq 40); do adb logcat -d | grep -q NP_READY && break; sleep 1; done; adb shell am start -W -n app.narrapaper.cartest/.Home > /dev/null
sees 'NP_WIDGET s[0-9]' 15; sleep 6; adb exec-out screencap -p > shots/k-widget-en.png
press "Next story" && echo "ok   the widget speaks the app's language" || { echo "CAR FAIL the widget kept its language"; bad=1; }
# The whole app on a screen as wide as a car's, which this phone shows as a window.
adb shell am force-stop app.narrapaper; adb shell am force-stop app.narrapaper.cartest; adb shell settings put global overlay_display_devices 1280x720/160; sleep 3
screen=$(adb shell dumpsys display | grep -o 'mDisplayId=[0-9]*' | cut -d= -f2 | sort -un | tail -1); adb logcat -c
adb shell am start -W --display "$screen" -a android.intent.action.MAIN -c android.intent.category.CAR_LAUNCHER -n app.narrapaper/.MainActivity; for _ in $(seq 25); do adb logcat -d | grep -q NP_READY && break; sleep 1; done; sleep 9
adb exec-out screencap -p > shots/f-parked.png; adb shell dumpsys activity activities | grep -A12 "Display #$screen" | grep -q app.narrapaper && echo "ok   the whole app opens on a car's screen ($screen)" || { echo "CAR FAIL the app is not on the car's screen ($screen)"; bad=1; }
adb logcat -d | grep -E 'NP_READY|NP_RADIO|FATAL' | cut -c1-200; adb shell settings delete global overlay_display_devices; sleep 1
adb uninstall app.narrapaper; adb uninstall app.narrapaper.cartest; rm -rf web-car
python3 -c "
import base64, io; from PIL import Image
for n, f in (('CARSHEET', 'e-car'), ('HEARSHEET', 'h-hear'), ('WIDGETSHEET', 'i-widget'), ('ONSHEET', 'j-widget-on'), ('ENSHEET', 'k-widget-en'), ('PARKSHEET', 'f-parked')):
    im = Image.open(f'shots/{f}.png').convert('RGB'); im.thumbnail((900, 1600)); b = io.BytesIO(); im.save(b, 'JPEG', quality=70); print(n + ' ' + base64.b64encode(b.getvalue()).decode())"
exit $bad
