/* Dimorph: C interface to the voice engine of the LXR firmware.
   SPDX-License-Identifier: GPL-3.0-only */
#include "tw_engine.h"
#include <math.h>
#include "tw_state.h"
#include "Soundengine/Soundengine.h"
#include "Soundengine/DSPAudio/mixer.h"
#include "Soundengine/DSPAudio/DrumVoice.h"
#include "Soundengine/DSPAudio/Snare.h"
#include "Soundengine/DSPAudio/HiHat.h"
#include "Soundengine/DSPAudio/CymbalVoice.h"
#include "Soundengine/DSPAudio/modulationNode.h"
#include "Soundengine/DSPAudio/lfo.h"
#include "Soundengine/DSPAudio/FX/FxRamBuffer.h"
#include "Soundengine/MIDI/MidiParser.h"
#include "Soundengine/FxBus.h"
#include "menu/menu.h"
#include "Parameters.h"
#include "Preset/InitKit.h"

__thread unsigned char* tw_state;

typedef struct { float bpm; uint32_t rng; } Misc;
#define misc (*(Misc*)(tw_state + TW_OFF_misc))

enum { TW_TAIL = 256 }; /* 5.8 ms */
#define FITS(name, type, count, next) _Static_assert(TW_OFF_##name + sizeof(type) * (count) <= TW_OFF_##next, #name)
FITS(voiceArray, DrumVoice, NUM_DRUM_VOICES, snareVoice);
FITS(snareVoice, SnareVoice, 1, cymbalVoice);
FITS(cymbalVoice, CymbalVoice, 1, hatVoice);
FITS(hatVoice, HiHatVoice, 1, velocityModulators);
FITS(velocityModulators, ModulationNode, 6, parameterArray);
FITS(parameterArray, Parameter, END_OF_SOUND_PARAMETERS, mixer_audioRouting);
FITS(mixer_audioRouting, uint8_t, 6, mixer_decimation_rate);
FITS(mixer_decimation_rate, float, 7, mixer_decimation_cnt);
FITS(mixer_decimation_cnt, float, 6, mixer_voice_samples);
FITS(mixer_voice_samples, int16_t, 6, fxBus);
FITS(fxBus, FxBus, 1, midiParser_originalCcValues);
FITS(midiParser_originalCcValues, uint8_t, 0xff, activeParameters);
FITS(activeParameters, uint8_t, NUM_PARAMS, misc);
FITS(misc, Misc, 1, notInMix);
FITS(taps, int16_t, 7 * 128, rest);
FITS(rest, uint32_t, 8, tails);
typedef struct { float down[6]; uint32_t want; } Solo;
FITS(tails, int16_t, 6 * TW_TAIL, solo);
FITS(solo, Solo, 1, FX_BUFFER);
_Static_assert(OUTPUT_DMA_SIZE == TW_BLOCK && TW_BLOCK == 64, "block size");
_Static_assert(sizeof(__fp16) * (FX_BUFFER_SIZE + 1) <= 65536, "FX_BUFFER");
_Static_assert(TW_FX_TYPE_PAR == PAR_FX_TYPE && TW_FX_P1_PAR == PAR_FX_P1 && TW_FX_TYPES == FX_REVERB + 1, "effect parameters");
_Static_assert(TW_NUM_SOUND_PARAMS == END_OF_SOUND_PARAMETERS, "parameter count");

/* what the engine expects from the rest of the firmware */
GPIO_TypeDef host_gpio = { .IDR = 0xffffffff }; /* all output jacks connected */
DWT_T_ host_dwt;
float tw_bpm(void) { return misc.bpm; }
uint32_t GetRngValue(void)
{
	uint32_t x = misc.rng;
	x ^= x << 13; x ^= x >> 17; x ^= x << 5;
	return misc.rng = x;
}
float adc_getFaderVolume(uint8_t idx) { (void)idx; return 1.f; }

/* generic target names; the numbers are offsets into this table for each voice */
#define V6(a, b, c, d, e, f) { a, b, c, d, e, f }
static const struct { const char* name; uint8_t par[6]; } targets[] = {
	{ "Off", { 0 } },
	{ "Coarse", V6(PAR_COARSE1, PAR_COARSE2, PAR_COARSE3, PAR_COARSE4, PAR_COARSE5, PAR_COARSE6) },
	{ "Fine", V6(PAR_FINE1, PAR_FINE2, PAR_FINE3, PAR_FINE4, PAR_FINE5, PAR_FINE6) },
	{ "Wave", V6(PAR_OSC_WAVE_DRUM1, PAR_OSC_WAVE_DRUM2, PAR_OSC_WAVE_DRUM3, PAR_OSC_WAVE_SNARE, PAR_WAVE1_CYM, PAR_WAVE1_HH) },
	{ "PWM", V6(PAR_PWM_1, PAR_PWM_2, PAR_PWM_3, PAR_PWM_4, PAR_PWM_5, PAR_PWM_6) },
	{ "Noise", V6(0, 0, 0, PAR_NOISE_FREQ1, 0, 0) },
	{ "Mix", V6(0, 0, 0, PAR_MIX1, 0, 0) },
	{ "Attack", V6(PAR_VELOA1, PAR_VELOA2, PAR_VELOA3, PAR_VELOA4, PAR_VELOA5, PAR_VELOA6) },
	{ "Decay", V6(PAR_VELOD1, PAR_VELOD2, PAR_VELOD3, PAR_VELOD4, PAR_VELOD5, PAR_VELOD6_CLOSED) },
	{ "Dec Open", V6(0, 0, 0, 0, 0, PAR_VELOD6_OPEN) },
	{ "Repeat", V6(0, 0, 0, PAR_REPEAT4, PAR_REPEAT5, 0) },
	{ "Amp Slope", V6(PAR_VOL_SLOPE1, PAR_VOL_SLOPE2, PAR_VOL_SLOPE3, PAR_VOL_SLOPE4, PAR_VOL_SLOPE5, PAR_VOL_SLOPE6) },
	{ "Pitch Dec", V6(PAR_MOD_EG1, PAR_MOD_EG2, PAR_MOD_EG3, PAR_MOD_EG4, 0, 0) },
	{ "Pitch Slp", V6(PAR_PITCH_SLOPE1, PAR_PITCH_SLOPE2, PAR_PITCH_SLOPE3, PAR_PITCH_SLOPE4, 0, 0) },
	{ "Pitch Amt", V6(PAR_MODAMNT1, PAR_MODAMNT2, PAR_MODAMNT3, PAR_MODAMNT4, 0, 0) },
	{ "FM Amt", V6(PAR_FMAMNT1, PAR_FMAMNT2, PAR_FMAMNT3, 0, 0, 0) },
	{ "FM Freq", V6(PAR_FM_FREQ1, PAR_FM_FREQ2, PAR_FM_FREQ3, 0, 0, 0) },
	{ "FM1 Freq", V6(0, 0, 0, 0, PAR_MOD_OSC_F1_CYM, PAR_MOD_OSC_F1) },
	{ "FM2 Freq", V6(0, 0, 0, 0, PAR_MOD_OSC_F2_CYM, PAR_MOD_OSC_F2) },
	{ "FM1 Gain", V6(0, 0, 0, 0, PAR_MOD_OSC_GAIN1_CYM, PAR_MOD_OSC_GAIN1) },
	{ "FM2 Gain", V6(0, 0, 0, 0, PAR_MOD_OSC_GAIN2_CYM, PAR_MOD_OSC_GAIN2) },
	{ "Trans Wave", V6(PAR_TRANS1_WAVE, PAR_TRANS2_WAVE, PAR_TRANS3_WAVE, PAR_TRANS4_WAVE, PAR_TRANS5_WAVE, PAR_TRANS6_WAVE) },
	{ "Trans Vol", V6(PAR_TRANS1_VOL, PAR_TRANS2_VOL, PAR_TRANS3_VOL, PAR_TRANS4_VOL, PAR_TRANS5_VOL, PAR_TRANS6_VOL) },
	{ "Trans Freq", V6(PAR_TRANS1_FREQ, PAR_TRANS2_FREQ, PAR_TRANS3_FREQ, PAR_TRANS4_FREQ, PAR_TRANS5_FREQ, PAR_TRANS6_FREQ) },
	{ "Filt Freq", V6(PAR_FILTER_FREQ_1, PAR_FILTER_FREQ_2, PAR_FILTER_FREQ_3, PAR_FILTER_FREQ_4, PAR_FILTER_FREQ_5, PAR_FILTER_FREQ_6) },
	{ "Filt Reso", V6(PAR_RESO_1, PAR_RESO_2, PAR_RESO_3, PAR_RESO_4, PAR_RESO_5, PAR_RESO_6) },
	{ "Filt Drive", V6(PAR_FILTER_DRIVE_1, PAR_FILTER_DRIVE_2, PAR_FILTER_DRIVE_3, PAR_FILTER_DRIVE_4, PAR_FILTER_DRIVE_5, PAR_FILTER_DRIVE_6) },
	{ "LFO Rate", V6(PAR_FREQ_LFO1, PAR_FREQ_LFO2, PAR_FREQ_LFO3, PAR_FREQ_LFO4, PAR_FREQ_LFO5, PAR_FREQ_LFO6) },
	{ "LFO Amt", V6(PAR_AMOUNT_LFO1, PAR_AMOUNT_LFO2, PAR_AMOUNT_LFO3, PAR_AMOUNT_LFO4, PAR_AMOUNT_LFO5, PAR_AMOUNT_LFO6) },
	{ "Volume", V6(PAR_VOL1, PAR_VOL2, PAR_VOL3, PAR_VOL4, PAR_VOL5, PAR_VOL6) },
	{ "Pan", V6(PAR_PAN1, PAR_PAN2, PAR_PAN3, PAR_PAN4, PAR_PAN5, PAR_PAN6) },
	{ "SRR", V6(PAR_VOICE_DECIMATION1, PAR_VOICE_DECIMATION2, PAR_VOICE_DECIMATION3, PAR_VOICE_DECIMATION4, PAR_VOICE_DECIMATION5, PAR_VOICE_DECIMATION6) },
	{ "Drive", V6(PAR_DRIVE1, PAR_DRIVE2, PAR_DRIVE3, PAR_SNARE_DISTORTION, PAR_CYMBAL_DISTORTION, PAR_HAT_DISTORTION) },
	{ "FX Par 1", V6(PAR_FX_P1, PAR_FX_P1, PAR_FX_P1, PAR_FX_P1, PAR_FX_P1, PAR_FX_P1) },
	{ "FX Par 2", V6(PAR_FX_P2, PAR_FX_P2, PAR_FX_P2, PAR_FX_P2, PAR_FX_P2, PAR_FX_P2) },
	{ "FX Par 3", V6(PAR_FX_P3, PAR_FX_P3, PAR_FX_P3, PAR_FX_P3, PAR_FX_P3, PAR_FX_P3) },
	{ "FX Par 4", V6(PAR_FX_P4, PAR_FX_P4, PAR_FX_P4, PAR_FX_P4, PAR_FX_P4, PAR_FX_P4) },
	{ "Wave 2", V6(PAR_MOD_WAVE_DRUM1, PAR_MOD_WAVE_DRUM2, PAR_MOD_WAVE_DRUM3, 0, PAR_WAVE2_CYM, PAR_WAVE2_HH) },
	{ "Wave 3", V6(0, 0, 0, 0, PAR_WAVE3_CYM, PAR_WAVE3_HH) },
	{ "FM Mode", V6(PAR_MIX_MOD_1, PAR_MIX_MOD_2, PAR_MIX_MOD_3, 0, 0, 0) },
	{ "Filt Type", V6(PAR_FILTER_TYPE_1, PAR_FILTER_TYPE_2, PAR_FILTER_TYPE_3, PAR_FILTER_TYPE_4, PAR_FILTER_TYPE_5, PAR_FILTER_TYPE_6) },
	{ "LFO Wave", V6(PAR_WAVE_LFO1, PAR_WAVE_LFO2, PAR_WAVE_LFO3, PAR_WAVE_LFO4, PAR_WAVE_LFO5, PAR_WAVE_LFO6) },
	{ "LFO Sync", V6(PAR_SYNC_LFO1, PAR_SYNC_LFO2, PAR_SYNC_LFO3, PAR_SYNC_LFO4, PAR_SYNC_LFO5, PAR_SYNC_LFO6) },
	{ "LFO Retrig", V6(PAR_RETRIGGER_LFO1, PAR_RETRIGGER_LFO2, PAR_RETRIGGER_LFO3, PAR_RETRIGGER_LFO4, PAR_RETRIGGER_LFO5, PAR_RETRIGGER_LFO6) },
	{ "LFO Offset", V6(PAR_OFFSET_LFO1, PAR_OFFSET_LFO2, PAR_OFFSET_LFO3, PAR_OFFSET_LFO4, PAR_OFFSET_LFO5, PAR_OFFSET_LFO6) },
	{ "Velo Amt", V6(PAR_VELO_MOD_AMT_1, PAR_VELO_MOD_AMT_2, PAR_VELO_MOD_AMT_3, PAR_VELO_MOD_AMT_4, PAR_VELO_MOD_AMT_5, PAR_VELO_MOD_AMT_6) },
	{ "To Vol", V6(PAR_VOLUME_MOD_ON_OFF1, PAR_VOLUME_MOD_ON_OFF2, PAR_VOLUME_MOD_ON_OFF3, PAR_VOLUME_MOD_ON_OFF4, PAR_VOLUME_MOD_ON_OFF5, PAR_VOLUME_MOD_ON_OFF6) },
};
int tw_engine_num_targets(void) { return (int)(sizeof targets / sizeof targets[0]); }
const char* tw_engine_target_name(int t) { return t >= 0 && t < tw_engine_num_targets() ? targets[t].name : ""; }
int tw_engine_target(int v, int t) { return v >= 0 && v < 6 && t >= 0 && t < tw_engine_num_targets() ? targets[t].par[v] : 0; }

static ModulationNode* lfoNode(int v)
{
	return v < 3 ? &voiceArray[v].lfo.modTarget : v == 3 ? &snareVoice.lfo.modTarget
		: v == 4 ? &cymbalVoice.lfo.modTarget : &hatVoice.lfo.modTarget;
}

size_t tw_engine_size(void) { return TW_STATE_SIZE; }

int tw_engine_param_ok(int p)
{
	if (p < PAR_OSC_WAVE_DRUM1 || p >= END_OF_SOUND_PARAMETERS) return 0;
	if (p == PAR_NRPN_DATA_ENTRY_COARSE || p == PAR_NRPN_FINE || p == PAR_NRPN_COARSE || p == PAR_BANK_CHANGE) return 0;
	if (p >= PAR_VEL_DEST_1 && p <= PAR_VEL_DEST_6) return 0;   /* tw_engine_velo_target */
	if (p >= PAR_VOICE_LFO1 && p <= PAR_TARGET_LFO6) return 0;  /* tw_engine_lfo_target */
	if (p > PAR_AUDIO_OUT6 && p <= PAR_UNUSED_7) return 0;
	if (p > PAR_FX_DELAY_TYPE) return 0;
	if (p == PAR_FX_ROUTING || p == PAR_FX_REVERB_TYPE) return 0; /* one stereo output; no function */
	return 1;
}

/* Delay and reverb rest when nothing has come in or out for longer than their longest time. Anything new wakes them, and so
   does a change of their settings. While an LFO moves one of these settings they stay awake. */
#define rest ((uint32_t*)(tw_state + TW_OFF_rest))
enum { FX_LONGEST = 1100 }; /* blocks, 1.6 s: twice the longest delay */
static int silent(const int16_t* x) { int s = 0; for (int i = 0; i < TW_BLOCK * 2; i++) s |= x[i]; return !s; }
int tw_fxAsleep(const int16_t* in)
{
	return rest[0] > FX_LONGEST && !rest[1] && (fxBus.fxType == FX_DELAY || fxBus.fxType == FX_REVERB) && silent(in);
}
void tw_fxWatch(const int16_t* in, const int16_t* out) { rest[0] = silent(in) && silent(out) ? rest[0] + 1 : 0; }
static int isFx(int p) { return p >= PAR_FX_TYPE && p <= PAR_FX_DELAY_TYPE; }

_Static_assert(TW_FX_WET_PAR == PAR_FX_DRY_WET, "effect parameters");
int tw_engine_is_choice(int p)
{
	switch (p)
	{
	case PAR_OSC_WAVE_DRUM1: case PAR_OSC_WAVE_DRUM2: case PAR_OSC_WAVE_DRUM3: case PAR_OSC_WAVE_SNARE: case PAR_WAVE1_CYM: case PAR_WAVE1_HH:
	case PAR_MOD_WAVE_DRUM1: case PAR_MOD_WAVE_DRUM2: case PAR_MOD_WAVE_DRUM3: case PAR_WAVE2_CYM: case PAR_WAVE3_CYM: case PAR_WAVE2_HH: case PAR_WAVE3_HH:
	case PAR_MIX_MOD_1: case PAR_MIX_MOD_2: case PAR_MIX_MOD_3:
	case PAR_FILTER_TYPE_1: case PAR_FILTER_TYPE_2: case PAR_FILTER_TYPE_3: case PAR_FILTER_TYPE_4: case PAR_FILTER_TYPE_5: case PAR_FILTER_TYPE_6:
	case PAR_AUDIO_OUT1: case PAR_AUDIO_OUT2: case PAR_AUDIO_OUT3: case PAR_AUDIO_OUT4: case PAR_AUDIO_OUT5: case PAR_AUDIO_OUT6:
	case PAR_TRANS1_WAVE: case PAR_TRANS2_WAVE: case PAR_TRANS3_WAVE: case PAR_TRANS4_WAVE: case PAR_TRANS5_WAVE: case PAR_TRANS6_WAVE:
	case PAR_WAVE_LFO1: case PAR_WAVE_LFO2: case PAR_WAVE_LFO3: case PAR_WAVE_LFO4: case PAR_WAVE_LFO5: case PAR_WAVE_LFO6:
	case PAR_SYNC_LFO1: case PAR_SYNC_LFO2: case PAR_SYNC_LFO3: case PAR_SYNC_LFO4: case PAR_SYNC_LFO5: case PAR_SYNC_LFO6:
	case PAR_RETRIGGER_LFO1: case PAR_RETRIGGER_LFO2: case PAR_RETRIGGER_LFO3: case PAR_RETRIGGER_LFO4: case PAR_RETRIGGER_LFO5: case PAR_RETRIGGER_LFO6:
	case PAR_VOLUME_MOD_ON_OFF1: case PAR_VOLUME_MOD_ON_OFF2: case PAR_VOLUME_MOD_ON_OFF3: case PAR_VOLUME_MOD_ON_OFF4: case PAR_VOLUME_MOD_ON_OFF5: case PAR_VOLUME_MOD_ON_OFF6:
	case PAR_FX_TYPE: case PAR_FX_DIST_TYPE: case PAR_FX_WAVE: case PAR_FX_RATIO: case PAR_FX_DELAY_TYPE: return 1;
	default: return 0;
	}
}

int tw_engine_default(int p)
{
	if (p >= PAR_AUDIO_OUT1 && p <= PAR_AUDIO_OUT6) return 0;
	if (p == PAR_FX_TYPE) return FX_OFF;
	return p >= 0 && p + 8 < INIT_KIT_SIZE ? initKit[p + 8] : 0;
}

static void apply(int p, int v)
{
	MidiMsg m;
	memset(&m, 0, sizeof m);
	activeParameters[p] = (uint8_t)v;
	m.status = p < 128 ? MIDI_CC : MIDI_CC2;
	m.data1 = (p < 128 ? p + 1 : p - 128) & 0x7f;
	m.data2 = (uint8_t)v;
	midiParser_ccHandler(m, 1, 0, 0.f);
}

void tw_engine_param(void* s, int p, int v)
{
	if (!tw_engine_param_ok(p)) return;
	tw_state = (unsigned char*)s;
	if (p >= PAR_AUDIO_OUT1 && p <= PAR_AUDIO_OUT6) v = v > 0 ? MIXER_ROUTING_FX_BUS : MIXER_ROUTING_DAC1_STEREO;
	if (p == PAR_FX_TYPE && v > FX_REVERB) v = FX_OFF;
	if (p == PAR_FX_DRY_WET && v > 100) v = 100;
	if (isFx(p)) rest[0] = 0;
	apply(p, v < 0 ? 0 : v > 127 ? 127 : v);
}

void tw_engine_copy(void* to, const void* from)
{
	const uintptr_t a = (uintptr_t)from, d = (uintptr_t)to - a;
	uintptr_t* w = (uintptr_t*)to;
	memcpy(to, from, TW_STATE_SIZE);
	/* pointers from the state into itself (parameter table, modulation, effects) must point into the copy;
	   the memory of delay and reverb holds samples only */
	for (size_t i = 0; i < TW_OFF_FX_BUFFER / sizeof *w; i++)
		if (w[i] - a < TW_STATE_SIZE) w[i] += d;
}

void tw_engine_velo_target(void* s, int v, int par)
{
	if (v < 0 || v > 5) return;
	tw_state = (unsigned char*)s;
	modNode_setDestination(&velocityModulators[v], (uint16_t)par);
}

void tw_engine_lfo_target(void* s, int v, int par)
{
	if (v < 0 || v > 5) return;
	tw_state = (unsigned char*)s;
	rest[1] = (rest[1] & ~(1u << v)) | (uint32_t)isFx(par) << v;
	modNode_setDestination(lfoNode(v), (uint16_t)par);
}

void tw_engine_init(void* s)
{
	tw_state = (unsigned char*)s;
	memset(tw_state, 0, TW_STATE_SIZE);
	misc.bpm = 120.f;
	misc.rng = 0x1234567;
	mixer_init();
	parameterArray_init();
	for (int i = 0; i < 6; i++) modNode_init(&velocityModulators[i]);
	initDrumVoice();
	Snare_init();
	HiHat_init();
	Cymbal_init();
	for (int i = 0; i < END_OF_SOUND_PARAMETERS; i++)
	{
		const int p = parameterOrder[i];
		if (tw_engine_param_ok(p)) apply(p, tw_engine_default(p));
	}
	/* the volume and drive smoothers start at 0: let them settle before the first note */
	int16_t silence[TW_BLOCK * 2] __attribute__((aligned(4)));
	for (int i = 0; i < 30; i++) tw_engine_render(s, silence);
}

/* A new note cuts off the one before, which is a jump if that one still sounds. So the old note plays on for 5.8 ms under
   the new one and fades out. The new note itself starts exactly as it does from silence. */
#define tails (*(int16_t(*)[6][TW_TAIL])(tw_state + TW_OFF_tails))
void tw_tail(int v, int16_t* d)
{
	uint32_t left = rest[2 + v];
	if (!left) return;
	const int16_t* t = &tails[v][TW_TAIL - left];
	for (int i = 0; i < TW_BLOCK; i++) d[i] = (int16_t)__SSAT(d[i] + t[i], 16);
	rest[2 + v] = left - TW_BLOCK;
}
/* Solo: the other voices fade out within 5.8 ms, before the effect. They play on silently, so they come back in time. */
#define solo (*(Solo*)(tw_state + TW_OFF_solo))
void tw_engine_silent(void* s, int voices) { tw_state = (unsigned char*)s; solo.want = (uint32_t)voices; }
void tw_voiceEnd(int v, int16_t* d)
{
	const float to = solo.want >> v & 1 ? 1.f : 0.f, step = to ? 1.f / TW_TAIL : -1.f / TW_TAIL;
	float x = solo.down[v];
	tw_tail(v, d);
	if (x == to) { if (to) memset(d, 0, TW_BLOCK * sizeof *d); return; }
	for (int i = 0; i < TW_BLOCK; i++) { x += step; d[i] = (int16_t)lrintf(d[i] * (1.f - x)); }
	solo.down[v] = x < 1.f / 512 ? 0.f : x > 511.f / 512 ? 1.f : x;
}
static void keepTail(int v)
{
	static __thread float fade[TW_TAIL];
	union { DrumVoice drum; SnareVoice snare; CymbalVoice cymbal; HiHatVoice hat; } was;
	void* const voice = v < 3 ? (void*)&voiceArray[v] : v == 3 ? (void*)&snareVoice : v == 4 ? (void*)&cymbalVoice : (void*)&hatVoice;
	const size_t size = v < 3 ? sizeof(DrumVoice) : v == 3 ? sizeof(SnareVoice) : v == 4 ? sizeof(CymbalVoice) : sizeof(HiHatVoice);
	const SlopeEg2* eg = v < 3 ? &voiceArray[v].oscVolEg : v == 3 ? &snareVoice.oscVolEg : v == 4 ? &cymbalVoice.oscVolEg : &hatVoice.oscVolEg;
	int16_t t[TW_TAIL];
	if (tw_ended(eg) && !rest[2 + v]) return;
	if (!fade[0]) for (int i = 0; i < TW_TAIL; i++) { const float c = cosf(1.5707963f * i / TW_TAIL); fade[i] = c * c; }
	const uint32_t rng = misc.rng;
	memcpy(&was, voice, size);
	for (int i = 0; i < TW_TAIL; i += TW_BLOCK)
	{
		if (v < 3) { calcDrumVoiceAsync((uint8_t)v); calcDrumVoiceSyncBlock((uint8_t)v, t + i, TW_BLOCK); }
		else if (v == 3) { Snare_calcAsync(); Snare_calcSyncBlock(t + i, TW_BLOCK); }
		else if (v == 4) { Cymbal_calcAsync(); Cymbal_calcSyncBlock(t + i, TW_BLOCK); }
		else { HiHat_calcAsync(); HiHat_calcSyncBlock(t + i, TW_BLOCK); }
		tw_tail(v, t + i); /* a tail that is still fading goes on */
	}
	memcpy(voice, &was, size);
	misc.rng = rng;
	for (int i = 0; i < TW_TAIL; i++) tails[v][i] = (int16_t)lrintf(t[i] * fade[i]);
	rest[2 + v] = TW_TAIL;
	if (v < 3) voiceArray[v].ampFilterInput = voiceArray[v].lastGain = 0;
	/* the others have no ramp of their own, so their filter must not carry the old note over */
	else if (v == 3) snareVoice.filter.s1 = snareVoice.filter.s2 = 0;
	else if (v == 4) cymbalVoice.filter.s1 = cymbalVoice.filter.s2 = 0;
	else if (v == 5) hatVoice.filter.s1 = hatVoice.filter.s2 = 0;
}
void tw_engine_trigger(void* s, int v, int note, int vel)
{
	tw_state = (unsigned char*)s;
	if (v < 0 || v > 6) return;
	keepTail(v > 5 ? 5 : v);
	if (v < 3) Drum_trigger((uint8_t)v, (uint8_t)vel, (uint8_t)note);
	else if (v == 3) Snare_trigger((uint8_t)vel, (uint8_t)note);
	else if (v == 4) Cymbal_trigger((uint8_t)vel, (uint8_t)note);
	else HiHat_trigger((uint8_t)vel, (uint8_t)(v - 5), (uint8_t)note);
}

void tw_engine_tempo(void* s, float bpm)
{
	tw_state = (unsigned char*)s;
	if (bpm == misc.bpm || !(bpm > 0.f)) return;
	misc.bpm = bpm;
	lfo_recalcSync();
}

void tw_engine_in_mix(void* s, int v, int on)
{
	tw_state = (unsigned char*)s;
	if (v >= 0 && v < 7) tw_notInMix[v] = !on;
}
const int16_t* tw_engine_tap(void* s, int v) { tw_state = (unsigned char*)s; return tw_taps[v]; }

static __thread int16_t busNow[TW_BLOCK * 2];
static __thread const int16_t* busOld;
static __thread float busGain, busStep;
void tw_bus(int16_t* d)
{
	if (busOld)
		for (int i = 0; i < TW_BLOCK * 2; i++) d[i] = (int16_t)lrintf(busOld[i] + (d[i] - busOld[i]) * (busGain + (i / 2) * busStep));
	memcpy(busNow, d, sizeof busNow);
}
void tw_engine_bus(int16_t* d) { memcpy(d, busNow, sizeof busNow); }
void tw_engine_render_from(void* s, int16_t* stereo, const int16_t* old, float g, float step)
{
	busOld = old; busGain = g; busStep = step;
	tw_engine_render(s, stereo);
	busOld = NULL;
}

void tw_engine_render(void* s, int16_t* stereo)
{
	int16_t dac2[TW_BLOCK * 2] __attribute__((aligned(4)));
	tw_state = (unsigned char*)s;
	mixer_calcNextSampleBlock(dac2, stereo);
}
