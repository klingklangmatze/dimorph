/* included before every engine file: small functions that the original calls once per sample, for computers without the
   instructions of the STM32 (and of Apple Silicon). SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#ifndef TW_FILTER_EVEN
#define TW_FILTER_EVEN 1 // 0: a filter makes the sound quieter, as in the firmware (for comparisons)
#endif
#include <math.h>
#include <stdint.h>
#include <string.h>
#if defined(__aarch64__)
#define TW_H2F(x) ((float)(x))
#define TW_F2H(x) ((__fp16)(x))
#else
/* half floats of delay and reverb, exactly like the conversion of the compiler library */
#define __fp16 uint16_t
static inline float TW_H2F(uint16_t h)
{
	union { uint32_t u; float f; } o = { (uint32_t)(h & 0x7fff) << 13 }, magic = { 113u << 23 };
	const uint32_t e = o.u & (0x7c00u << 13);
	o.u += (127u - 15) << 23;
	if (e == (0x7c00u << 13)) o.u += (128u - 16) << 23;
	else if (!e) { o.u += 1u << 23; o.f -= magic.f; }
	o.u |= (uint32_t)(h & 0x8000) << 16;
	return o.f;
}
static inline uint16_t TW_F2H(float x)
{
	union { float f; uint32_t u; } f = { x }, m = { 0.5f };
	const uint32_t sign = f.u & 0x80000000u;
	uint32_t o;
	f.u ^= sign;
	if (f.u >= (127u + 16) << 23) o = f.u > 0x7f800000u ? 0x7e00 : 0x7c00;
	else if (f.u < 113u << 23) { f.f += m.f; o = f.u - m.u; }
	else { const uint32_t odd = (f.u >> 13) & 1; o = (f.u + ((uint32_t)(15 - 127) << 23) + 0xfff + odd) >> 13; }
	return (uint16_t)(o | (sign >> 16));
}
/* one rounding in double precision instead of a slow library call */
static inline float tw_fmaf(float a, float b, float c) { return (float)((double)a * b + c); }
static inline double tw_fma(double a, double b, double c) { return a * b + c; }
#define fmaf tw_fmaf
#define fma tw_fma
#endif
