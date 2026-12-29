/*
 * 1PoleLp.h
 *
 *  Created on: 08.04.2012
 *
 * Copyright (C) 2012-2026 Erica Synths
 * SPDX-License-Identifier: GPL-3.0-only
 *
 * MODIFIED for Dimorph, 2026-12-27: see import_lxr.py and CHANGES.md.
 *
 * This file is part of the LXR firmware. It is licensed under the GNU General
 * Public License version 3, with the additional permission and terms in
 * NOTICE.md. See LICENSE and NOTICE.md in the root of the repository.
 */


#ifndef ONE_POLELP_H_
#define ONE_POLELP_H_
//-------------------------------------------------------------
#include "stm32f7xx_hal.h"
//-------------------------------------------------------------
#define CALC_FILTER_FREQ(f) (1-expf(-2.f*M_PI*f/(float)REAL_FS))

typedef struct OnePoleStruct
{
	double r;
	double b;
} OnePoleFilter;
//-------------------------------------------------------------
void initOnePole(OnePoleFilter* filter);
/* changed: inline, it runs once per sample */
static inline float calcOnePole(OnePoleFilter* filter, double input)
{
	filter->b = fmaf(filter->r, input - filter->b, filter->b);
	return filter->b;
}
float calcOnePoleAdaptiveVolume(OnePoleFilter* filter, double input);
void calcOnePoleBlock(OnePoleFilter* filter, int16_t* buf, const uint8_t size);
/* changed: help for silent voices */
#define tw_ended(eg) ((eg)->state == EG_STOPPED || ((eg)->state == EG_D && (eg)->value == 0))
static inline void tw_settle(OnePoleFilter* f, float to, int n)
{
	while(n-- > 0) { const double was = f->b; calcOnePole(f, to); if(f->b == was) return; }
}
static inline void tw_silence(int16_t* buf, int n) { for(int i=0;i<n;i++) buf[i] = 0; }
void calcOnePoleBlockFixedInput(OnePoleFilter* filter, float input,float* output, const uint8_t size);
void setOnePoleCoef(OnePoleFilter* filter,double val);
void setOnePoleValue(OnePoleFilter* filter,double val);
void setOnePoleFreq(OnePoleFilter* filter,double f);

#endif /* ONE_POLELP_H_ */
