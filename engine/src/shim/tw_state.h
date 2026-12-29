/* Dimorph: per-instance state of the voice engine. SPDX-License-Identifier: GPL-3.0-only */
#pragma once
/* All former globals of the engine live in one block; tw_state points to the block of the instance that the
   current thread is calculating. Offsets are generous and checked in tw_engine.c. */
extern __thread unsigned char* tw_state;
enum {
	TW_OFF_voiceArray = 0,
	TW_OFF_snareVoice = 4096,
	TW_OFF_cymbalVoice = 5120,
	TW_OFF_hatVoice = 6144,
	TW_OFF_velocityModulators = 7168,
	TW_OFF_parameterArray = 7424,
	TW_OFF_mixer_audioRouting = 11776,
	TW_OFF_mixer_decimation_rate = 11792,
	TW_OFF_mixer_decimation_cnt = 11824,
	TW_OFF_mixer_voice_samples = 11856,
	TW_OFF_fxBus = 12032,
	TW_OFF_midiParser_originalCcValues = 14848,
	TW_OFF_activeParameters = 15104,
	TW_OFF_misc = 15616, /* tempo, random generator */
	TW_OFF_notInMix = 15656, /* 7 bytes */
	TW_OFF_taps = 15680, /* 6 voices and the effect x 64 stereo frames */
	TW_OFF_rest = 17472, /* 8 x 32 bits: silent blocks of the effect; what moves the parameters of the effect; rest of the fading note of 6 voices */
	TW_OFF_tails = 17536, /* 6 voices x 256 samples */
	TW_OFF_solo = 20608, /* how far each of the 6 voices is turned down, and which ones should be */
	TW_OFF_FX_BUFFER = 20672,
	TW_STATE_SIZE = 20672 + 65536
};
#define tw_notInMix (*(uint8_t(*)[7])(tw_state + TW_OFF_notInMix))
#define tw_taps (*(int16_t(*)[7][128])(tw_state + TW_OFF_taps))
