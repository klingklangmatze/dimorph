// Drives the real Max object through the stand-in Max kernel from Clonk. SPDX-License-Identifier: GPL-3.0-only
#include "fake_max.hpp"
#include "ext_critical.h"
#include "ext_obex.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <chrono>
#include <filesystem>
#include <fstream>
extern "C" void ext_main(void*);
extern "C" {
__attribute__((visibility("default"))) void critical_new(t_critical* c) { *c = (t_critical)malloc(8); }
__attribute__((visibility("default"))) void critical_enter(t_critical) {}
__attribute__((visibility("default"))) void critical_exit(t_critical) {}
__attribute__((visibility("default"))) void critical_free(t_critical c) { free(c); }
}
static int fails; static void check(bool ok, const char* w, double v = 0) { printf("%s  %s  (%.4g)\n", ok ? "PASS" : "FAIL", w, v); fails += !ok; }
static void* x;
static void msg(const char* s, std::vector<double> a) { std::vector<t_atom> v(a.size()); for (size_t i = 0; i < a.size(); i++) atom_setlong(&v[i], (t_atom_long)a[i]);
    ((void (*)(void*, t_symbol*, long, t_atom*))fakemax::findMethod(s))(x, gensym(s), (long)v.size(), v.data()); }
static void lng(const char* s, long v) { ((void (*)(void*, t_atom_long))fakemax::findMethod(s))(x, v); }
static double play(int blocks) { static double b[16][64]; double *o[16], e = 0; for (int i = 0; i < 16; i++) o[i] = b[i]; double* l = b[0]; auto& s = fakemax::state(); for (int i = 0; i < blocks; i++) { s.perform(s.performObj, nullptr, nullptr, 0, o, 16, 64, 0, nullptr); for (int k = 0; k < 64; k++) e += l[k] * l[k]; } return std::sqrt(e / blocks / 64); }
static double midi(int st, int n, int v) { play(1500); lng("int", st); lng("int", n); lng("int", v); return play(100); }
int main()
{
    ext_main(nullptr); x = fakemax::newObject({}); check(x && fakemax::state().outlets.size() == 17 && fakemax::state().outlets[0]->type.empty(), "object with 16 signal outlets and one for answers");
    fakemax::send(x, "dsp64", {}); 
    typedef void (*Dsp)(void*, t_object*, short*, double, long, long); ((Dsp)fakemax::findMethod("dsp64"))(x, (t_object*)x, nullptr, 48000, 64, 0);
    check(play(100) == 0, "silent");
    int notes[7] = { 36, 41, 45, 38, 39, 42, 46 }; bool ok = true; for (int n : notes) ok = ok && midi(0x90, n, 100) > 0.001; check(ok, "all seven notes sound");
    { double a = midi(0x90, 36, 0), b = midi(0x80, 36, 64), c = midi(0xB0, 36, 64); check(a + b + c < 1e-4, "note off and controllers are silent", a + b + c); }
    msg("map", { 0, 60 }); check(midi(0x90, 36, 100) > 0.01 && midi(0x95, 60, 100) > 0.01, "note map, other octave, any channel");
    msg("p", { 88, 0, 0 }); play(100); check(midi(0x90, 60, 100) < 1e-4, "volume parameter"); msg("p", { 88, 0, 127 });
    lng("voice", 3); lng("keys", 1); check(midi(0x90, 72, 100) > 0.001, "keys mode"); play(1500); msg("hit", {}); check(play(100) > 0.001, "hit"); play(1500); msg("hit", { 5 }); check(play(100) > 0.001, "hit");
    { auto mo = [&](double v) { ((void (*)(void*, double))fakemax::findMethod("morph"))(x, v); }; msg("map", { 3, 38 }); lng("keys", 0); play(1500); msg("p", { 91, 0, 100 }); msg("morphkit", { 88, 0, 0, 0, 0, 0, 0 }); lng("morphon", 1); play(200); const double a = midi(0x90, 38, 100); mo(100); play(200); const double b = midi(0x90, 38, 100); lng("morphon", 0); play(200); const double c = midi(0x90, 38, 100); mo(0); check(a > .001 && b < 1e-4 && c > .001, "morph to a silent kit and back"); lng("keys", 1); }
    ((void (*)(void*, double))fakemax::findMethod("gain"))(x, -70); play(200); check(midi(0x90, 60, 100) < 1e-6, "gain");
    for (int i = -3; i < 300; i++) { msg("p", { (double)i, 60, 500 }); msg("lfotarget", { (double)i, 400 }); msg("lfovoice", { (double)i, (double)i }); msg("velotarget", { (double)i, -5 }); msg("map", { (double)i, 999 }); lng("voice", i); } play(100); check(true, "out-of-range messages do no harm");
    {   // the place for own kits and sounds
        namespace fs = std::filesystem; const fs::path h = fs::temp_directory_path() / "dimorph home"; fs::remove_all(h); setenv("HOME", h.c_str(), 1);
        auto ask = [&] { auto& m = fakemax::state().messages; m.clear(); ((void (*)(void*))fakemax::findMethod("home"))(x); return m.size() == 1 && m[0].sel == "homes" ? m[0].args : std::vector<std::string>(); };
        const std::string own = (h / "Library/Application Support/Dimorph").string(), usual = (h / "Music/Ableton/User Library").string(), moved = (h / "SSD & more/Meine Sounds").string();
        auto cfg = [&](const char* v, const std::string& path, int age) { const fs::path f = h / "Library/Preferences/Ableton" / v; fs::create_directories(f); std::ofstream(f / "Library.cfg") << "<Ableton><ContentLibrary><UserLibrary>\n<LibraryProject>\n<ProjectName Value=\"Meine Sounds\" />\n<ProjectPath Value=\"" << path << "\" />\n</LibraryProject></UserLibrary></ContentLibrary></Ableton>"; fs::last_write_time(f / "Library.cfg", fs::file_time_type::clock::now() - std::chrono::hours(age)); };
        auto a = ask(); check(a.size() == 2 && a[0] == own && a[1] == "Disk:" + own && fs::is_directory(own), "no User Library: a folder of our own");
        fs::remove_all(own); fs::create_directories(usual); a = ask(); check(a.size() == 2 && a[0] == usual && !fs::exists(own), "the usual User Library");
        fs::create_directories(moved); cfg("Live 12.1", (h / "SSD &amp; more/").string(), 5); a = ask(); check(a.size() == 4 && a[0] == moved && a[2] == usual, "a moved User Library from the preferences of Live");
        cfg("Live 12.3", "/not/there/", 1); a = ask(); check(a.size() == 4 && a[0] == moved, "a folder that is gone does not count");
        fs::remove_all(h);
    }
    fakemax::freeObject(x); printf("%s\n", fails ? "FAILED" : "ALL PASSED"); return fails;
}
