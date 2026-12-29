# Changes to the LXR firmware code (GPL-3.0 section 5a)

Made on 2026-12-27 by `engine/import_lxr.py`, based on commit a6350a2 of erica-synths/lxr-desktop-app:

- Only the voice engine and the headers it needs are used.
- All globals of the engine moved into one state block per instance.
- `REAL_FS` is 44100 instead of 44140 Hz.
- LFO sync uses the fractional tempo of the host.
- `modulationNode.c`: no read through a null pointer.
- `FxBus`: the reverb is compiled in; changing the effect clears the shared memory and starts reverb and distortion afresh.
- `Distortion.c`: the fold type no longer adds a constant offset at rest.
- `Delay.h`: the longest delay time no longer wraps around to one sample.
- `VerbDelay.c`, `VerbModDelay.c`: values are limited before they are stored as 16-bit floats.
- `mixer.c`: each voice and the effect are also written to their own stereo outputs, and can be left out of the mix; a voice left out still feeds the effect, which then adds only its wet part. The own output of the effect is the effect alone at full level; Dry/Wet blends in the mix. A note cut off by the next one of the same voice fades out within 5.8 ms, and voices can be turned down for a solo (`tw_voiceEnd`). The input of the effect can be blended from an older copy of the engine.
- Speed, `DrumVoice.c`, `Snare.c`, `CymbalVoice.c`, `HiHat.c`, `mixer.c`: a voice whose envelope has ended gives zeros without calculating until its next trigger; delay and reverb rest after their last echo.
- Speed, `1PoleLp.h`, `Delay.c`, `VerbTools`: `calcOnePole` is inline, and half floats are converted by inline functions on processors without them. Same results.
- Memory section attributes for the STM32 are empty.

The random generator, HAL, menu, sequencer and ports are replaced by `engine/src`.
