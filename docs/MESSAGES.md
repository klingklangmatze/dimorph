# Messages of `dimorph2~`

| Message | Effect |
|---|---|
| integers from `[midiin]` | raw MIDI; the channel is ignored |
| `note <pitch> <velocity>` | one note |
| `p <parameter> <offset> <value>` | sets a sound parameter to value + offset (0 to 127); numbers in `engine/lxr/Inc/Parameters.h` |
| `fx <effect 1-5> <index 0-3> <value>` | value of an effect: 1 distortion, 2 ring modulator, 3 compressor, 4 delay, 5 reverb |
| `velotarget <voice 0-5> <target>` | target of the velocity modulation |
| `lfovoice <voice 0-5> <voice 0-5>`, `lfotarget <voice 0-5> <target>` | voice and target of the LFO |
| `map <sound 0-6> <note>` | note in Kit mode; 0 is "any": the sound plays every note at its pitch, as in the firmware |
| `keys <0 or 1>`, `voice <0-6>` | Keys mode and the voice it plays |
| `morph <0-100>` | percent of the second kit; every parameter moves, the modulation targets stay; choices from a list are blended between two engines |
| `morphkit <slot> <values...>`, `morphon <0 or 1>` | values of the second kit: slot = parameter, or 256 + 4 x effect + index; -1 = stays. `morphon 1` when it is complete |
| `inmix <voice 0-6> <0 or 1>` | 0: the voice (6: the effect) leaves the stereo mix and is only at its own output; with FX On it still feeds the effect. The effect output is always the effect alone at full level |
| `solo <v> <0/1>`, `mute <v> <0/1>` | solo and mute of voice 0-6 |
| `loud <0/1>` | the last outlet answers `loudness` and six numbers: each voice of sound A (0) or B (1) struck once |
| `weigh` | the last outlet answers `weigh` and six numbers: how loud each voice is now against the sound that a store would keep |
| `home` | the last outlet answers `homes` and the folders for own kits and sounds, best place first |
| `hold 1`, `hold 0` | the values in between arrive all at once in one blend; until then the old sound goes on (at most 2 seconds) |
| `hit [sound 0-6]` | plays this sound, without a number the selected voice |
| `gain <dB>` | -70 to 6 |

Targets are numbered as in the table in `engine/src/tw_engine.c`. Notes start on a grid of 64 samples at 44.1 kHz, as on the hardware.
