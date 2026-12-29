#!/usr/bin/env bash
# Cross-build of externals/dimorph2~.mxo (Apple Silicon and Intel) on Linux: ./build_mac_on_linux.sh <max-sdk-base>
# Needs: pip install ziglang==0.13.0, ld64.lld-18, llvm-lipo-18, rcodesign (RCODESIGN=path)
set -euo pipefail; cd "$(dirname "$0")"; SDK="${1:?path to max-sdk-base}"; . ./cflags.sh
I="-Isrc -I$SDK/c74support -I$SDK/c74support/max-includes -I$SDK/c74support/msp-includes"
Z="$(python3 -m ziglang env | python3 -c 'import json,sys;print(json.load(sys.stdin)["lib_dir"])')"
U=$(tr -d "'\"" < "$SDK/script/max-linker-flags.txt" | sed 's/-Wl,-U,/-U /g')
rm -rf build/mac
for ARCH in arm64 x86_64; do
  T="${ARCH/arm64/aarch64}-macos.11.0"; CC="python3 -m ziglang cc -target $T"; CXX="python3 -m ziglang c++ -target $T"
  B=build/mac/$ARCH; mkdir -p $B; for f in $CSRC; do $CC $CDEF -fPIC -c $f -o $B/$(echo $f | tr / _).o; done
  for f in src/Synth.cpp src/util/Resampler.cpp src/dimorph_max.cpp; do $CXX -std=c++17 -O3 -fPIC -fvisibility=hidden -w $I -c $f -o $B/$(basename $f).o; done
  echo 'int p(){return 0;}' > $B/p.cpp
  LIBCXX=$($CXX -O2 -fPIC -shared -o $B/p.dylib $B/p.cpp -v 2>&1 | grep -oE '[^ "]*libc\+\+(abi)?\.a' | sort -u)
  ld64.lld-18 -arch $ARCH -platform_version macos 11.0 11.0 -bundle -o $B/bundle $B/*.o $LIBCXX "$Z/libc/darwin/libSystem.tbd" \
    -F"$SDK/c74support/msp-includes" -framework MaxAudioAPI $U -exported_symbol _ext_main -dead_strip
done
M="externals/dimorph2~.mxo"; rm -rf "$M"; mkdir -p "$M/Contents/MacOS" "$M/Contents/Resources/LICENSES"
llvm-lipo-18 -create -output "$M/Contents/MacOS/dimorph2~" build/mac/arm64/bundle build/mac/x86_64/bundle
printf 'iLaX????' > "$M/Contents/PkgInfo"; cp tools/Info.plist "$M/Contents/Info.plist"; cp ../LICENSE "$M/Contents/Resources/LICENSES/GPL-3.0.txt"; cp ../LICENSES/* "$M/Contents/Resources/LICENSES/"
"${RCODESIGN:-rcodesign}" sign "$M" 2>&1 | tail -1
for ARCH in arm64 x86_64; do echo "== $ARCH"; python3 tools/check_codesig.py "$M" $ARCH | tail -4; python3 tools/inspect_mxo.py "$M" "$SDK" $ARCH; done
