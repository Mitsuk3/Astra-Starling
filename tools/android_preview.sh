#!/usr/bin/env bash
set -euo pipefail
pkg=io.github.mitsuk3.astrastarling.dev
mkdir -p captures
trap 'adb logcat -d | grep -v " MESA " | tail -5000 > captures/logcat.txt || true; grep -Ei "fatal exception|fatal signal|unsatisfiedlinkerror|panicked at|E AndroidRuntime|vulkan.*failed" captures/logcat.txt | tail -30 || true' EXIT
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
  # A slow system launcher can put its own ANR over a healthy game.
  if adb shell dumpsys window | grep 'mCurrentFocus=.*Application Not Responding: com.google.android.apps.nexuslauncher'; then
    adb shell input tap 470 451
    sleep 5
  fi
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
offline_button 04 || { echo 'Offline profile unavailable'; exit 1; }
sleep 3
capture 05
# Second button is dark text on purple and OCR can miss it. Verify the prompt.
tesseract captures/05.png stdout --psm 11 2>/dev/null | grep -Ei 'sure|most servers'
adb shell input tap 765 412
sleep 3
capture 06
adb shell input tap 613 339
sleep 2
adb shell input text AstraQA
sleep 2
capture 06b
adb shell input keyevent 66
sleep 2
capture 07
if tesseract captures/07.png stdout --psm 11 2>/dev/null | grep -Ei 'save|use profile|AstraQA'; then
  adb shell input tap 768 435
fi
sleep 25
capture 08
sleep 64
for attempt in {1..17}; do
  sleep 12
  capture 09
  prompt=$(tesseract captures/09.png stdout --psm 11 2>/dev/null)
  if grep -Eiq 'hash differs|not the file Mojang|timed out|connection reset|error sending request' <<< "$prompt"; then
    echo "Retrying failed resource download with normal launcher integrity checks"
    adb shell input tap 764 410
    sleep 8
    continue
  fi
  if grep -Eiq 'Java 25|SIGABRT|something went wrong|assembler' <<< "$prompt"; then break; fi
done
adb shell df -h /data
# Java 25 can abort in assembler_aarch64 under ARM translation. Use Starling's
# desktop preparer with only this clean emulator's downloaded game files.
if tesseract captures/09.png stdout --psm 11 2>/dev/null | grep -Eiq 'Java 25|SIGABRT|something went wrong|assembler'; then
  test -x desktop/target/debug/sunrise-prepare
  sandbox=$(adb shell run-as "$pkg" find files -name starling-files.json | tr -d '\r' | head -1)
  [[ "$sandbox" == files/*/starling-files.json ]]
  mc=${sandbox%/starling-files.json}
  root=${mc%/minecraft}
  [[ "$mc" == "$root/minecraft" ]]
  adb shell am force-stop "$pkg"
  mkdir -p local-mc
  adb exec-out run-as "$pkg" tar -cf - -C "$mc" . | tar -xf - -C local-mc
  server=$(python3 -c 'import json;print(json.load(open("local-mc/starling-files.json"))["server"].split("/minecraft/",1)[1])')
  test -f "local-mc/$server"
  desktop/target/debug/sunrise-prepare --root "$PWD/desktop" --prepare --complete --minecraft-dir "$PWD/local-mc" --server-jar "$PWD/local-mc/$server" --output "$PWD/prepared"
  test -s prepared/sunrise-resources.json
  # Include the same pinned control overlays as Starling's Android preparer.
  python3 - <<'PYCONTROLS'
import hashlib,json,urllib.request,pathlib,concurrent.futures
manifest=json.load(open("desktop/packaging/android/bedrock-controls.json"))
target=pathlib.Path("prepared/assets/minecraft/textures/gui/bedrock")
def fetch(row):
    p=pathlib.Path(row["path"])
    assert ".." not in p.parts and not p.is_absolute()
    src="LICENSE.md" if row["path"]=="LICENSE.md" else "resource_pack/textures/"+row["source"]
    url="https://raw.githubusercontent.com/Mojang/bedrock-samples/"+manifest["revision"]+"/"+src
    with urllib.request.urlopen(url,timeout=30) as resp:
        data=resp.read(row["size"]+1)
    assert len(data)==row["size"] and hashlib.sha256(data).hexdigest()==row["sha256"]
    (target/p).parent.mkdir(parents=True,exist_ok=True)
    (target/p).write_bytes(data)
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    list(pool.map(fetch,manifest["files"]))
PYCONTROLS
  adb shell run-as "$pkg" mkdir -p "$root/resources"
  tar -cf - -C prepared . | adb shell -T run-as "$pkg" tar -xf - -C "$root/resources"
  adb shell run-as "$pkg" ls -l "$root/resources/sunrise-resources.json"
  # Retain raw inputs separately, just as if importing a desktop resource folder.
  adb shell run-as "$pkg" mv "$mc" "$root/minecraft.from-desktop"
  python3 tools/android_stand_scene.py --weather
  # Clean install, use the APK's own poses. No external renderer override.
  sha256sum dist/universal-models.smod | tee captures/models.txt
  echo "$root"
  tar -cf - -C qa-instance sunrise-mods | adb shell -T run-as "$pkg" tar -xf - -C "$root"
  adb shell "run-as $pkg sh -c 'echo mod.astraqa:true >> $root/sunrise-mods.txt'"
  adb logcat -c
  adb shell am start -W -n "$pkg/io.github.juanluci.starling.LauncherActivity"
  sleep 18
  capture 10
  adb shell input tap 480 618
  sleep 35
  capture 11
  # A clean installation asks whether to open the game directly.
  if tesseract captures/11.png stdout --psm 11 2>/dev/null | grep -Eiq 'directly|open the game|open minecraft|open Starling'; then
    adb shell input keyevent 22
    adb shell input keyevent 66
  fi
  sleep 60
  capture 12
  adb shell run-as "$pkg" ls "$root/resources" | head -30 || true
  adb logcat -d | grep -iE 'jojo|failed to load|sunrise:|prepar.*resource|ast(ra|rajojo)' | grep -v ' MESA ' | cut -c1-240 | tail -35 || true
  adb logcat -d | grep -Ei 'mod jojomod content not loaded|jojomod requested unknown item|jojo armor .*(error|missing|unknown)|panicked at' > captures/mod-errors.txt || true
  if [[ -s captures/mod-errors.txt ]]; then
    head -12 captures/mod-errors.txt
    echo "::error::Starling rejected content or bindings"
    exit 1
  fi
  # Fixed 1280x720 test profile, inspected on APK 1011. This AVD has no
  # saves or accounts other than the disposable offline AstraQA profile.
  tesseract captures/12.png stdout --psm 11 2>/dev/null | tee captures/title.txt
  if python3 tools/android_scene_buttons.py title captures/12.png; then
    solo=$(python3 tools/android_scene_buttons.py title captures/12.png)
    adb shell input tap 640 "$solo"
    sleep 20
    capture 13
    tesseract captures/13.png stdout --psm 11 2>/dev/null | tee captures/world.txt
    python3 tools/android_scene_buttons.py create captures/13.png
    # Allow commands on the local test world, then Create New World.
    adb shell input tap 486 425
    sleep 3
    capture 13b
    adb shell input tap 400 668
    sleep 80
    for n in $(seq 14 30); do
      sleep 7
      capture "$n"
      if python3 tools/weather_touch_test.py detect "captures/$n.png" > scale.txt; then break; fi
    done
    if [[ ! -s scale.txt ]]; then
      echo "::warning::Unable to measure HUD automatically, trying default 3x"
      echo 3 > scale.txt
    fi
    sleep 15
    capture weather
    for stage in menu tree back slot9 use slot4 rain slot8 shield; do
      read -r x y < <(python3 tools/weather_touch_test.py "$stage" "$(cat scale.txt)")
      adb shell input tap "$x" "$y"
      case "$stage" in
        use|rain|shield)
          # Burst only during the cast. Skip OCR and log encoding between frames.
          for f in 1 2 3 4 5; do
            sleep 0.6
            adb exec-out screencap -p > "captures/${stage}-$f.png"
          done
          sleep 2 ;;
        *) sleep 6 ;;
      esac
      capture "$stage"
    done
    adb shell run-as "$pkg" ls -l "$root" | tee captures/instance.txt
    adb logcat -d | grep -iE 'jojo|astraqa|JJR1|unknown (entity|item)|failed to (parse|load)|panicked at' | grep -v ' MESA ' | cut -c1-240 | tail -55 || true
  else
    echo "::warning::No title menu detected"
  fi
fi

test -s captures/use.png || { echo "::error::Test scene not reached"; exit 1; }
