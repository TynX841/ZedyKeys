#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
font=${1:-/usr/share/sounds/sf2/TimGM6mb.sf2}
mkdir -p build/audio
g++ -O3 -std=c++17 tools/render.cpp -pthread -ldl -o build/audio/render
for probe in short hot 88 128 steal; do
    build/audio/render "$font" "$probe" "build/audio/$probe.wav"
done
g++ -O3 -std=c++17 tools/continuity.cpp -pthread -ldl -o build/audio/continuity
build/audio/continuity "$font"
for sanitizer in address undefined thread; do
    g++ -O1 -g -std=c++17 -fno-omit-frame-pointer -fsanitize="$sanitizer" -no-pie tools/rt_check.cpp -ldl -pthread -o "build/audio/$sanitizer"
    "build/audio/$sanitizer" "$font"
done
build/audio/render "$font" dense
