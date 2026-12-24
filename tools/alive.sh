adb install NarraPaper.apk; adb logcat -c; adb shell am start -W -n app.narrapaper/.MainActivity; date
for i in $(seq 12); do sleep 5; timeout 5 adb shell echo "alive $((i*5))" || { echo "DEAD after $((i*5))"; ps aux | grep -c '[q]emu-system'; exit 1; }; done
adb logcat -d | grep -oE 'NP_(READY|PRICES).*|Uncaught.*' | cut -c1-150; echo SURVIVED
