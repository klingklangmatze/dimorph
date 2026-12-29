// Minimal stand-in for the parts of the Max/MSP kernel API that percsynth~ uses, so that the real
// wrapper source (source/max/percsynth_max.cpp) can be compiled and driven on Linux.
// The prototypes come from the Max SDK headers themselves (any signature mismatch fails to compile).
// This is NOT Max: it has no scheduler, patcher or DSP chain. tests/test_max_wrapper.cpp plays the
// role of Max (creates objects, calls dsp64 and perform, fires the poll clock, sends messages).
#include "ext.h"
#include "ext_obex.h"
#include "ext_itm.h"
#include "z_dsp.h"

#include "fake_max.hpp"

#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <string>

namespace fakemax
{
State& state()
{
    static State s;
    return s;
}
} // namespace fakemax

using fakemax::state;

namespace
{
struct FakeClass
{
    std::string name;
    method mnew = nullptr, mfree = nullptr;
    long size = 0;
    std::map<std::string, method> methods;
    std::map<std::string, long> attrOffsets;
};
struct FakeAttr
{
    std::string name;
    long offset;
};
std::map<std::string, t_symbol*>& symtab()
{
    static std::map<std::string, t_symbol*> m;
    return m;
}
} // namespace

extern "C" {

t_symbol* gensym(C74_CONST char* s)
{
    auto& m = symtab();
    auto it = m.find(s);
    if (it != m.end())
        return it->second;
    t_symbol* sym = new t_symbol{};
    sym->s_name = strdup(s);
    m[s] = sym;
    return sym;
}
t_symbol* gensym_tr(const char* s) { return gensym(s); }

t_class* class_new(C74_CONST char* name, C74_CONST method mnew, C74_CONST method mfree, long size, C74_CONST method, short, ...)
{
    auto* c = new FakeClass;
    c->name = name;
    c->mnew = mnew;
    c->mfree = mfree;
    c->size = size;
    state().cls = c;
    return (t_class*)c;
}
t_max_err class_addmethod(t_class* c, C74_CONST method m, C74_CONST char* name, ...)
{
    ((FakeClass*)c)->methods[name] = m;
    return MAX_ERR_NONE;
}
t_max_err class_register(t_symbol*, t_class*) { return MAX_ERR_NONE; }
void class_dspinit(t_class*) {}
t_object* attr_offset_new(C74_CONST char* name, C74_CONST t_symbol*, long, C74_CONST method, C74_CONST method, long offset)
{
    return (t_object*)new FakeAttr{ name, offset };
}
t_max_err class_addattr(t_class* c, t_object* attr)
{
    auto* a = (FakeAttr*)attr;
    ((FakeClass*)c)->attrOffsets[a->name] = a->offset;
    return MAX_ERR_NONE;
}
t_max_err class_attr_addattr_format(t_class*, C74_CONST char*, C74_CONST char*, C74_CONST t_symbol*, long, C74_CONST char*, ...)
{
    return MAX_ERR_NONE;
}
void* object_alloc(t_class* c)
{
    return std::calloc(1, (size_t)((FakeClass*)c)->size);
}
long attr_args_offset(short ac, t_atom* av)
{
    for (short i = 0; i < ac; i++)
        if (av[i].a_type == A_SYM && av[i].a_w.w_sym->s_name[0] == '@')
            return i;
    return ac;
}
void attr_args_process(void* x, short ac, t_atom* av)
{
    auto* c = (FakeClass*)state().cls;
    for (short i = 0; i < ac; i++)
        if (av[i].a_type == A_SYM && av[i].a_w.w_sym->s_name[0] == '@' && i + 1 < ac && av[i + 1].a_type == A_SYM)
        {
            auto it = c->attrOffsets.find(av[i].a_w.w_sym->s_name + 1);
            if (it != c->attrOffsets.end())
                *(t_symbol**)((char*)x + it->second) = av[i + 1].a_w.w_sym;
        }
}

void z_dsp_setup(t_pxobject*, long n) { state().signalInlets = (int)n; }
void z_dsp_free(t_pxobject*) {}

void* outlet_new(void* x, C74_CONST char* type)
{
    auto* o = new fakemax::Outlet{ x, type ? type : "", (int)state().outlets.size() };
    state().outlets.push_back(o);
    return o;
}
void* outlet_anything(t_outlet* o, t_symbol* s, short ac, t_atom* av)
{
    fakemax::Msg m;
    m.outlet = (fakemax::Outlet*)o;
    m.sel = s->s_name;
    for (short i = 0; i < ac; i++)
    {
        char b[64];
        switch (av[i].a_type)
        {
            case A_LONG: std::snprintf(b, sizeof b, "%ld", (long)av[i].a_w.w_long); m.args.push_back(b); break;
            case A_FLOAT: std::snprintf(b, sizeof b, "%g", (double)av[i].a_w.w_float); m.args.push_back(b); break;
            case A_SYM: m.args.push_back(av[i].a_w.w_sym->s_name); break;
            default: m.args.push_back("?");
        }
    }
    state().messages.push_back(m);
    return nullptr;
}

t_clock* clock_new(void* obj, method fn)
{
    auto* c = new fakemax::Clock{ obj, fn, false };
    state().clocks.push_back(c);
    return (t_clock*)c;
}
void clock_fdelay(t_clock* c, double) { ((fakemax::Clock*)c)->armed = true; }
void clock_unset(t_clock* c) { ((fakemax::Clock*)c)->armed = false; }
t_max_err object_free(void* x)
{
    for (auto*& c : state().clocks)
        if ((void*)c == x)
        {
            c->armed = false;
            c->dead = true;
        }
    return MAX_ERR_NONE;
}
void quittask_install(method m, void* a)
{
    state().quitTask = m;
    state().quitArg = a;
}

void* itm_getglobal(void) { return state().itmValid ? (void*)&state() : nullptr; }
long itm_getstate(t_itm*) { return state().itmPlaying ? 1 : 0; }
double itm_getticks(t_itm*) { return state().itmTicks; }
double itm_gettempo(t_itm*) { return state().itmTempo; }

void* object_method_imp(void* x, void* sym, void* p1, void* p2, void*, void*, void*, void*, void*, void*)
{
    if (std::string(((t_symbol*)sym)->s_name) == "dsp_add64")
    {
        state().performObj = p1;
        state().perform = (fakemax::Perform64)p2;
    }
    (void)x;
    return nullptr;
}

static void logv(const char* kind, const char* fmt, va_list ap)
{
    char b[1024];
    std::vsnprintf(b, sizeof b, fmt, ap);
    state().console.push_back(std::string(kind) + ": " + b);
    std::fprintf(stderr, "[max %s] %s\n", kind, b);
}
short path_nameconform(C74_CONST char* s, char* d, long, long) { strcpy(d, "Disk:"); strcat(d, s); return 0; }
void object_post(t_object*, C74_CONST char* s, ...) { va_list ap; va_start(ap, s); logv("post", s, ap); va_end(ap); }
void object_error(t_object*, C74_CONST char* s, ...) { va_list ap; va_start(ap, s); logv("error", s, ap); va_end(ap); }
void object_warn(t_object*, C74_CONST char* s, ...) { va_list ap; va_start(ap, s); logv("warn", s, ap); va_end(ap); }

t_atom_long atom_getlong(C74_CONST t_atom* a)
{
    return a->a_type == A_LONG ? a->a_w.w_long : (a->a_type == A_FLOAT ? (t_atom_long)a->a_w.w_float : 0);
}
t_atom_float atom_getfloat(C74_CONST t_atom* a)
{
    return a->a_type == A_FLOAT ? a->a_w.w_float : (a->a_type == A_LONG ? (t_atom_float)a->a_w.w_long : 0);
}
t_symbol* atom_getsym(C74_CONST t_atom* a) { return a->a_type == A_SYM ? a->a_w.w_sym : gensym(""); }
long atom_gettype(C74_CONST t_atom* a) { return a->a_type; }
t_max_err atom_setlong(t_atom* a, t_atom_long b) { a->a_type = A_LONG; a->a_w.w_long = b; return MAX_ERR_NONE; }
t_max_err atom_setfloat(t_atom* a, double b) { a->a_type = A_FLOAT; a->a_w.w_float = b; return MAX_ERR_NONE; }
t_max_err atom_setsym(t_atom* a, t_symbol* b) { a->a_type = A_SYM; a->a_w.w_sym = (t_symbol*)b; return MAX_ERR_NONE; }

} // extern "C"

namespace fakemax
{
void* newObject(const std::vector<t_atom>& args)
{
    auto* c = (FakeClass*)state().cls;
    using NewFn = void* (*)(t_symbol*, long, t_atom*);
    return ((NewFn)c->mnew)(gensym(c->name.c_str()), (long)args.size(), (t_atom*)args.data());
}
void freeObject(void* x)
{
    auto* c = (FakeClass*)state().cls;
    ((void (*)(void*))c->mfree)(x);
    std::free(x);
}
method findMethod(const std::string& name)
{
    auto* c = (FakeClass*)state().cls;
    auto it = c->methods.find(name);
    return it == c->methods.end() ? nullptr : it->second;
}
void send(void* x, const std::string& sel, const std::vector<t_atom>& args)
{
    using Gimme = void (*)(void*, t_symbol*, long, t_atom*);
    using NoArg = void (*)(void*);
    if (sel == "claim" || sel == "release")
    {
        ((NoArg)findMethod(sel))(x);
        return;
    }
    method m = findMethod(sel);
    if (!m)
        m = findMethod("anything");
    ((Gimme)m)(x, gensym(sel.c_str()), (long)args.size(), (t_atom*)args.data());
}
void tickClocks()
{
    for (auto* c : state().clocks)
        if (c->armed && !c->dead)
        {
            c->armed = false;
            ((void (*)(void*))c->fn)(c->obj);
        }
}
} // namespace fakemax

// ---- minimal Jitter matrix (found by the wrapper through dlsym, like in Max) ----------------------
namespace fakemax
{
struct FakeMatrix
{
    long size = 0;
    t_symbol* type = nullptr;
    long flags = 0, dimcount = 2, dim[32]{}, dimstride[32]{}, planecount = 4;
    std::vector<uint8_t> data;
    long locked = 0;
};
std::map<std::string, FakeMatrix*>& matrices()
{
    static std::map<std::string, FakeMatrix*> m;
    return m;
}
void* newMatrix(const std::string& name, int w, int h)
{
    auto* m = new FakeMatrix;
    m->type = gensym("char");
    m->dim[0] = w;
    m->dim[1] = h;
    m->dimstride[0] = 4;
    m->dimstride[1] = 4L * w;
    m->data.assign((size_t)w * h * 4, 0);
    matrices()[name] = m;
    return m;
}
const std::vector<uint8_t>& matrixData(void* m, int& w, int& h)
{
    auto* f = (FakeMatrix*)m;
    w = (int)f->dim[0];
    h = (int)f->dim[1];
    return f->data;
}
} // namespace fakemax

extern "C" __attribute__((visibility("default"))) void* jit_object_findregistered(t_symbol* s)
{
    auto& m = fakemax::matrices();
    auto it = m.find(s->s_name);
    return it == m.end() ? nullptr : it->second;
}

extern "C" __attribute__((visibility("default"))) void* jit_object_method(void* x, t_symbol* s, ...)
{
    auto* m = (fakemax::FakeMatrix*)x;
    va_list ap;
    va_start(ap, s);
    void* a = va_arg(ap, void*);
    va_end(ap);
    const std::string k = s->s_name;
    // the info struct starts with the same fields as FakeMatrix (size, type, flags, dimcount, dim, dimstride, planecount)
    struct Info
    {
        long size;
        t_symbol* type;
        long flags, dimcount, dim[32], dimstride[32], planecount;
    };
    if (k == "getinfo")
    {
        auto* i = (Info*)a;
        i->size = (long)m->data.size();
        i->type = m->type;
        i->flags = 0;
        i->dimcount = m->dimcount;
        std::memcpy(i->dim, m->dim, sizeof m->dim);
        std::memcpy(i->dimstride, m->dimstride, sizeof m->dimstride);
        i->planecount = m->planecount;
    }
    else if (k == "setinfo")
    {
        auto* i = (Info*)a;
        m->type = i->type;
        m->planecount = i->planecount;
        m->dim[0] = i->dim[0];
        m->dim[1] = i->dim[1];
        m->dimstride[0] = m->planecount;
        m->dimstride[1] = m->planecount * m->dim[0];
        m->data.assign((size_t)m->dimstride[1] * m->dim[1], 0);
    }
    else if (k == "lock")
    {
        const long prev = m->locked;
        m->locked = (long)a;
        return (void*)prev;
    }
    else if (k == "getdata")
        *(uint8_t**)a = m->data.data();
    return nullptr;
}
