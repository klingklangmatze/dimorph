# shared by all builds; run from engine/
CDEF="-std=gnu11 -fgnu89-inline -fcommon -O3 -fno-strict-aliasing -fvisibility=hidden -w -include src/shim/tw_fast.h -Isrc -Isrc/shim -Ilxr/Inc -Ilxr/Inc/Soundengine -Ilxr/Inc/Soundengine/DSPAudio"
CSRC="$(find lxr/Src -name '*.c' ! -path '*/VerbTools/*' ! -name Reverb.c | sort) src/tw_engine.c src/tw_stubs.c src/tw_reverb.c"
