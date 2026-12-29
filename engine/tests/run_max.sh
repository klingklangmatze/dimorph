#!/usr/bin/env bash
# Tests the Max object on Linux: tests/run_max.sh <max-sdk-base>   (after tests/run.sh)
set -euo pipefail; cd "$(dirname "$0")/.."; SDK="${1:?path to max-sdk-base}"; export ASAN_OPTIONS=detect_leaks=0 # the stand-in kernel leaks
I="-Isrc -Itests/fake_max -Itests/fake_max/macstubs -I$SDK/c74support -I$SDK/c74support/max-includes -I$SDK/c74support/msp-includes"
g++ -std=c++17 -g -fsanitize=address -w $I tests/test_max.cpp tests/fake_max/fake_max.cpp src/dimorph_max.cpp src/Synth.cpp src/util/Resampler.cpp build/plain/*.o -rdynamic -lpthread -o build/test_max
build/test_max
