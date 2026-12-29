/* Dimorph: C interface to the voice engine. SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
enum { TW_BLOCK = 64, TW_VOICES = 7, TW_NUM_SOUND_PARAMS = 247, TW_BASE_NOTE = 60,
	TW_FX_TYPE_PAR = 234, TW_FX_P1_PAR = 238, TW_FX_TYPES = 6, TW_FX_WET_PAR = 236 };
size_t tw_engine_size(void);
void tw_engine_init(void* state);                               /* state: 16-byte aligned; loads the init kit */
void tw_engine_copy(void* to, const void* from);                 /* the copy goes on independently from the same moment */
int tw_engine_param_ok(int par);                                /* sound parameter of a voice */
int tw_engine_is_choice(int par);                                /* chosen from a list: not a continuous value */
int tw_engine_default(int par);                                 /* value in the init kit */
void tw_engine_param(void* state, int par, int value);          /* 0..127, numbers from Parameters.h */
int tw_engine_target(int voice, int target);                    /* parameter number behind a modulation target, 0 = none */
int tw_engine_num_targets(void);
const char* tw_engine_target_name(int target);
void tw_engine_velo_target(void* state, int voice, int par);    /* voice 0..5 */
void tw_engine_lfo_target(void* state, int voice, int par);
void tw_engine_trigger(void* state, int voice, int note, int velocity); /* voice 0..6, 5 = closed hat, 6 = open hat */
void tw_engine_tempo(void* state, float bpm);
void tw_engine_in_mix(void* state, int voice, int on);          /* voice 0..5, 6 = effect */
void tw_engine_silent(void* s, int voices); // bit for each of the 6 voices: turned down because another one is on solo
const int16_t* tw_engine_tap(void* state, int voice);          /* own output of voice 0..5 or of the effect (6) after tw_engine_render */
void tw_engine_render(void* state, int16_t* stereo);            /* TW_BLOCK frames, interleaved */
/* the same, but the input of the effect goes from oldBus to its own: oldBus * (1 - g) + own * g, g grows by step per frame */
void tw_engine_render_from(void* state, int16_t* stereo, const int16_t* oldBus, float g, float step);
void tw_engine_bus(int16_t* data);                              /* input of the effect in the block rendered last by this thread */
#ifdef __cplusplus
}
#endif
