#!/usr/bin/env bash
# Cross-build of externals/dimorph2~.mxe64 on Linux: ./build_windows_on_linux.sh <max-sdk-base>   (g++-mingw-w64-x86-64-posix)
set -euo pipefail; cd "$(dirname "$0")"; SDK="${1:?path to max-sdk-base}"; . ./cflags.sh; X=x86_64-w64-mingw32
B=build/win; rm -rf $B; mkdir -p $B externals; for f in $CSRC; do $X-gcc-posix $CDEF -msse2 -c $f -o $B/$(echo $f | tr / _).o; done
I="-Isrc -DWIN_VERSION -DMAXAPI_USE_MSCRT -DNOMINMAX -I$SDK/c74support -I$SDK/c74support/max-includes -I$SDK/c74support/msp-includes"
for f in src/Synth.cpp src/util/Resampler.cpp src/dimorph_max.cpp; do $X-g++-posix -std=c++17 -O3 -w $I -c $f -o $B/$(basename $f).o; done
$X-g++-posix -shared -static -s -o "externals/dimorph2~.mxe64" $B/*.o "$SDK/c74support/max-includes/x64/MaxAPI.lib" "$SDK/c74support/msp-includes/x64/MaxAudio.lib" -Wl,--exclude-all-symbols
$X-objdump -p "externals/dimorph2~.mxe64" | grep -E 'DLL Name|ext_main'
