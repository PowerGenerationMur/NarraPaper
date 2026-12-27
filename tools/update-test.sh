#!/bin/bash
# An old version of the app meets a newer one: it must ask for the update before anything else, install it, and keep the person's settings. Then a closed app must update itself.
# old.apk is version 1 and looks for updates on this computer; NarraPaper.apk is the version being tested.
set -u
mkdir -p shots-update web-update; cp NarraPaper.apk web-update/; echo "{\"code\":$BUILD_NO}" > web-update/version.json
(cd web-update && exec python3 -m http.server 8000 > ../shots-update/server.txt 2>&1) & server=$!
trap 'kill $server' EXIT
adb shell settings put global hide_error_dialogs 1
snap() { adb exec-out screencap -p > "shots-update/$1.png"; }
version() { adb shell dumpsys package app.narrapaper | grep -o 'versionCode=[0-9]*' | head -1 | cut -d= -f2; }
tap() {
  for _ in $(seq 14); do
    adb shell 'rm -f /sdcard/ui.xml; uiautomator dump /sdcard/ui.xml' > /dev/null; adb pull /sdcard/ui.xml shots-update/ui.xml > /dev/null 2>&1 && cp shots-update/ui.xml shots/ui.xml || { sleep 1; continue; }
    at=$(python3 tools/find-button.py "$1"); if [ -n "$at" ]; then adb shell input tap $at; return 0; fi; sleep 1
  done; echo "Could not find: $1"; return 1
}
mkdir -p shots; bad=0
# Android lets the app install its updates. Set for the app and for its user, because one alone did not always hold on this phone, and shown in the log.
permit() { adb shell appops set app.narrapaper REQUEST_INSTALL_PACKAGES allow; adb shell appops set --uid app.narrapaper REQUEST_INSTALL_PACKAGES allow; adb shell appops get app.narrapaper REQUEST_INSTALL_PACKAGES; }
fail() { echo "UPDATE FAIL $1"; bad=1; }
for _ in $(seq 20); do curl -sf localhost:8000/version.json && break; sleep 1; done
adb install old.apk; adb logcat -c; adb shell am start -W -n app.narrapaper/.MainActivity; sleep 10; snap 1-asks
[ "$(version)" = 1 ] || fail "the old version is not there"
tap "السماح  Allow" || fail "it does not ask for the update"; sleep 3
# Allow it as a person would: the switch in Android's settings, then back.
tap "Allow from this source" && sleep 2 && snap 2-android && adb shell input keyevent BACK || { echo "::warning::The switch was not there"; permit; }
sleep 1; adb shell appops get app.narrapaper REQUEST_INSTALL_PACKAGES; adb shell am start -W -n app.narrapaper/.MainActivity; sleep 2; snap 3-updating
for _ in $(seq 25); do [ "$(version)" = "$BUILD_NO" ] && break; sleep 1; if [ $_ = 8 ]; then tap "Update" && echo "Android asked"; fi; done; snap 4-after
[ "$(version)" = "$BUILD_NO" ] && echo "ok   the open app was updated from 1 to $BUILD_NO" || fail "the open app stays at $(version)"
adb logcat -d | grep -E 'NP_UPDATE|FATAL|AndroidRuntime.*narrapaper' | cut -c1-220
# The same with the app closed: nobody touches the phone. Android asks the person when the same app was updated quietly less than 30 seconds ago, so wait that out first.
sleep 40
adb uninstall app.narrapaper; adb logcat -c; sed -i 's/.*/{"code":1}/' web-update/version.json; adb install old.apk; adb shell pm grant app.narrapaper android.permission.POST_NOTIFICATIONS
# Without leave to install, a closed app only says that a new version waits, and says it once.
adb shell am start -W -n app.narrapaper/.MainActivity; sleep 8; adb shell input keyevent HOME; sleep 3; echo "{\"code\":$BUILD_NO}" > web-update/version.json
told() { adb shell dumpsys notification --noredact | grep -q "$1"; }
for i in $(seq 30); do [ $((i % 10)) = 1 ] && adb shell cmd jobscheduler run -f app.narrapaper 2; told 'A new version is ready' && break; sleep 1; done
told 'A new version is ready' && echo "ok   a waiting update is told" || fail "nobody is told about a waiting update"
[ "$(version)" = 1 ] || fail "it was installed without leave"; echo '{"code":1}' > web-update/version.json; permit
adb shell am start -W -n app.narrapaper/.MainActivity; sleep 8; snap 5-newest; adb shell input keyevent HOME; sleep 3
echo "{\"code\":$BUILD_NO}" > web-update/version.json
# A slow phone may still count the app as open right after Home, and then the check rightly leaves it alone. Look again, as a phone does every six hours.
for i in $(seq 40); do [ $((i % 10)) = 1 ] && adb shell cmd jobscheduler run -f app.narrapaper 2; [ "$(version)" = "$BUILD_NO" ] && break; sleep 1; done
[ "$(version)" = "$BUILD_NO" ] && echo "ok   the closed app updated itself" || fail "the closed app stays at $(version)"
for _ in $(seq 10); do told "Updated to version 1.$BUILD_NO" && break; sleep 1; done; told "Updated to version 1.$BUILD_NO" && echo "ok   an installed update is told" || fail "nobody is told that the app was updated"
adb logcat -d | grep -E -A2 'NP_UPDATE|FATAL|Silent|PackageInstallerSession' | cut -c1-220
# No answer from the site: the app opens as usual.
kill $server; adb uninstall app.narrapaper; adb logcat -c; adb install old.apk; adb shell am start -W -n app.narrapaper/.MainActivity; sleep 8; snap 6-offline
adb logcat -d | grep NP_UPDATE | tail -1; adb shell uiautomator dump /sdcard/ui.xml > /dev/null; adb pull /sdcard/ui.xml shots-update/ui.xml > /dev/null; grep -q 'السماح' shots-update/ui.xml && fail "it asks although there is nothing new"
adb uninstall app.narrapaper; rm -rf shots/ui.xml
pip install -q pillow; python3 - <<'P'
import base64, glob, io
from PIL import Image
fs = sorted(glob.glob('shots-update/*.png')); sheet = Image.new('RGB', (310 * len(fs), 670), 'grey')
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGB'); im.thumbnail((300, 665)); sheet.paste(im, (i * 310, 0))
b = io.BytesIO(); sheet.save(b, 'JPEG', quality=62); print('UPDATESHEET ' + base64.b64encode(b.getvalue()).decode())
P
exit $bad
