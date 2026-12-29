#pragma once
/* Dimorph: stands in for the STM32 HAL and the few Cortex-M7 instructions the engine uses.
   SPDX-License-Identifier: GPL-3.0-only */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <math.h>
typedef struct { volatile uint32_t IDR, ODR, BSRR; } GPIO_TypeDef;
typedef struct { int d; } RNG_HandleTypeDef;
typedef RNG_HandleTypeDef UART_HandleTypeDef, TIM_HandleTypeDef, I2S_HandleTypeDef, ADC_HandleTypeDef, DMA_HandleTypeDef, SPI_HandleTypeDef, SD_HandleTypeDef, I2C_HandleTypeDef;
typedef enum { GPIO_PIN_RESET=0, GPIO_PIN_SET } GPIO_PinState;
typedef enum { HAL_OK=0 } HAL_StatusTypeDef;
extern GPIO_TypeDef host_gpio;
#define GPIOA (&host_gpio)
#define GPIOB (&host_gpio)
#define GPIOC (&host_gpio)
#define GPIOD (&host_gpio)
#define GPIOE (&host_gpio)
#define GPIO_PIN_0 1u
#define GPIO_PIN_1 2u
#define GPIO_PIN_2 4u
#define GPIO_PIN_3 8u
#define GPIO_PIN_4 16u
#define GPIO_PIN_5 32u
#define GPIO_PIN_6 64u
#define GPIO_PIN_7 128u
#define I2S_AUDIOFREQ_44K 44100u
#define __IO volatile
#if !defined(__aarch64__)
#endif
#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif
uint32_t HAL_RNG_GetRandomNumber(RNG_HandleTypeDef*);
static inline int32_t sat16_(int32_t x){ return x>32767?32767:(x<-32768?-32768:x); }
#define __SSAT(x,n) ((int32_t)((x)>((1<<((n)-1))-1)?((1<<((n)-1))-1):((x)<-(1<<((n)-1))?-(1<<((n)-1)):(x))))
static inline uint32_t __QADD16(uint32_t a,uint32_t b){
  return ((uint32_t)sat16_((int16_t)a+(int16_t)b)&0xFFFFu) | ((uint32_t)sat16_((int16_t)(a>>16)+(int16_t)(b>>16))<<16); }
#define __PKHBT(a,b,s) ((((uint32_t)(a))&0xFFFFu)|((((uint32_t)(b))<<(s))&0xFFFF0000u))

#define __STATIC_INLINE static inline
typedef struct { volatile uint32_t CYCCNT; } DWT_T_; extern DWT_T_ host_dwt;
#define DWT (&host_dwt)
static inline uint32_t HAL_RCC_GetHCLKFreq(void){ return 216000000u; }
typedef union { struct { uint32_t r:28,V:1,C:1,Z:1,N:1; } b; uint32_t w; } APSR_Type;
static inline uint32_t __get_APSR(void){ return 0; } /* only used by dead calcNoise() */

#define __CLZ(x) ((x)?__builtin_clz(x):32)
static inline uint32_t __QSUB16(uint32_t a,uint32_t b){
  return ((uint32_t)sat16_((int16_t)a-(int16_t)b)&0xFFFFu) | ((uint32_t)sat16_((int16_t)(a>>16)-(int16_t)(b>>16))<<16); }
