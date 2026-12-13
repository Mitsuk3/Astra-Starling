#!/usr/bin/env bash
set -euo pipefail
pkg=io.github.mitsuk3.astrastarling.dev
mkdir -p captures
trap 'adb logcat -d -t 1500 > captures/logcat.txt || true; grep -Ei "fatal exception|fatal signal|unsatisfiedlinkerror|panicked at|E AndroidRuntime|vulkan.*failed" captures/logcat.txt | tail -30 || true' EXIT
adb shell getprop ro.product.cpu.abilist | tee captures/abi.txt
adb shell wm size 720x1280
adb shell wm density 300
adb shell settings put secure immersive_mode_confirmations confirmed
adb install -g dist/Astra-Starling-JoJo-arm64-v8a.apk
adb shell dumpsys package "$pkg" | grep -E 'versionCode|primaryCpuAbi|versionName'
adb logcat -c
adb shell am start -W -n "$pkg/io.github.juanluci.starling.LauncherActivity"
capture() {
  local frame=$1
  adb shell dumpsys window | grep 'mCurrentFocus' | tee "captures/$frame.txt" || true
  adb exec-out screencap -p > "captures/$frame.png"
  if command -v convert >/dev/null; then
    convert "captures/$frame.png" -thumbnail '800x800>' -quality 78 jpg:- | base64 -w 3000 | sed "s/^/ASTRA_FRAME_$frame /"
  fi
  adb shell pidof "$pkg" || exit 1
  grep -F "$pkg" "captures/$frame.txt"
}
offline_button() {
  local point
  point=$(tesseract "captures/$1.png" stdout --psm 11 tsv 2>/dev/null | awk 'tolower($12)=="offline" && $7>640 && $8>330 {print int($7+$9/2),int($8+$10/2)}' | head -1)
  if [[ -z "$point" ]]; then return 1; fi
  read -r x y <<< "$point"
  adb shell input tap "$x" "$y"
}
sleep 18
if adb shell dumpsys window | grep 'mCurrentFocus.*ImmersiveModeConfirmation'; then
  adb shell input tap 1000 355
  sleep 2
fi
capture 01
adb shell input tap 92 190
sleep 4
capture 02
adb shell input tap 90 119
sleep 3
adb shell input tap 480 618
sleep 3
adb shell input tap 640 432
sleep 22
capture 03
adb shell input tap 517 434
sleep 8
capture 04
if offline_button 04; then
  sleep 3
  capture 05
  if offline_button 05; then
    sleep 3
    capture 06
    if tesseract captures/06.png stdout --psm 11 2>/dev/null | grep -i 'offline'; then
      adb shell input tap 613 321
      sleep 2
      adb shell input text AstraQA
      sleep 1
      adb shell input keyevent 66
      sleep 2
      capture 07
      if tesseract captures/07.png stdout --psm 11 2>/dev/null | grep -i 'save'; then
        adb shell input tap 876 497
      fi
      sleep 35
      capture 08
      sleep 90
      capture 09
    fi
  fi
fi
