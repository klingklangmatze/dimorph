// Sends the initial value of every control of the packed device to the real Max object: must equal a fresh engine,
// and every sound parameter must be reachable. SPDX-License-Identifier: GPL-3.0-only
#include "fake_max.hpp"
#include "ext_critical.h"
#include "ext_obex.h"
#include "Synth.hpp"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <set>
#include <sstream>
#include <iostream>
extern "C" void ext_main(void*);
extern "C" {
__attribute__((visibility("default"))) void critical_new(t_critical* c) { *c = (t_critical)malloc(8); }
__attribute__((visibility("default"))) void critical_enter(t_critical) {}
__attribute__((visibility("default"))) void critical_exit(t_critical) {}
__attribute__((visibility("default"))) void critical_free(t_critical c) { free(c); }
}
int main()
{
    ext_main(nullptr); void* x = fakemax::newObject({}); int fails = 0, n = 0; std::set<int> seen;
    typedef void (*Dsp)(void*, t_object*, short*, double, long, long); ((Dsp)fakemax::findMethod("dsp64"))(x, (t_object*)x, nullptr, 44100, 64, 0);
    for (std::string l; std::getline(std::cin, l); n++) {
        std::string cmd, rest = l.substr(0, l.find('#')); std::istringstream s(rest); s >> cmd; std::vector<t_atom> a; double d;
        while (s >> d) { t_atom t; atom_setlong(&t, (t_atom_long)d); a.push_back(t); }
        auto f = fakemax::findMethod(cmd); if (!f) { printf("FAIL  unknown message: %s\n", l.c_str()); fails++; continue; }
        if (cmd == "p") { int p = (int)atom_getlong(&a[0]); if (!tw_engine_param_ok(p) || !seen.insert(p).second) { printf("FAIL  parameter %d wrong or used twice: %s\n", p, l.c_str()); fails++; }
            long lo, hi, off = atom_getlong(&a[1]); std::string r = l.substr(l.find('#')); double L, H; size_t k = r.rfind(' '); H = atof(r.c_str() + k); L = atof(r.c_str() + r.rfind(' ', k - 1)); lo = (long)L + off; hi = (long)H + off; if (lo != 0 || hi > 127) { printf("FAIL  range %ld..%ld: %s\n", lo, hi, l.c_str()); fails++; } }
        if (cmd == "gain" || cmd == "morph") ((void (*)(void*, double))f)(x, d); else if (cmd == "voice" || cmd == "keys") ((void (*)(void*, t_atom_long))f)(x, atom_getlong(&a[0]));
        else ((void (*)(void*, t_symbol*, long, t_atom*))f)(x, gensym(cmd.c_str()), (long)a.size(), a.data());
    }
    for (int p = 0; p < 256; p++) if (tw_engine_param_ok(p) && !seen.count(p) && (p < TW_FX_P1_PAR || p > TW_FX_P1_PAR + 3) && p != 114 /* one decimation for all voices, has no page */) { printf("FAIL  parameter %d has no control\n", p); fails++; }
    dimorph::Synth ref; ref.configure(44100); ref.gainDb(-6); double worst = 0; auto& st = fakemax::state();
    static double b[16][64]; double *l = b[0], *r = b[1], L[64], R[64], *o[16]; for (int i = 0; i < 16; i++) o[i] = b[i];
    for (int i = 0; i < 4000; i++) {
        if (i > 500 && i % 100 == 0) { int note[7] = { 36, 41, 45, 38, 39, 42, 46 }; int k = note[i / 100 % 7]; for (int b : { 0x90, k, 100 }) ((void (*)(void*, t_atom_long))fakemax::findMethod("int"))(x, b); ref.noteOn(k, 100); }
        ref.tempo(120); st.perform(st.performObj, nullptr, nullptr, 0, o, 16, 64, 0, nullptr); ref.process(L, R, 64);
        if (i > 500) for (int j = 0; j < 64; j++) worst = std::fmax(worst, std::fmax(std::fabs(l[j] - L[j]), std::fabs(r[j] - R[j])));
    }
    printf("%s  %d controls sent; difference to a fresh engine %.2g\n", worst < 1e-3 && !fails ? "PASS" : "FAIL", n, worst); return fails || worst >= 1e-3;
}
