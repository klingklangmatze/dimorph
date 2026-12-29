// dimorph2~ : the drum voices of the LXR firmware as a Max/MSP external.
// SPDX-License-Identifier: GPL-3.0-only
//   inlet   : raw MIDI bytes from [midiin] and the messages in docs/MESSAGES.md
//   outlets : stereo mix, then left and right of drum 1, 2, 3, snare, cymbal, hats, effect
#include "ext.h"
#include "ext_obex.h"
#include "ext_itm.h"
#include "ext_critical.h"
#include "ext_path.h"
#include "z_dsp.h"
#include "Synth.hpp"
#include "UserFolders.hpp"
#include <cstring>
#include <new>
#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#endif

using dimorph::Synth;
namespace
{
const char* const kVersion = "0.49";
struct Obj
{
    t_pxobject ob;
    Synth* synth;
    t_critical lock; // serialises the main and the scheduler thread; the audio thread never takes it
    long status, data[2];
    int count;
    int selected, lfoVoice[6], lfoTarget[6], solo, mute;
    void* report;
};
t_class* s_class = nullptr;
struct Guard
{
    Obj* x;
    explicit Guard(Obj* o) : x(o) { critical_enter(x->lock); }
    ~Guard() { critical_exit(x->lock); }
};

void onMidi(Obj* x, long st, long d1, long d2)
{
    if ((st & 0xF0) == 0x90 && d2 > 0) x->synth->noteOn((int)d1, (int)d2);
}
void m_int(Obj* x, t_atom_long b)
{
    Guard g(x);
    b &= 0xFF;
    if (b >= 0xF8) return;
    if (b >= 0x80) { x->status = b < 0xF0 ? (long)b : 0; x->count = 0; return; }
    if (!x->status) return;
    x->data[x->count++] = (long)b;
    const long kind = x->status & 0xF0;
    const int need = (kind == 0xC0 || kind == 0xD0) ? 1 : 2;
    if (x->count >= need) { x->count = 0; onMidi(x, x->status, x->data[0], need > 1 ? x->data[1] : 0); }
}
void m_float(Obj* x, double f) { m_int(x, (t_atom_long)f); }
long arg(long i, long argc, t_atom* a, long def = 0) { return i < argc ? (long)atom_getlong(a + i) : def; }

// p <parameter> <offset> <value>: the engine gets value + offset
void m_p(Obj* x, t_symbol*, long c, t_atom* a)
{
    if (c < 3) return;
    Guard g(x);
    x->synth->param((int)arg(0, c, a), (int)(arg(2, c, a) + arg(1, c, a)));
}
void m_velotarget(Obj* x, t_symbol*, long c, t_atom* a) { if (c >= 2) { Guard g(x); x->synth->veloTarget((int)arg(0, c, a), (int)arg(1, c, a)); } }
void setLfo(Obj* x, long v) { x->synth->lfoTarget((int)v, x->lfoVoice[v], x->lfoTarget[v]); }
void m_lfovoice(Obj* x, t_symbol*, long c, t_atom* a)
{
    const long v = arg(0, c, a, -1);
    if (c < 2 || v < 0 || v > 5) return;
    Guard g(x);
    x->lfoVoice[v] = (int)arg(1, c, a);
    setLfo(x, v);
}
void m_lfotarget(Obj* x, t_symbol*, long c, t_atom* a)
{
    const long v = arg(0, c, a, -1);
    if (c < 2 || v < 0 || v > 5) return;
    Guard g(x);
    x->lfoTarget[v] = (int)arg(1, c, a);
    setLfo(x, v);
}
void m_note(Obj* x, t_symbol*, long c, t_atom* a) { if (c >= 2) { Guard g(x); onMidi(x, 0x90, arg(0, c, a) & 127, arg(1, c, a)); } }
void m_map(Obj* x, t_symbol*, long c, t_atom* a) { if (c >= 2) { Guard g(x); x->synth->noteMap((int)arg(0, c, a), (int)arg(1, c, a)); } }
void m_voice(Obj* x, t_atom_long v) { if (v >= 0 && v < TW_VOICES) { Guard g(x); x->selected = (int)v; x->synth->selectVoice((int)v); } }
void m_keys(Obj* x, t_atom_long on) { Guard g(x); x->synth->keysMode(on != 0); }
void m_fx(Obj* x, t_symbol*, long c, t_atom* a) { if (c >= 3) { Guard g(x); x->synth->fx((int)arg(0, c, a), (int)arg(1, c, a), (int)arg(2, c, a)); } }
void m_inmix(Obj* x, t_symbol*, long c, t_atom* a) { if (c >= 2) { Guard g(x); x->synth->inMix((int)arg(0, c, a), arg(1, c, a) != 0); } }
void m_morph(Obj* x, double percent) { Guard g(x); x->synth->morph(percent / 100); }
// morphkit <first slot> <values...>, in several parts, then morphon 1; morphon 0: no second kit
void m_morphkit(Obj* x, t_symbol*, long c, t_atom* a) { Guard g(x); for (long i = 1; i < c; i++) x->synth->morphKit((int)(arg(0, c, a) + i - 1), (int)arg(i, c, a)); }
void m_morphon(Obj* x, t_atom_long on) { Guard g(x); x->synth->morphOn(on != 0); }
// hold 1, a whole kit of values, hold 0: they arrive at once
void m_hold(Obj* x, t_atom_long on) { Guard g(x); x->synth->hold(on != 0); }
// solo <voice 0-6> <0/1>, mute <voice 0-6> <0/1>
int flip(int mask, long c, t_atom* a) { const int v = (int)arg(0, c, a); return v < 0 || v >= TW_VOICES ? mask : arg(1, c, a) ? mask | 1 << v : mask & ~(1 << v); }
void m_solo(Obj* x, t_symbol*, long c, t_atom* a) { Guard g(x); x->synth->soloVoices(x->solo = flip(x->solo, c, a)); }
void m_mute(Obj* x, t_symbol*, long c, t_atom* a) { Guard g(x); x->synth->muteVoices(x->mute = flip(x->mute, c, a)); }
void answer(Obj* x, const char* what, const double* r)
{
    t_atom a[6];
    for (int i = 0; i < 6; i++) atom_setfloat(a + i, r[i]);
    outlet_anything(x->report, gensym(what), 6, a);
}
// loud <0 = sound A, 1 = sound B>: answers loudness and six numbers, each voice struck once
void m_loud(Obj* x, t_atom_long b)
{
    double r[6];
    { Guard g(x); x->synth->loudness(b != 0, r); }
    answer(x, "loudness", r);
}
// answers at the last outlet: weigh and six numbers, how loud each voice is now against the sound that a store would keep
void m_weigh(Obj* x)
{
    double r[6];
    { Guard g(x); x->synth->weigh(r); }
    answer(x, "weigh", r);
}
// answers homes and the folders for own kits and sounds, best place first, each as the system and as Max writes it
void m_home(Obj* x)
{
    std::vector<t_atom> a;
    auto add = [&](const char* s) { t_atom one; atom_setsym(&one, gensym(s)); a.push_back(one); };
    try
    {
        for (const std::string& f : dimorph::userFolders())
        {
            char in[MAX_PATH_CHARS], out[MAX_PATH_CHARS] = "";
            if (f.size() >= sizeof in) continue;
            strcpy(in, f.c_str());
            add(in);
            if (!path_nameconform(in, out, PATH_STYLE_MAX, PATH_TYPE_BOOT) && *out && strcmp(in, out)) add(out);
        }
    }
    catch (...) { }
    outlet_anything(x->report, gensym("homes"), (short)a.size(), a.data());
}
void m_hit(Obj* x, t_symbol*, long c, t_atom* a) { Guard g(x); x->synth->trigger((int)arg(0, c, a, x->selected), TW_BASE_NOTE, 110); }
void m_gain(Obj* x, double db) { x->synth->gainDb(db); }
void m_version(Obj* x) { object_post((t_object*)x, "dimorph2~ %s", kVersion); }

void perform(Obj* x, t_object*, double**, long, double** outs, long, long n, long, void*)
{
    if (t_itm* itm = (t_itm*)itm_getglobal()) x->synth->tempo(itm_gettempo(itm));
    x->synth->process(outs, n);
}
void dsp64(Obj* x, t_object* dsp, short*, double sr, long, long)
{
    { Guard g(x); x->synth->configure(sr); }
    object_method(dsp, gensym("dsp_add64"), x, perform, 0, nullptr);
}
void assist(Obj*, void*, long m, long a, char* s)
{
    snprintf(s, 128, "%s", m == ASSIST_INLET ? "MIDI bytes and messages" : a < 2 ? "(signal) mix" : a < 14 ? "(signal) single voice" : a < 16 ? "(signal) effect" : "answers to weigh, loud and home");
}
void destroy(Obj* x)
{
    dsp_free((t_pxobject*)x);
    delete x->synth;
    if (x->lock) critical_free(x->lock);
}
void* create(t_symbol*, long, t_atom*)
{
    Obj* x = (Obj*)object_alloc(s_class);
    if (!x) return nullptr;
    x->synth = nullptr;
    x->lock = nullptr;
    x->status = 0;
    x->count = x->selected = x->solo = x->mute = 0;
    for (int i = 0; i < 6; i++) { x->lfoVoice[i] = i; x->lfoTarget[i] = 0; }
    dsp_setup((t_pxobject*)x, 0);
    critical_new(&x->lock);
    x->report = outlet_new((t_object*)x, nullptr); // Max makes the outlets from right to left
    for (int i = 0; i < Synth::kOutputs; i++) outlet_new((t_object*)x, "signal");
    x->ob.z_misc |= Z_NO_INPLACE;
    x->synth = new Synth();
    return x;
}
} // namespace

#ifdef _WIN32
// MaxAudio.lib exports a "DllMain" of its own; without this one the linker would take that as our entry point
extern "C" BOOL WINAPI DllMain(HINSTANCE, DWORD, LPVOID) { return TRUE; }
#endif

extern "C" C74_EXPORT void ext_main(void*)
{
    t_class* c = class_new("dimorph2~", (method)create, (method)destroy, sizeof(Obj), 0L, A_GIMME, 0);
    class_addmethod(c, (method)dsp64, "dsp64", A_CANT, 0);
    class_addmethod(c, (method)assist, "assist", A_CANT, 0);
    class_addmethod(c, (method)m_int, "int", A_LONG, 0);
    class_addmethod(c, (method)m_float, "float", A_FLOAT, 0);
    class_addmethod(c, (method)m_p, "p", A_GIMME, 0);
    class_addmethod(c, (method)m_velotarget, "velotarget", A_GIMME, 0);
    class_addmethod(c, (method)m_lfovoice, "lfovoice", A_GIMME, 0);
    class_addmethod(c, (method)m_lfotarget, "lfotarget", A_GIMME, 0);
    class_addmethod(c, (method)m_note, "note", A_GIMME, 0);
    class_addmethod(c, (method)m_fx, "fx", A_GIMME, 0);
    class_addmethod(c, (method)m_map, "map", A_GIMME, 0);
    class_addmethod(c, (method)m_voice, "voice", A_LONG, 0);
    class_addmethod(c, (method)m_keys, "keys", A_LONG, 0);
    class_addmethod(c, (method)m_inmix, "inmix", A_GIMME, 0);
    class_addmethod(c, (method)m_morph, "morph", A_FLOAT, 0);
    class_addmethod(c, (method)m_morphkit, "morphkit", A_GIMME, 0);
    class_addmethod(c, (method)m_morphon, "morphon", A_LONG, 0);
    class_addmethod(c, (method)m_hold, "hold", A_LONG, 0);
    class_addmethod(c, (method)m_hit, "hit", A_GIMME, 0);
    class_addmethod(c, (method)m_solo, "solo", A_GIMME, 0);
    class_addmethod(c, (method)m_mute, "mute", A_GIMME, 0);
    class_addmethod(c, (method)m_weigh, "weigh", 0);
    class_addmethod(c, (method)m_home, "home", 0);
    class_addmethod(c, (method)m_loud, "loud", A_LONG, 0);
    class_addmethod(c, (method)m_gain, "gain", A_FLOAT, 0);
    class_addmethod(c, (method)m_version, "version", 0);
    class_dspinit(c);
    class_register(CLASS_BOX, c);
    s_class = c;
}
