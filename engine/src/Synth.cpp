// SPDX-License-Identifier: GPL-3.0-only
#include "Synth.hpp"
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <new>
#if defined(__SSE2__)
#include <immintrin.h>
#endif

namespace dimorph
{
namespace
{
// flush denormals to zero like the hardware does (FPSCR.FZ), restore the host's setting afterwards
struct FlushDenormals
{
#if defined(__aarch64__)
    uint64_t old;
    FlushDenormals() { __asm__ volatile("mrs %0, fpcr" : "=r"(old)); uint64_t v = old | (1ull << 24); __asm__ volatile("msr fpcr, %0" : : "r"(v)); }
    ~FlushDenormals() { __asm__ volatile("msr fpcr, %0" : : "r"(old)); }
#elif defined(__SSE2__)
    unsigned old;
    FlushDenormals() : old(_mm_getcsr()) { _mm_setcsr(old | 0x8040); }
    ~FlushDenormals() { _mm_setcsr(old); }
#endif
};
// Off; Distortion: drive, color, tone, volume; Ringmod: frequency; Compressor: attack, release, threshold, gain;
// Delay: time, range, tone, feedback; Reverb: predelay, decay, tone, reflections
const int kFx[TW_FX_TYPES][4] = { { 0, 0, 0, 0 }, { 40, 0, 90, 90 }, { 30, 0, 0, 0 }, { 10, 40, 100, 40 }, { 80, 110, 100, 60 }, { 30, 90, 70, 60 } };
const int kDefaultMap[TW_VOICES] = { 36, 41, 45, 38, 39, 42, 46 };
} // namespace

Synth::Synth()
{
    for (Layer& l : layer)
    {
        l.state = ::operator new(tw_engine_size(), std::align_val_t(64));
        l.old = ::operator new(tw_engine_size(), std::align_val_t(64));
        for (int p = 0; p < 256; p++) l.sent[p] = l.next[p] = tw_engine_default(p);
        for (bool& m : l.mix) m = true;
    }
    tw_engine_init(layer[0].state);
    layer[0].on = true;
    for (int i = 0; i < 6; i++) { veloT[i].store(0); lfoT[i].store(0); }
    for (int t = 0; t < TW_FX_TYPES; t++) for (int i = 0; i < 4; i++) fxBase[t][i].store(kFx[t][i]);
    for (auto& k : kitB) k.store(-1);
    for (int p = 0; p < 256; p++) base[p].store(tw_engine_default(p));
    for (int v = 0; v < 7; v++) mixOn[v].store(true);
    for (int c = 0; c < kOutputs / 2; c++) source[c] = layer[0].pair(c, false);
    for (int i = 0; i < TW_VOICES; i++) map[i].store(kDefaultMap[i]);
}
Synth::~Synth()
{
    for (Layer& l : layer) { ::operator delete(l.state, std::align_val_t(64)); ::operator delete(l.old, std::align_val_t(64)); }
}

void Synth::param(int p, int v)
{
    if (p < 0 || p > 255 || !tw_engine_param_ok(p)) return;
    const int t = base[TW_FX_TYPE_PAR].load();
    if (p < TW_FX_P1_PAR || p > TW_FX_P1_PAR + 3) base[p].store(v);
    else if (t > 0 && t < TW_FX_TYPES) fxBase[t][p - TW_FX_P1_PAR].store(v); // the four knobs of the engine are shared by all effects
    fresh.store(1);
}
void Synth::fx(int t, int i, int v)
{
    if (t < 1 || t >= TW_FX_TYPES || i < 0 || i > 3) return;
    fxBase[t][i].store(v);
    fresh.store(1);
}
void Synth::veloTarget(int v, int t)
{
    if (v < 0 || v > 5) return;
    veloT[v].store(tw_engine_target(v, t));
    fresh.store(1);
}
void Synth::lfoTarget(int v, int tv, int t)
{
    if (v < 0 || v > 5) return;
    lfoT[v].store(tw_engine_target(tv, t));
    fresh.store(1);
}
void Synth::noteMap(int v, int n) { if (v >= 0 && v < TW_VOICES) map[v].store(n); }

void Synth::trigger(int v, int note, int vel)
{
    if (v < 0 || v >= TW_VOICES || vel <= 0) return;
    const unsigned h = head.load(std::memory_order_relaxed);
    if (h - tail.load(std::memory_order_acquire) >= kRing) return; // audio is off: drop
    ring[h % kRing] = { (uint8_t)v, (uint8_t)(note & 127), (uint8_t)(vel > 127 ? 127 : vel) };
    head.store(h + 1, std::memory_order_release);
}
void Synth::noteOn(int note, int vel)
{
    if (keys.load()) { trigger(selected.load(), note, vel); return; }
    bool any = false;
    for (int v = 0; v < TW_VOICES; v++) // as in the firmware: 0 is "any", then the voice plays every note at its pitch
    {
        const int own = map[v].load();
        if (own == 0) trigger(v, note, vel);
        else if (own == note) trigger(v, TW_BASE_NOTE, vel);
        any = any || own == 0 || own == note;
    }
    if (any) return;
    // the drums lie in every octave, and the keys between them play a neighbour, so that no key is silent
    for (int v = 0; v < TW_VOICES; v++)
        if (map[v].load() % 12 == note % 12) { trigger(v, TW_BASE_NOTE, vel); return; }
    static const int nearby[12] = { 0, 3, 3, 4, 3, 1, 5, 2, 5, 2, 6, 1 };
    trigger(nearby[note % 12], TW_BASE_NOTE, vel);
}
void Synth::gainDb(double db) { gain.store(db <= -69.9 ? 0.0f : (float)std::pow(10.0, (db > 6 ? 6 : db) / 20.0)); }

void Synth::configure(double sr)
{
    if (!(sr > 0)) sr = 44100.0;
    resample = std::abs(sr - 44100.0) > 0.5;
    if (resample)
        rs.configure(44100.0, sr);
    latency = resample ? (int)std::lround(rs.halfTaps() * sr / 44100.0) : 0;
    pos = TW_BLOCK;
    dcR = 1.0 - 2.0 * 3.14159265358979 * 5.0 / sr;
    tail.store(head.load()); // hits that arrived while the audio was off are stale
}

// the values that a layer should have now
void Synth::want(int which)
{
    Layer& l = layer[which];
    const int bType = kitB[TW_FX_TYPE_PAR].load(), aType = base[TW_FX_TYPE_PAR].load();
    const bool sameFx = !second || bType < 0 || bType == aType;
    auto mine = [&](int slot, int own) { const int b = which ? kitB[slot].load(std::memory_order_relaxed) : -1; return b >= 0 ? b : own; };
    for (int p = 0; p < TW_NUM_SOUND_PARAMS; p++)
    {
        const int own = base[p].load(std::memory_order_relaxed), type = l.next[TW_FX_TYPE_PAR], k = p - TW_FX_P1_PAR;
        if (tw_engine_is_choice(p)) l.next[p] = mine(p, own);
        else if (k < 0 || k > 3) l.next[p] = blend(p, own);
        else if (type > 0 && type < TW_FX_TYPES) // the four knobs of the engine are shared by all effects
        {
            const int slot = 256 + 4 * type + k, x = fxBase[type][k].load();
            l.next[p] = sameFx ? blend(slot, x) : mine(slot, x);
        }
    }
}
// Only what lies in between without a jump is different: then one engine can play the whole morph.
bool Synth::twoNeeded() const
{
    for (int p = 0; p < TW_NUM_SOUND_PARAMS; p++)
        if (const int b = kitB[p].load(std::memory_order_relaxed); b >= 0 && tw_engine_is_choice(p) && tw_engine_param_ok(p) && b != base[p].load(std::memory_order_relaxed)) return true;
    return false;
}
bool Synth::differs(const Layer& l) const
{
    for (int p = 0; p < TW_NUM_SOUND_PARAMS; p++) if (l.next[p] != l.sent[p] && tw_engine_param_ok(p)) return true;
    for (int v = 0; v < 6; v++) if (veloT[v].load() != l.velo[v] || lfoT[v].load() != l.lfo[v]) return true;
    for (int v = 0; v < 7; v++) if (mixOn[v].load() != l.mix[v]) return true;
    return false;
}
void Synth::change(Layer& l)
{
    for (int p = 0; p < TW_NUM_SOUND_PARAMS; p++)
        if (l.next[p] != l.sent[p] && tw_engine_param_ok(p)) tw_engine_param(l.state, p, l.sent[p] = l.next[p]);
    for (int v = 0; v < 6; v++)
    {
        if (const int t = veloT[v].load(); t != l.velo[v]) tw_engine_velo_target(l.state, v, l.velo[v] = t);
        if (const int t = lfoT[v].load(); t != l.lfo[v]) tw_engine_lfo_target(l.state, v, l.lfo[v] = t);
    }
    for (int v = 0; v < 7; v++) tw_engine_in_mix(l.state, v, l.mix[v] = mixOn[v].load());
}
void Synth::start(Layer& l, const Layer& from) // plays on from the same moment with its own values; not audible yet
{
    tw_engine_copy(l.state, from.state);
    std::copy(from.sent, from.sent + 256, l.sent);
    std::copy(from.velo, from.velo + 6, l.velo);
    std::copy(from.lfo, from.lfo + 6, l.lfo);
    std::copy(from.mix, from.mix + 7, l.mix);
    tw_engine_copy(l.old, l.state);
    change(l);
    l.on = l.fading = true;
}
void Synth::look(bool hits) // for anything new from the callers
{
    if (held.load())
    {
        if (++heldFor < 2 * 44100 / TW_BLOCK) return;
        held.store(false); // nobody let go
    }
    heldFor = 0;
    const int goal = morphTo.load(std::memory_order_relaxed);
    if (!newB.exchange(false) && !fresh.exchange(0) && goal == morphStep) return;
    fresh.store(0);
    const bool all = together.exchange(false);
    second = hasB.load();
    morphStep = second ? morphStep + std::max(-kGlide, std::min(kGlide, goal - morphStep)) : goal;
    partTo = second && twoNeeded() ? morphStep / 255.0f : 0;
    bool any = part != partTo, choice = false;
    for (int i = 0; i < 2; i++)
    {
        Layer& l = layer[i];
        if (!l.on && !(i ? partTo > 0 : partTo < 1)) continue;
        if (i && partTo == 0) continue; // fades out as it is
        want(i);
        if (!l.on) { start(l, layer[1 - i]); any = choice = true; continue; }
        if (!differs(l)) continue;
        for (int p = 0; p < TW_NUM_SOUND_PARAMS; p++) choice = choice || (l.next[p] != l.sent[p] && tw_engine_is_choice(p));
        tw_engine_copy(l.old, l.state);
        change(l);
        any = l.fading = true;
    }
    fadePos = 0;
    fadeLen = !any ? 0 : all ? kSwitch : hits ? 1 : choice ? kSwitch : kFade; // a new note starts with its new values
    notesWait = any && all;
}
void Synth::renderBlock()
{
    unsigned t = tail.load(std::memory_order_relaxed);
    unsigned h = head.load(std::memory_order_acquire);
    if (!fadeLen) look(t != h);
    if (fadeLen && notesWait) h = t;
    auto each = [&](auto f) { for (Layer& l : layer) if (l.on) { f(l.state); if (l.fading) f(l.old); } };
    const int alone = solo.load(std::memory_order_relaxed), quiet = mute.load(std::memory_order_relaxed) | (alone ? ~alone & 127 : 0);
    const bool noHat = (quiet & 0x60) == 0x60; // both hats are one voice of the engine
    for (unsigned i = t; i != h; i++) if (const int v = ring[i % kRing].voice; v >= 5 && (noHat || !(quiet >> v & 1))) lastHat = v;
    const int silent = (quiet & 31) | (quiet >> lastHat & 1) << 5;
    each([&](void* s) { tw_engine_tempo(s, bpmNow); tw_engine_silent(s, silent); });
    for (; t != h; t++)
    {
        const Hit x = ring[t % kRing];
        if (x.voice >= 5 && !noHat && (quiet >> x.voice & 1)) continue; // the other hat sounds
        each([&](void* s) { tw_engine_trigger(s, x.voice, x.note, x.vel); });
    }
    tail.store(t, std::memory_order_release);
    const float step = fadeLen ? 1.0f / (fadeLen * TW_BLOCK) : 0, from = fadeLen ? fadePos * TW_BLOCK + 1 : 0;
    for (Layer& l : layer)
    {
        if (!l.on) continue;
        if (!l.fading) { tw_engine_render(l.state, l.block); continue; }
        int16_t bus[TW_BLOCK * 2];
        tw_engine_render(l.old, l.was);
        tw_engine_bus(bus);
        tw_engine_render_from(l.state, l.block, bus, from * step, step);
    }
    const bool both = layer[0].on && layer[1].on;
    if (!both && !fadeLen)
        for (int c = 0; c < kOutputs / 2; c++) source[c] = layer[layer[1].on].pair(c, false);
    else
    {
        for (int c = 0; c < kOutputs / 2; c++)
        {
            float sum[TW_BLOCK * 2] = {};
            for (int n = 0; n < 2; n++)
            {
                const Layer& l = layer[n];
                if (!l.on) continue;
                const int16_t *b = l.pair(c, false), *a = l.fading ? l.pair(c, true) : b;
                for (int i = 0; i < TW_BLOCK * 2; i++)
                {
                    const float g = (from + i / 2) * step, p = part + (partTo - part) * g;
                    sum[i] += (a[i] + (b[i] - a[i]) * g) * (both ? (n ? p : 1 - p) : 1);
                }
            }
            for (int i = 0; i < TW_BLOCK * 2; i++) blended[c][i] = (int16_t)std::lrintf(sum[i]);
            source[c] = blended[c];
        }
    }
    if (fadeLen && ++fadePos >= fadeLen)
    {
        fadeLen = 0;
        notesWait = false;
        part = partTo;
        for (Layer& l : layer) l.fading = false;
        layer[0].on = part < 1;
        layer[1].on = part > 0;
    }
    pos = 0;
}

// a second synth with the same kits, to try something without being heard
std::unique_ptr<Synth> Synth::twin() const
{
    std::unique_ptr<Synth> s(new Synth);
    for (int p = 0; p < 256; p++) s->base[p].store(base[p].load());
    for (int t = 0; t < TW_FX_TYPES; t++) for (int i = 0; i < 4; i++) s->fxBase[t][i].store(fxBase[t][i].load());
    for (int i = 0; i < 6; i++) { s->veloT[i].store(veloT[i].load()); s->lfoT[i].store(lfoT[i].load()); }
    for (int i = 0; i < kMorphSize; i++) s->kitB[i].store(kitB[i].load());
    s->bpmNow = bpmNow;
    s->configure(44100);
    return s;
}
void Synth::strike(double e[6])
{
    double x[kOutputs][TW_BLOCK], *o[kOutputs];
    for (int c = 0; c < kOutputs; c++) o[c] = x[c];
    for (int i = 0; i < 400; i++) process(o, TW_BLOCK); // until everything has arrived
    for (int v = 0; v < 6; v++) e[v] = 0;
    for (int hat = 5; hat < 7; hat++)
    {
        if (hat == 5) for (int v = 0; v < 5; v++) trigger(v, TW_BASE_NOTE, 110);
        trigger(hat, TW_BASE_NOTE, 110);
        for (int i = 0; i < 500; i++) // 0.36 s
        {
            process(o, TW_BLOCK);
            for (int v = hat == 5 ? 0 : 5; v < 6; v++) for (int k = 0; k < TW_BLOCK; k++) e[v] += x[2 + 2 * v][k] * x[2 + 2 * v][k] + x[3 + 2 * v][k] * x[3 + 2 * v][k];
        }
    }
}
void Synth::loudness(bool ofB, double rms[6]) const
{
    const auto s = twin();
    if (ofB && hasB.load()) { s->morphOn(true); s->morph(1); }
    s->strike(rms);
    for (int v = 0; v < 6; v++) rms[v] = std::sqrt(rms[v] / (500 * TW_BLOCK));
}
void Synth::weigh(double ratio[6]) const
{
    const auto now = twin(), one = twin();
    now->morphOn(hasB.load());
    now->morphTo.store(morphTo.load());
    double e[2][6];
    now->strike(e[0]);
    const Layer& keep = now->layer[now->morphStep >= 128 && now->layer[1].on ? 1 : now->layer[0].on ? 0 : 1];
    for (int p = 0; p < TW_NUM_SOUND_PARAMS; p++) if (p < TW_FX_P1_PAR || p > TW_FX_P1_PAR + 3) one->base[p].store(keep.sent[p]);
    one->strike(e[1]);
    for (int v = 0; v < 6; v++) ratio[v] = e[1][v] > 1e-6 && e[0][v] > 1e-6 ? std::max(.3, std::min(2., std::sqrt(e[0][v] / e[1][v]))) : 1;
}
void Synth::process(double* l, double* r, long n)
{
    double* o[2] = { l, r };
    run(o, 2, n);
}
void Synth::process(double* const* outs, long n) { run(outs, kOutputs, n); }

void Synth::run(double* const* outs, int channels, long n)
{
    FlushDenormals fz;
    constexpr int G = Resampler::kGroup;
    const int groups = (channels + G - 1) / G;
    const float target = gain.load();
    alignas(16) float x[kOutputs];
    const auto frame = [&] {
        for (int c = 0; c < groups * G / 2; c++)
        {
            x[2 * c] = source[c][2 * pos] * (1.0f / 32768.0f);
            x[2 * c + 1] = source[c][2 * pos + 1] * (1.0f / 32768.0f);
        }
        pos++;
    };
    for (long i = 0; i < n; i++)
    {
        if (resample)
        {
            while (!rs.canPull())
            {
                if (pos >= TW_BLOCK) renderBlock();
                frame();
                rs.push(x, groups);
            }
            rs.pull(x, groups);
        }
        else
        {
            if (pos >= TW_BLOCK) renderBlock();
            frame();
        }
        gainNow += (target - gainNow) * 0.002f;
        const double g = gainNow, r = dcR;
        for (int c = 0; c < groups * G; c++)
        {
            const double in = x[c] * g;
            dcOut[c] = in - dcIn[c] + r * dcOut[c];
            dcIn[c] = in;
        }
        for (int c = 0; c < channels; c++) outs[c][i] = dcOut[c];
    }
}
} // namespace dimorph
