#!/usr/bin/env python3
"""Copies the voice engine out of a checkout of erica-synths/lxr-desktop-app and applies our changes.

    python3 import_lxr.py <lxr-desktop-app checkout> <target folder>

Changes to the original (GPL-3.0 section 5a): every global of the sound engine becomes part of one state
block per instance, the engine runs at exactly 44.1 kHz, the LFO sync takes a fractional tempo, and one
read through a null pointer (harmless on the STM32, a crash on a computer) is guarded.
"""
import re, shutil, sys
from pathlib import Path
src, dst = Path(sys.argv[1]) / "Core", Path(sys.argv[2])
if dst.exists(): shutil.rmtree(dst)
C = [str(p.relative_to(src)) for d in ("Src/Soundengine/DSPAudio", "Src/Soundengine/DSPAudio/FX", "Src/Soundengine/DSPAudio/FX/VerbTools")
     for p in sorted((src / d).glob("*.c")) if p.name != "random.c"]
C += ["Src/Soundengine/FxBus.c", "Src/Soundengine/MIDI/MidiParser.c", "Src/Soundengine/MIDI/ParameterArray.c",
      "Src/Preset/initKit.c", "Src/Parameters.c"]
for f in C + [str(p.relative_to(src)) for p in sorted((src / "Inc").rglob("*.h"))]:
    (dst / f).parent.mkdir(parents=True, exist_ok=True)
    text = (src / f).read_bytes().decode("latin-1").replace("\r\n", "\n")
    (dst / f).write_bytes(text.encode("latin-1"))
for name in ("stm32f7xx_hal_conf.h", "stm32f7xx_it.h"): (dst / "Inc" / name).unlink()

changed = set()
def sub(f, pat, rep, n=1):
    p = dst / f; t = p.read_bytes().decode("latin-1")
    t, k = re.subn(pat, lambda m: rep, t, flags=re.M)
    if k != n: sys.exit(f"{f}: {pat!r} matched {k} times, expected {n}")
    p.write_bytes(t.encode("latin-1")); changed.add(f)

D, I = "Src/Soundengine/DSPAudio/", "Inc/Soundengine/"
state = [  # name, C type, array length (None = scalar), header with the extern, file with the definition
 ("voiceArray", "DrumVoice", "NUM_DRUM_VOICES", I+"DSPAudio/DrumVoice.h", D+"DrumVoice.c"),
 ("snareVoice", "SnareVoice", None, I+"DSPAudio/Snare.h", D+"Snare.c"),
 ("cymbalVoice", "CymbalVoice", None, I+"DSPAudio/CymbalVoice.h", D+"CymbalVoice.c"),
 ("hatVoice", "HiHatVoice", None, I+"DSPAudio/HiHat.h", D+"HiHat.c"),
 ("velocityModulators", "ModulationNode", "6", I+"DSPAudio/modulationNode.h", D+"modulationNode.c"),
 ("parameterArray", "Parameter", "END_OF_SOUND_PARAMETERS", I+"MIDI/ParameterArray.h", "Src/Soundengine/MIDI/ParameterArray.c"),
 ("mixer_audioRouting", "uint8_t", "6", I+"DSPAudio/mixer.h", D+"mixer.c"),
 ("mixer_decimation_rate", "float", "7", I+"DSPAudio/mixer.h", D+"mixer.c"),
 ("mixer_decimation_cnt", "float", "6", None, D+"mixer.c"),
 ("mixer_voice_samples", "int16_t", "6", None, D+"mixer.c"),
 ("fxBus", "FxBus", None, I+"FxBus.h", "Src/Soundengine/FxBus.c"),
 ("FX_BUFFER", "__fp16", "FX_BUFFER_SIZE+1", I+"DSPAudio/FX/FxRamBuffer.h", D+"FX/FxRamBuffer.c"),
 ("midiParser_originalCcValues", "uint8_t", "0xff", I+"MIDI/MidiParser.h", "Src/Soundengine/MIDI/MidiParser.c"),
 ("activeParameters", "uint8_t", "NUM_PARAMS", "Inc/menu/menu.h", None),
]
for name, typ, n, header, cfile in state:
    access = (f"(*({typ}(*)[{n}])(tw_state + TW_OFF_{name}))" if n else f"(*({typ}*)(tw_state + TW_OFF_{name}))")
    macro = f'#include "tw_state.h"\n#define {name} {access} /* changed: per instance */'
    arr = r"\[[^\]]*\]" if n else ""
    if header: sub(header, rf"^\s*extern (INDTCMZ )?{typ} {name}{arr};.*$", macro)
    if cfile: sub(cfile, rf"^ ?(INDTCMZ )?{typ} {name}{arr};.*$", "/* changed: moved into the instance state */" if header else macro)
sub(I+"config.h", r"^#define REAL_FS\t.*$", "#define REAL_FS\t\t\t\t(float)44100.f /* changed: 44140 on the hardware */")
sub(D+"mixer.c", r"^\tmixer_addDataToOutput\(mixer_audioRouting\[", "\ttw_voiceOut(mixer_audioRouting[", 18)
sub(D+"mixer.c", r"^IN_ITCM_RAM void mixer_calcNextSampleBlock\(", """/* changed: every voice also goes to its own output, and it can be taken out of the mix */
#define tw_voiceOut(route, panL, panR, data, ...) do { const uint8_t v = (uint8_t)(&(route) - mixer_audioRouting); const float l = (panL), r = (panR); \\
	int sound = 0; for(int k=0;k<OUTPUT_DMA_SIZE;k++) sound |= (data)[k]; \\
	if(!sound) { memset(tw_taps[v], 0, sizeof tw_taps[v]); break; } \\
	for(int k=0;k<OUTPUT_DMA_SIZE;k++) { tw_taps[v][2*k] = (data)[k]*l; tw_taps[v][2*k+1] = (data)[k]*r; } \\
	const int send = (route) == MIXER_ROUTING_FX_BUS; \\
	if(send || !tw_notInMix[v]) mixer_addDataToOutput((route), l, r, (data), __VA_ARGS__); \\
	if(send && tw_notInMix[v]) { mixer_addDataToOutput((route), l, r, (data), 0, 0, 0, 0, onlyWet); anyWet = 1; } } while(0)

IN_ITCM_RAM void mixer_calcNextSampleBlock(""")
sub(D+"mixer.c", r"^\tFxBus_process\(fxBusData,.*$", """\t/* changed: the effect also goes to its own output, and it can be taken out of the mix */
	extern void tw_bus(int16_t* data);
	tw_bus(fxBusData); /* no jump into the memory of the delay */
	bufferTool_clearBuffer(tw_taps[6],OUTPUT_DMA_SIZE*2);
	extern int tw_fxAsleep(const int16_t* in); extern void tw_fxWatch(const int16_t* in, const int16_t* out);
	if(tw_fxAsleep(fxBusData)) return; /* delay or reverb after its last echo */
	{
		/* the own output gets the effect alone at full level, like a return track; Dry/Wet blends only in the mix.
		   Out of the mix the effect leaves the voices as they are. Without an effect the own output is a plain send. */
		int16_t unused[OUTPUT_DMA_SIZE*2];
		const float amount = fxBus.fxType == FX_OFF || tw_notInMix[6] ? 0.f : fxBus.dryWet, kept = fxBus.dryWet;
		fxBus.dryWet = .5f; /* at 1 the difference of a loud effect and a loud voice does not fit into 16 bits */
		FxBus_process(fxBusData, unused, unused+1, tw_taps[6], tw_taps[6]+1, OUTPUT_DMA_SIZE);
		fxBus.dryWet = kept;
		for(int k=0;k<OUTPUT_DMA_SIZE*2;k++)
		{
			if(fxBus.fxType != FX_OFF) tw_taps[6][k] = __SSAT(2 * tw_taps[6][k] - fxBusData[k],16);
			const int32_t dry = fxBusData[k] - (anyWet ? onlyWet[k] : 0);
			output2[pos+k] = __SSAT(output2[pos+k] + (int32_t)lrintf(dry + (tw_taps[6][k] - (float)dry)*amount),16);
		}
	}
	tw_fxWatch(fxBusData, tw_taps[6]);""")
for h, m in ((I+"config.h", "INDTCM"), (I+"config.h", "INDTCMZ"), (I+"config.h", "IN_ITCM_RAM"), ("Inc/main.h", "INDTCM"), ("Inc/main.h", "INDTCMZ")):
    sub(h, rf"^#define {m} .*$", f"#define {m} /* changed: no memory sections on a computer */")
sub(I+"FxBus.h", r"^#define USE_REVERB 0$", "#define USE_REVERB 1 /* changed: the reverb of the firmware is off on the hardware */")
sub("Src/Soundengine/FxBus.c", r"^\t//memset\(FX_BUFFER.*$",
    "\tmemset(FX_BUFFER, 0, sizeof FX_BUFFER); /* changed: delay and reverb share this memory, start both from silence */\n\tReverb_init(&fxBus.reverb);\n\tDistortion_init(&fxBus.distortion);")
sub("Src/Soundengine/FxBus.c", r'^#include "Soundengine/FxBus.h"$', '#include "Soundengine/FxBus.h"\n#include <string.h>')
sub("Src/Soundengine/MIDI/MidiParser.c", r"if\(\(value\.itg == FX_REVERB\) && \(fxBus\.fxType != value\.itg\)\) FxBus_prepareFxChange\(\);", "if(fxBus.fxType != value.itg) FxBus_prepareFxChange(); /* changed */")
sub(I+"DSPAudio/FX/Delay.h", r"^#define HI_MAX FX_BUFFER_SIZE .*$", "#define HI_MAX (FX_BUFFER_SIZE-2) /* changed: the longest time wrapped around to one sample */")
for c in "12":
    sub(D+"FX/Distortion.c", rf"^\t\t\t\tval{c} = foldback\(dist->lp3_state\[{int(c)-1}\], 1\.f\) \* dist->p3;$",
        f"\t\t\t\tval{c} = (foldback(dist->lp3_state[{int(c)-1}], 1.f) - dist->p1) * dist->p3; /* changed: no DC at rest, it took headroom from all voices */", 2 if c == "1" else 1)
sub(D+"FX/VerbTools/VerbModDelay.c", r"^\t  d->ramBuffer\[w\] = \(__fp16\)in;$", "\t  if(!(in > -8.f)) in = -8.f; else if(in > 8.f) in = 8.f; /* changed: no overflow at full decay */\n\t  d->ramBuffer[w] = (__fp16)in;")
sub(D+"FX/VerbTools/VerbDelay.c", r"^     d->ramBuffer\[d->writePtr\] = \(__fp16\)in;$", "     if(!(in > -8.f)) in = -8.f; else if(in > 8.f) in = 8.f; /* changed: no overflow at full decay */\n     d->ramBuffer[d->writePtr] = (__fp16)in;")
# speed: same results, fewer calls
sub(I+"DSPAudio/1PoleLp.h", r"^float calcOnePole\(OnePoleFilter\* filter, double input\);$", """/* changed: inline, it runs once per sample */
static inline float calcOnePole(OnePoleFilter* filter, double input)
{
	filter->b = fmaf(filter->r, input - filter->b, filter->b);
	return filter->b;
}""")
sub(D+"1PoleLp.c", r"^IN_ITCM_RAM float calcOnePole\(OnePoleFilter\* filter, double input\)\n\{[^}]*\}", "/* changed: calcOnePole is in the header */")
sub(D+"mixer.c", r"^\tint16_t fxBusData\[OUTPUT_DMA_SIZE\*2\];$", "\tint16_t fxBusData[OUTPUT_DMA_SIZE*2];\n\tint16_t onlyWet[OUTPUT_DMA_SIZE*2] = {0}; int anyWet = 0; /* changed: voices that are not in the mix give the effect no dry part */")
def every(f, pat, rep, n):
    p = dst / f; t, k = re.subn(pat, rep, p.read_bytes().decode("latin-1"))
    if k != n: sys.exit(f"{f}: {pat!r} matched {k} times, expected {n}")
    p.write_bytes(t.encode("latin-1")); changed.add(f)
every(D+"FX/VerbTools/VerbDelay.c", r"__fp16 (result|out) = (d->ramBuffer\[[^;]*\]);", r"float \1 = TW_H2F(\2);", 3)
every(D+"FX/VerbTools/VerbModDelay.c", r"__fp16 (result|out) = (d->ramBuffer\[[^;]*\]);", r"float \1 = TW_H2F(\2);", 2)
every(D+"FX/VerbTools/VerbDelay.c", r"\(__fp16\)in;", "TW_F2H(in);", 1); every(D+"FX/VerbTools/VerbModDelay.c", r"\(__fp16\)in;", "TW_F2H(in);", 1)
every(D+"FX/Delay.c", r"\(__fp16\)val;", "TW_F2H(val);", 3); every(D+"FX/Delay.c", r"\(float\)(FX_BUFFER\[[^\]]*(?:->[^\]]*)?\])", r"TW_H2F(\1)", 12)
sub(D+"lfo.c", r"float bpm =  seq_getBpm\(\);", 'extern float tw_bpm(void); float bpm = tw_bpm(); /* changed: fractional tempo */')
sub(D+"modulationNode.c", r"^\t\tconst Parameter \*p=&parameterArray\[idx\];$",
    "\t\tconst Parameter *p=&parameterArray[idx];\n\t\tif(!p->ptr) return; /* changed: no read through a null pointer */")
# silence costs nothing: a voice whose envelope has ended gives zeros until its next trigger, which resets its oscillators.
# Only the smoothing of volume and drive goes on.
DRUM = """	/* changed: silent until the next trigger */
	if(tw_ended(&voiceArray[voiceNr].oscVolEg) && voiceArray[voiceNr].ampFilterInput == 0 && voiceArray[voiceNr].lastGain == 0)
	{
		tw_settle(&voiceArray[voiceNr].MixerPageFilter[0], voiceArray[voiceNr].vol, size);
		tw_settle(&voiceArray[voiceNr].FaderVolumeFilter, adc_getFaderVolume(voiceNr), size);
		tw_settle(&voiceArray[voiceNr].distortion.DriveParamFilter, voiceArray[voiceNr].distortion.shape, size);
		tw_silence(buf, size);
		return;
	}
	int16_t modBuf[size];"""
sub(D+"DrumVoice.c", r"^	int16_t modBuf\[size\];$", DRUM)
def quiet(f, voice, first, idx):
    sub(f, first, f"""	/* changed: silent until the next trigger */
	if(tw_ended(&{voice}.oscVolEg) && {voice}.egValueOscVol == 0)
	{{
		tw_settle(&{voice}.FaderVolumeFilter, adc_getFaderVolume({idx}), size);
		tw_silence(buf, size);
		return;
	}}
""" + first.replace("\\", "").strip("^$"))
quiet(D+"Snare.c", "snareVoice", r"^	int16_t transBuf\[size\];$", 3)
quiet(D+"CymbalVoice.c", "cymbalVoice", r"^		int16_t mod\[size\];$", 4)
quiet(D+"HiHat.c", "hatVoice", r"^	int16_t mod1\[size\],mod2\[size\];$", 5)
sub(I+"DSPAudio/1PoleLp.h", r"^void calcOnePoleBlock\(OnePoleFilter\* filter, int16_t\* buf, const uint8_t size\);$", """void calcOnePoleBlock(OnePoleFilter* filter, int16_t* buf, const uint8_t size);
/* changed: help for silent voices */
#define tw_ended(eg) ((eg)->state == EG_STOPPED || ((eg)->state == EG_D && (eg)->value == 0))
static inline void tw_settle(OnePoleFilter* f, float to, int n)
{
	while(n-- > 0) { const double was = f->b; calcOnePole(f, to); if(f->b == was) return; }
}
static inline void tw_silence(int16_t* buf, int n) { for(int i=0;i<n;i++) buf[i] = 0; }""")
every(D+"mixer.c", r"(?m)^\tmixer_decimateBlock\((\d),sampleData\);$", r"\ttw_voiceEnd(\1,sampleData); /* changed: the note before fades out; solo */\n\tmixer_decimateBlock(\1,sampleData);", 6)
sub(D+"mixer.c", r"^/\* changed: every voice also goes to its own output, and it can be taken out of the mix \*/$", "extern void tw_voiceEnd(int voice, int16_t* data);\n/* changed: every voice also goes to its own output, and it can be taken out of the mix */")
# the drive of the filter starts at 0.4, so a filter made every sound 8 dB quieter. Below 1 the output makes up for it.
every(D+"ResonantFilter.c", r"(?m)^\tconst float ff \t= f\*f;$", "\tconst float ff \t= f*f;\n\tconst float even = TW_FILTER_EVEN && filter->drive < 1.f ? 1.f/filter->drive : 1.f; /* changed: same loudness as without the filter */", 2)
every(D+"ResonantFilter.c", r"(?m)^\t\t\ttmp = \(filter->b  \* FILTER_GAIN\);$", "\t\t\ttmp = (filter->b  * FILTER_GAIN * even);", 2)
every(D+"ResonantFilter.c", r"(?m)^\t\t\tbuf\[i\] = __SSAT\(buf\[i\],16\);$", "\t\t\tbuf[i] = __SSAT((int32_t)(buf[i]*even),16);", 2)
note = " *\n * MODIFIED for Dimorph, 2026-12-27: see import_lxr.py and CHANGES.md.\n"
for f in changed:
    p = dst / f; t = p.read_bytes().decode("latin-1"); i = t.find("SPDX-License-Identifier")
    if i < 0 and f == "Inc/main.h": p.write_bytes(("/* MODIFIED for Dimorph, 2026-12-27: memory section macros emptied, see import_lxr.py */\n" + t).encode("latin-1")); continue
    if i < 0: sys.exit("no licence header in " + f)
    j = t.index("\n", i) + 1
    p.write_bytes((t[:j] + note + t[j:]).encode("latin-1"))
print(f"{len(C)} C files, {len(changed)} files changed")
