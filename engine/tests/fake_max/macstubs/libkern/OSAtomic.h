#pragma once
// TYPE-CHECK STUB ONLY
#include <stdint.h>
static inline int32_t OSAtomicIncrement32(volatile int32_t* p){return __sync_add_and_fetch(p,1);}
static inline int32_t OSAtomicDecrement32(volatile int32_t* p){return __sync_sub_and_fetch(p,1);}
static inline int32_t OSAtomicIncrement32Barrier(volatile int32_t* p){return __sync_add_and_fetch(p,1);}
static inline int32_t OSAtomicDecrement32Barrier(volatile int32_t* p){return __sync_sub_and_fetch(p,1);}
static inline int32_t OSAtomicAdd32(int32_t v, volatile int32_t* p){return __sync_add_and_fetch(p,v);}
static inline int32_t OSAtomicAdd32Barrier(int32_t v, volatile int32_t* p){return __sync_add_and_fetch(p,v);}
static inline bool OSAtomicCompareAndSwap32Barrier(int32_t o,int32_t n,volatile int32_t* p){return __sync_bool_compare_and_swap(p,o,n);}
static inline bool OSAtomicCompareAndSwapPtrBarrier(void* o,void* n,void* volatile* p){return __sync_bool_compare_and_swap(p,o,n);}
