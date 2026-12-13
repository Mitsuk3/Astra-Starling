#!/usr/bin/env bash
set -euo pipefail
pkg=io.github.mitsuk3.astrastarling.dev
mkdir -p captures
trap 'adb logcat -d -t 1500 > captures/logcat.txt || true; grep -Ei "fatal exception|fatal signal|unsatisfiedlinkerror|panicked at|E AndroidRuntime|vulkan.*failed" captures/logcat.txt | tail -30 || true' EXIT
adb shell getprop ro.product.cpu.abilist | tee captures/abi.txt
adb shell wm size 720x1280
adb shell wm density 300
adb install -g dist/Astra-Starling-JoJo-arm64-v8a.apk
adb shell dumpsys package "$pkg" | grep -E 'versionCode|primaryCpuAbi|versionName'
adb logcat -c
adb shell am start -W -n "$pkg/io.github.juanluci.starling.LauncherActivity"
for frame in 01 02 03 04; do
  sleep 12
  adb shell dumpsys window | grep 'mCurrentFocus' | tee "captures/$frame.txt" || true
  adb exec-out screencap -p > "captures/$frame.png"
  if command -v convert >/dev/null; then
    convert "captures/$frame.png" -thumbnail '800x800>' -quality 78 jpg:- | base64 -w 3000 | sed "s/^/ASTRA_FRAME_$frame /"
  fi
  adb shell pidof "$pkg" || exit 1
done
grep -F "$pkg" captures/04.txt
