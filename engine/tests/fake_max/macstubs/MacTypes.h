// TYPE-CHECK STUB ONLY (Linux). Never shipped; the Mac build uses the real SDK header.
#pragma once
#define __MACTYPES__
#include <stdint.h>
typedef uint8_t UInt8; typedef int8_t SInt8; typedef uint16_t UInt16; typedef int16_t SInt16;
typedef uint32_t UInt32; typedef int32_t SInt32; typedef uint64_t UInt64; typedef int64_t SInt64;
typedef unsigned char Boolean; typedef int16_t OSErr; typedef int32_t OSStatus; typedef uint32_t FourCharCode;
typedef FourCharCode OSType; typedef unsigned char Str255[256]; typedef unsigned char* StringPtr;
typedef char* Ptr; typedef Ptr* Handle; typedef float Float32; typedef double Float64; typedef long Size;
