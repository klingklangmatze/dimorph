#!/usr/bin/env bash
# Universal build (Apple Silicon and Intel) on a Mac with the Xcode Command Line Tools: ./build_mac.command <max-sdk-base>
set -euo pipefail; cd "$(dirname "$0")"; SDK="${1:?path to max-sdk-base}"; . ./cflags.sh
T="-arch arm64 -arch x86_64 -mmacosx-version-min=11.0"; B=build/mac; rm -rf $B; mkdir -p $B
for f in $CSRC; do clang $T $CDEF -fPIC -c $f -o $B/$(echo $f | tr / _).o; done
I="-Isrc -I$SDK/c74support -I$SDK/c74support/max-includes -I$SDK/c74support/msp-includes"
for f in src/Synth.cpp src/util/Resampler.cpp src/dimorph_max.cpp; do clang++ $T -std=c++17 -O3 -fPIC -fvisibility=hidden -w $I -c $f -o $B/$(basename $f).o; done
M="externals/dimorph2~.mxo"; rm -rf "$M"; mkdir -p "$M/Contents/MacOS" "$M/Contents/Resources/LICENSES"
clang++ $T -bundle -o "$M/Contents/MacOS/dimorph2~" $B/*.o -F"$SDK/c74support/msp-includes" -framework MaxAudioAPI $(tr -d "'\"" < "$SDK/script/max-linker-flags.txt")
printf 'iLaX????' > "$M/Contents/PkgInfo"; cp tools/Info.plist "$M/Contents/Info.plist"; cp ../LICENSE "$M/Contents/Resources/LICENSES/GPL-3.0.txt"; cp ../LICENSES/* "$M/Contents/Resources/LICENSES/"
codesign --force --sign - "$M"; codesign --verify --verbose=2 "$M"
