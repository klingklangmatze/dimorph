#!/usr/bin/env bash
# Engine tests on Linux (gcc): normal build and a build with address and undefined-behaviour checks.
set -euo pipefail; cd "$(dirname "$0")/.."; . ./cflags.sh
for kind in plain sanitize; do
  X=""; [ $kind = sanitize ] && X="-g -fsanitize=address,undefined -fno-sanitize=alignment,shift"
  B=build/$kind; rm -rf $B; mkdir -p $B; OBJ=""
  for f in $CSRC; do o=$B/$(echo $f | tr / _).o; echo "gcc $CDEF $X -c $f -o $o"; OBJ="$OBJ $o"; done | xargs -P 4 -I{} sh -c "{}"
  g++ -std=c++17 -O2 $X -w -Isrc -Isrc/shim -Ilxr/Inc src/Synth.cpp src/util/Resampler.cpp tests/test_engine.cpp $(ls $B/*.o) -lpthread -o $B/test
  echo "== $kind"; $B/test 2>&1 | tee $B/log.txt; ! grep -q 'runtime error' $B/log.txt
done
