#include <map>
// Engine tests without Max. SPDX-License-Identifier: GPL-3.0-only
#include <atomic>
#include <memory>
#include <vector>
#define private public // looks at the values that reach the engine
#include "Synth.hpp"
#undef private
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <random>
#include <thread>
#include <vector>
#include "Parameters.h"
using dimorph::Synth;
static int fails = 0;
static void check(bool ok, const char* what, double v = 0) { printf("%s  %s  (%.4g)\n", ok ? "PASS" : "FAIL", what, v); fails += !ok; }
typedef std::vector<double> V;
static V run(Synth& s, int n, int vec = 64)
{
    V l(n), r(n), o;
    for (int i = 0; i < n; i += vec) s.process(&l[i], &r[i], std::min(vec, n - i));
    for (int i = 0; i < n; i++) { o.push_back(l[i]); o.push_back(r[i]); }
    return o;
}
static double rms(const V& a) { double s = 0; for (double x : a) s += x * x; return std::sqrt(s / a.size()); }
static double diff(const V& a, const V& b) { double d = 0; for (size_t i = 0; i < a.size(); i++) d = std::max(d, std::fabs(a[i] - b[i])); return d; }
static V voice(int v, int par = -1, int val = 0, int n = 22050, int note = 60)
{
    Synth s; s.configure(44100); if (par >= 0) s.param(par, val); run(s, 640); s.trigger(v, note, 120); return run(s, n);
}
static double peak = 0;
static void fuzz(Synth& s, std::mt19937& g, int steps, bool& finite)
{
    std::vector<double> l(512), r(512);
    for (int i = 0; i < steps; i++)
    {
        for (int k = g() % 6; k > 0; k--) s.param(g() % 256, g() % 128);
        if (g() % 8 == 0) s.fx(1 + g() % 5, g() % 4, g() % 128);
        if (g() % 4 == 0) s.veloTarget(g() % 6, g() % tw_engine_num_targets());
        if (g() % 4 == 0) s.lfoTarget(g() % 6, g() % 6, g() % tw_engine_num_targets());
        if (g() % 3 == 0) s.trigger(g() % 7, g() % 128, 1 + g() % 127);
        s.tempo(60 + g() % 140);
        int n = 1 + g() % 512; s.process(l.data(), r.data(), n);
        for (int j = 0; j < n; j++) { if (!std::isfinite(l[j]) || std::fabs(l[j]) > 2.6) finite = false; peak = std::max(peak, std::fabs(l[j])); }
    }
}
int main()
{
    { Synth s; s.configure(44100); check(rms(run(s, 44100)) == 0, "silent without notes"); }
    const char* names[7] = { "Drum 1", "Drum 2", "Drum 3", "Snare", "Cymbal", "closed hat", "open hat" };
    for (int v = 0; v < 7; v++) { double x = rms(voice(v)); check(x > 0.001, names[v], x); }
    { auto a = voice(5), b = voice(6); double ea = 0, eb = 0; for (size_t i = 8820; i < 17640; i++) { ea += a[i]*a[i]; eb += b[i]*b[i]; } check(eb > ea * 10, "open hat rings longer than closed hat"); }
    { int dead = 0, n = 0; // every voice parameter must change the sound of its voice in some setting
      for (int p = 0; p < 256; p++) if (tw_engine_param_ok(p) && p < PAR_AUDIO_OUT1) { n++;
          bool changes = false;
          for (int ctx = 0; ctx < 4 && !changes; ctx++) for (int v = 0; v < 7 && !changes; v++) {
              auto mk = [&](int val) { Synth s; s.configure(44100);
                  if (!ctx) for (int k = 0; k < 6; k++) s.veloTarget(k, 29);
                  if (ctx) { for (int k = 0; k < 6; k++) { s.param(PAR_AMOUNT_LFO1 + k, 100); s.param(PAR_FREQ_LFO1 + k, 60); s.param(PAR_RETRIGGER_LFO1 + k, k + 1);
                                 s.param(PAR_VELO_MOD_AMT_1 + k, 90); if (ctx == 1) s.veloTarget(k, 24); else s.lfoTarget(k, k, 24);
                                 s.param(PAR_RESO_1 + k, 80); s.param(PAR_FILTER_FREQ_1 + k, 70); s.param(PAR_FILTER_TYPE_1 + k, 0); s.param(PAR_TRANS1_VOL + k, 100); s.param(PAR_TRANS1_WAVE + k, 4); }
                             for (int w : { PAR_OSC_WAVE_DRUM1, PAR_OSC_WAVE_DRUM2, PAR_OSC_WAVE_DRUM3, PAR_OSC_WAVE_SNARE, PAR_WAVE1_CYM, PAR_WAVE1_HH }) s.param(w, ctx == 1 ? 5 : ctx == 2 ? 0 : 2);
                             for (int w : { PAR_FMAMNT1, PAR_FMAMNT2, PAR_FMAMNT3, PAR_MOD_OSC_GAIN1, PAR_MOD_OSC_GAIN2, PAR_MOD_OSC_GAIN1_CYM, PAR_MOD_OSC_GAIN2_CYM, PAR_MODAMNT1, PAR_MODAMNT2, PAR_MODAMNT3, PAR_MODAMNT4, PAR_REPEAT4, PAR_REPEAT5 }) s.param(w, 60); }
                  s.param(p, val); run(s, 1280); s.trigger(v, 60, 40); return run(s, 16384); };
              const V ref = mk(0);
              for (int val : { 1, 2, 3, 4, 5, 6, 100 }) if (!changes) changes = diff(ref, mk(val)) > 1e-4; }
          if (!changes) { dead++; printf("      parameter %d has no effect\n", p); } }
      check(dead == 0, "every parameter is audible; parameters tested", n); }
    { // single outputs, mix switch, notes
      typedef std::vector<V> M; auto rec = [](Synth& s, int n) { M m(16, V(n)); for (int i = 0; i < n; i += 64) { double* o[16]; for (int c = 0; c < 16; c++) o[c] = &m[c][i]; s.process(o, std::min(64, n - i)); } return m; };
      for (double sr : { 44100.0, 48000.0 }) { Synth s; s.configure(sr); s.param(PAR_VOL1, 40); s.param(PAR_VOL4, 40); s.param(PAR_VOL5, 30); rec(s, 1280); for (int v : { 0, 3, 4 }) s.trigger(v, 60, 100); M m = rec(s, 20032); double d = 0, quiet = 0; for (int i = 0; i < 20032; i++) for (int c = 0; c < 2; c++) { double x = 0; for (int v = 0; v < 6; v++) x += m[2 + 2 * v + c][i]; d = std::max(d, std::fabs(x - m[c][i])); }
          for (int v : { 1, 2, 5 }) quiet += rms(m[2 + 2 * v]); check(d < 1e-3 && quiet == 0 && rms(m[2]) > .01 && rms(m[8]) > .01 && rms(m[10]) > .005, "single outputs add up to the mix, idle voices are silent", d); }
      { auto mk = [&](bool inMix, bool fx) { Synth s; s.configure(44100); s.param(PAR_AUDIO_OUT3, fx); s.param(PAR_FX_TYPE, 1); s.param(PAR_FX_DRY_WET, 64); s.fx(1, 0, 30); s.inMix(2, inMix); rec(s, 32000); s.trigger(2, 60, 100); return rec(s, 9600); };
      M on = mk(true, true), off = mk(false, true), dry = mk(false, false); double r = 0; const double g = 1 - 64 / 100.; for (size_t i = 0; i < off[14].size(); i++) r = std::max(r, std::max(std::fabs(on[14][i] - off[14][i]), std::fabs(on[0][i] - off[0][i] - g * dry[6][i])));
      check(rms(off[14]) > .005 && rms(dry[14]) < 1e-5 && r < 1e-3, "voice out of the mix still feeds the effect; only its dry part leaves the mix", r); }
      Synth s; s.configure(44100); s.inMix(3, false); rec(s, 1280); s.trigger(3, 60, 100); M m = rec(s, 9600); check(rms(m[0]) == 0 && rms(m[8]) > .01, "voice taken out of the mix is only at its own output", rms(m[8]));
      auto notes = [&](int n2, int n3, int note) { Synth t; t.configure(44100); t.noteMap(1, n2); t.noteMap(2, n3); rec(t, 1280); t.noteOn(note, 100); M q = rec(t, 6400); return (rms(q[4]) > .001 ? 1 : 0) + (rms(q[6]) > .001 ? 2 : 0) + (rms(q[2]) + rms(q[8]) > .001 ? 4 : 0); };
      check(notes(41, 45, 41) == 1 && notes(41, 45, 67) == 2 && notes(41, 45, 65) == 1 && notes(41, 45, 60) == 4 && notes(0, 45, 67) == 1 && notes(0, 0, 67) == 3 && notes(0, 0, 36) == 7 && notes(41, 41, 41) == 3, "own notes, other octaves, note any, two voices on one note");
      auto wave = [&](int own, int note) { Synth t; t.configure(44100); t.noteMap(1, own); rec(t, 1280); t.noteOn(note, 100); return rec(t, 6400)[4]; };
      V a = wave(41, 41), b = wave(0, 60), c = wave(0, 67); double same = 0, other = 0; for (size_t i = 0; i < a.size(); i++) { same = std::max(same, std::fabs(a[i] - b[i])); other = std::max(other, std::fabs(a[i] - c[i])); }
      check(same == 0 && other > .01, "note any plays the pitch of the note"); }
    { // the effect's own output, and the effect out of the mix
      typedef std::vector<V> M; auto rec = [](Synth& s, int n) { M m(16, V(n)); for (int i = 0; i < n; i += 64) { double* o[16]; for (int c = 0; c < 16; c++) o[c] = &m[c][i]; s.process(o, std::min(64, n - i)); } return m; };
      auto mk = [&](int type, bool inMix) { Synth s; s.configure(44100); for (int p : { PAR_VOL1, PAR_VOL4 }) s.param(p, 40); s.param(PAR_AUDIO_OUT4, 1); s.param(PAR_FX_TYPE, type); s.param(PAR_FX_DRY_WET, 60); s.inMix(6, inMix); rec(s, 1280); s.trigger(0, 60, 100); s.trigger(3, 60, 100); return rec(s, 32000); };
      for (int t = 0; t < 6; t++) { M a = mk(t, true), b = mk(t, false); const double w = t ? .6 : 0; double sum = 0, off = 0, same = 0; for (int i = 0; i < 32000; i++) for (int c = 0; c < 2; c++) { sum = std::max(sum, std::fabs(a[c][i] - a[2 + c][i] - (1 - w) * a[8 + c][i] - w * a[14 + c][i])); off = std::max(off, std::fabs(b[c][i] - b[2 + c][i] - b[8 + c][i])); same = std::max(same, std::fabs(a[14 + c][i] - b[14 + c][i])); }
          check(sum < 1e-3 && off < 1e-3 && same == 0 && rms(a[14]) > .003, "effect output: the effect alone at full level; the mix blends it with Dry/Wet, or has the dry voices", std::max(sum, off)); } }
    { // the copy that plays the old sound on is independent and exact
      double d = 0; for (int fx = 0; fx < 6; fx++) { Synth a; a.configure(44100); for (int k = 0; k < 6; k++) a.param(PAR_AUDIO_OUT1 + k, 1); a.param(PAR_FX_TYPE, fx); a.lfoTarget(0, 1, 3); a.veloTarget(2, 4); a.param(PAR_AMOUNT_LFO1, 90); run(a, 6400); for (int v = 0; v < 7; v++) a.trigger(v, 60, 100); run(a, 640);
          void *old = a.layer[0].old, *now = a.layer[0].state; tw_engine_copy(old, now); alignas(16) int16_t x[128], y[128]; std::vector<int16_t> X, Y; for (int i = 0; i < 300; i++) { tw_engine_render(old, x); X.insert(X.end(), x, x + 128); if (i == 100) tw_engine_trigger(old, 1, 60, 90); } for (int i = 0; i < 300; i++) { tw_engine_render(now, y); Y.insert(Y.end(), y, y + 128); if (i == 100) tw_engine_trigger(now, 1, 60, 90); }
          for (size_t i = 0; i < X.size(); i++) d = std::max(d, (double)std::abs(X[i] - Y[i])); }
      check(d == 0, "a copy of the engine plays exactly the same", d); }
    { // morph
      const std::map<int, int> top = { { 1, 5 }, { 2, 5 }, { 3, 5 }, { 4, 5 }, { 6, 5 }, { 7, 5 }, { 20, 5 }, { 21, 5 }, { 22, 5 }, { 23, 5 }, { 24, 5 }, { 25, 5 }, { 26, 5 }, { 134, 1 }, { 135, 1 }, { 136, 1 }, { 137, 1 }, { 138, 1 }, { 139, 1 }, { 140, 1 }, { 141, 1 }, { 142, 1 }, { 155, 7 }, { 156, 7 }, { 157, 7 }, { 158, 7 }, { 159, 7 }, { 160, 7 }, { 173, 6 }, { 174, 6 }, { 175, 6 }, { 176, 6 }, { 177, 6 }, { 178, 6 }, { 179, 11 }, { 180, 11 }, { 181, 11 }, { 182, 11 }, { 183, 11 }, { 184, 11 }, { 191, 7 }, { 192, 7 }, { 193, 7 }, { 194, 7 }, { 195, 7 }, { 196, 7 }, { 203, 13 }, { 204, 13 }, { 205, 13 }, { 206, 13 }, { 207, 13 }, { 208, 13 }, { 215, 1 }, { 216, 1 }, { 217, 1 }, { 218, 1 }, { 219, 1 }, { 220, 1 }, { 234, 5 }, { 236, 100 }, { 237, 2 }, { 242, 5 }, { 243, 5 }, { 245, 1 } }; // lists: highest entry in the device
      std::mt19937 g(5); std::vector<int> A(256, 0), B(Synth::kMorphSize, -1); for (int p = 0; p < 247; p++) if (tw_engine_param_ok(p)) { A[p] = tw_engine_default(p); B[p] = top.count(p) ? (p == PAR_FX_TYPE ? 4 : (int)(g() % (top.at(p) + 1))) : std::max(0, std::min(127, A[p] + (int)(g() % 61) - 30)); }
      for (int p = PAR_VOL1; p <= PAR_VOL6; p++) B[p] = 60; for (int i = 0; i < 4; i++) B[256 + 16 + i] = 50 + i;
      auto setB = [&](Synth& s) { for (int i = 0; i < Synth::kMorphSize; i++) s.morphKit(i, B[i]); s.morphOn(true); };
      auto play = [](Synth& s) { run(s, 22050); V all; for (int v = 0; v < 7; v++) { s.trigger(v, 60, 100); V x = run(s, 6400); all.insert(all.end(), x.begin(), x.end()); } return all; };
      // what each of the two engines must have: its own choices, everything else in between; the effect of A is off, so its values belong to one side
      auto want = [&](int l, double m) { V r; for (int p = 0; p < 247; p++) if (tw_engine_param_ok(p) && (p < PAR_FX_P1 || p > PAR_FX_P4)) r.push_back(tw_engine_is_choice(p) ? (l ? B[p] : A[p]) : A[p] + (int)std::lround((B[p] - A[p]) * std::lround(m * 255) / 255.0)); if (l) for (int i = 0; i < 4; i++) r.push_back(50 + i); return r; };
      auto have = [&](double m, bool late, int l) { Synth s; s.configure(44100); if (!late) setB(s); s.morph(m); for (int i = 0; i < 4; i++) s.fx(4, i, 20); for (int p = 0; p < 247; p++) if (tw_engine_param_ok(p) && (p < PAR_FX_P1 || p > PAR_FX_P4)) s.param(p, A[p]); if (late) setB(s); run(s, 22050);
          V r; if (!s.layer[l].on || (m == 1 && s.layer[0].on) || (m == 0 && s.layer[1].on)) return r; for (int p = 0; p < 247; p++) if (tw_engine_param_ok(p) && (p < PAR_FX_P1 || p > PAR_FX_P4)) r.push_back(s.layer[l].sent[p]); if (l) for (int i = 0; i < 4; i++) r.push_back(s.layer[l].sent[PAR_FX_P1 + i]); return r; };
      check(have(0, false, 0) == want(0, 0), "morph 0 % is the own kit alone"); check(have(1, false, 1) == want(1, 1) && have(1, true, 1) == want(1, 1), "morph 100 % is exactly the other kit alone, in any order"); check(have(.4, false, 0) == want(0, .4) && have(.4, true, 1) == want(1, .4), "morph 40 %: two engines, each with its own choices");
      { Synth s; s.configure(44100); setB(s); s.morph(1); s.morphOn(false); Synth t; t.configure(44100); check(diff(play(s), play(t)) < 1e-9, "without a second kit morph does nothing"); }
      { Synth s; s.configure(44100); setB(s); double pk = 0; bool ok = true; auto t0 = std::chrono::steady_clock::now(); for (int i = 0; i < 6000; i++) { s.morph(.5 + .5 * std::sin(i * .05)); if (i % 40 == 0) s.trigger(i / 40 % 7, 60, 110); for (double x : run(s, 64)) { ok = ok && std::isfinite(x); pk = std::max(pk, std::fabs(x)); } }
        const double sec = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); check(ok && pk < 1.5, "morph moved all the time: output finite, peak", pk); printf("      CPU while morphing: %.2f %% of one core\n", 100 * sec / (6000 * 64 / 44100.)); } }
    { // effects: every control works, the routing works, nothing explodes, the tail ends, no leftovers after switching
      auto mk = [](int type, int idx, int val, int extra, int ev, int wet = 100, bool routed = true, double sec = 1.0) { Synth s; s.configure(44100); for (int k = 0; k < 6; k++) s.param(PAR_AUDIO_OUT1 + k, routed);
          s.param(PAR_FX_TYPE, type); s.param(PAR_FX_DRY_WET, wet); if (idx >= 0) s.fx(type, idx, val); if (extra) s.param(extra, ev); run(s, 44100); s.trigger(3, 60, 127); s.trigger(0, 60, 127); return run(s, (int)(44100 * sec)); };
      const char* names[6] = { "off", "distortion", "ringmod", "compressor", "delay", "reverb" }; const int extra[6] = { 0, PAR_FX_DIST_TYPE, PAR_FX_WAVE, PAR_FX_RATIO, PAR_FX_DELAY_TYPE, 0 };
      V dry = mk(0, -1, 0, 0, 0);
      for (int t = 1; t < 6; t++) { bool ok = diff(dry, mk(t, -1, 0, extra[t], 1)) > 0.01 && diff(dry, mk(t, -1, 0, extra[t], 1, 100, false)) < 1e-9 && diff(dry, mk(t, -1, 0, extra[t], 1, 0)) < 1e-3;
          for (int i = 0; i < (t == 2 ? 1 : 4); i++) { bool c = diff(mk(t, i, 20, extra[t], 1), mk(t, i, 110, extra[t], 1)) > 1e-3; if (!c) printf("      %s knob %d has no effect\n", names[t], i + 1); ok = ok && c; }
          if (extra[t] && diff(mk(t, -1, 0, extra[t], 0), mk(t, -1, 0, extra[t], 1)) < 1e-3) { ok = false; printf("      %s menu has no effect\n", names[t]); }
          if (!ok) printf("      %s: wet %.3g unrouted %.3g dry %.3g\n", names[t], diff(dry, mk(t, -1, 0, extra[t], 1)), diff(dry, mk(t, -1, 0, extra[t], 1, 100, false)), diff(dry, mk(t, -1, 0, extra[t], 1, 0)));
          check(ok, names[t]); }
      for (int t : { 4, 5 }) for (int fb : { 40, 127 }) { V o = mk(t, t == 4 ? 3 : 1, fb, 0, 0, 100, true, 40); V a(o.begin() + 88200, o.begin() + 2 * 88200), z(o.end() - 88200, o.end()); printf("      %s feedback %d: level after 1 s %.4f, after 39 s %.4f\n", names[t], fb, rms(a), rms(z)); if (fb == 40) check(rms(z) < 1e-4, "tail ends"); }
      Synth s; s.configure(44100); for (int k = 0; k < 6; k++) s.param(PAR_AUDIO_OUT1 + k, 1); s.param(PAR_FX_DRY_WET, 100); s.param(PAR_FX_TYPE, 4); s.fx(4, 3, 120); run(s, 640); s.trigger(3, 60, 127); run(s, 88200); s.param(PAR_FX_TYPE, 5); run(s, 640); double x = rms(run(s, 44100)); check(x < 1e-3, "switching from delay to reverb leaves no remains", x);
      Synth d; d.configure(44100); for (int k = 0; k < 6; k++) d.param(PAR_AUDIO_OUT1 + k, 1); d.param(PAR_FX_TYPE, 1); d.param(PAR_FX_DIST_TYPE, 1); d.param(PAR_FX_DRY_WET, 100); d.fx(1, 1, 64); run(d, 88200); x = rms(run(d, 44100)); check(x < 1e-3, "no DC offset from the fold distortion", x); }
    { auto pitch = [](int note) { Synth s; s.configure(44100); s.keysMode(true); s.selectVoice(0); s.param(PAR_VELOD1, 127); s.param(PAR_VOL_SLOPE1, 0); s.param(PAR_OSC_WAVE_DRUM1, 0); s.param(PAR_COARSE1, 60); s.param(PAR_FINE1, 63); s.param(PAR_MODAMNT1, 0); s.param(PAR_FMAMNT1, 0); s.param(PAR_TRANS1_VOL, 0); s.param(PAR_FILTER_TYPE_1, 7);
          s.noteOn(note, 127); run(s, 2000); auto o = run(s, 8820); int z = 0; double first = 0, last = 0; for (int i = 2; i < (int)o.size(); i += 2) if (o[i-2] < 0 && o[i] >= 0) { double t = i/2 - o[i]/(o[i]-o[i-2]); if (!z) first = t; last = t; z++; } return z > 1 ? 44100.0 * (z-1) / (last-first) : 0; };
      double a = pitch(60), b = pitch(72), c = pitch(69); check(std::fabs(b / a - 2) < 0.01, "keys mode: one octave doubles the frequency", b / a); check(std::fabs(c - 440) < 4, "keys mode: note 69 with coarse 0 is A 440 Hz", c); }
    { bool all = true; double least = 1; for (int n = 0; n < 128; n++) { Synth s; s.configure(44100); s.noteOn(n, 120); const double a = rms(run(s, 4410)); all = all && a > 1e-4; least = std::min(least, a); } check(all, "kit mode: every key sounds; quietest", least); }
    { auto o = [](int t, int vel) { Synth s; s.configure(44100); s.param(PAR_VOLUME_MOD_ON_OFF1, 0); s.param(PAR_VELO_MOD_AMT_1, 127); s.veloTarget(0, t); run(s, 640); s.trigger(0, 60, vel); return run(s, 8820); };
      check(diff(o(0, 20), o(0, 120)) < 1e-6 && diff(o(1, 20), o(1, 120)) > 0.01, "velocity modulates the chosen target only"); }
    { auto part = [&](int mask, int v, int hit) { Synth s; s.configure(44100); s.param(PAR_AUDIO_OUT4, 1); s.soloVoices(mask); run(s, 1280); s.trigger(hit, 60, 110); std::vector<V> m(16, V(9600)); for (int i = 0; i < 9600; i += 64) { double* o[16]; for (int c = 0; c < 16; c++) o[c] = &m[c][i]; s.process(o, 64); } return rms(m[v]); };
      check(part(1, 0, 0) == part(0, 0, 0) && part(1, 8, 3) == 0 && part(1, 14, 3) == 0 && part(1, 0, 3) == 0, "solo: only that voice, the others are silent at every output and in the effect");
      check(part(9, 8, 3) == part(0, 8, 3) && part(9, 2, 0) > 0 && part(9, 4, 1) == 0, "solo of two voices");
      auto off = [&](int m, int so, int v, int hit) { Synth s; s.configure(44100); s.param(PAR_AUDIO_OUT4, 1); s.muteVoices(m); s.soloVoices(so); run(s, 1280); s.trigger(hit, 60, 110); std::vector<V> o(16, V(9600)); for (int i = 0; i < 9600; i += 64) { double* q[16]; for (int c = 0; c < 16; c++) q[c] = &o[c][i]; s.process(q, 64); } return rms(o[v]); };
      check(off(1, 0, 2, 0) == 0 && off(1, 0, 0, 0) == 0 && off(1, 0, 4, 1) == part(0, 4, 1) && off(8, 0, 14, 3) == 0, "mute: this voice is silent everywhere, the others play");
      check(off(1, 1, 2, 0) == 0 && off(2, 1, 2, 0) > 0, "mute wins over solo"); check(off(32, 0, 12, 5) == 0 && off(32, 0, 12, 6) > 0 && off(64, 0, 12, 6) == 0 && off(64, 0, 12, 5) > 0 && off(96, 0, 12, 5) == 0, "mute tells the two hats apart");
      { Synth s; s.configure(44100); double a[6], b[6], c[6]; s.loudness(false, a); s.param(PAR_VOL1 + 1, 0); s.loudness(false, b); check(a[1] > .001 && b[1] == 0 && a[0] == b[0], "loudness: each voice for itself", a[1]);
        s.morphKit(PAR_VOL1 + 1, 127); s.morphOn(true); s.loudness(true, b); s.loudness(false, c); check(b[1] > .001 && c[1] == 0, "loudness of sound B", b[1]); }
      { Synth s; s.configure(44100); double r[6]; s.weigh(r); double d = 0; for (double x : r) d = std::max(d, std::fabs(x - 1)); check(d == 0, "weigh: without a morph nothing changes", d);
        for (int i = 0; i < Synth::kMorphSize; i++) s.morphKit(i, i < 247 && tw_engine_param_ok(i) ? tw_engine_default(i) : -1); s.morphKit(PAR_OSC_WAVE_DRUM1, 4); s.morphOn(true); s.morph(.6); s.weigh(r); check(r[0] < .95 && r[0] > .4 && std::fabs(r[1] - 1) < .01, "weigh: two waves side by side are quieter than one", r[0]); }
      check(part(32, 12, 5) > 0 && part(32, 12, 6) == 0 && part(64, 12, 6) > 0 && part(64, 12, 5) == 0 && part(1, 12, 5) == 0, "solo tells the two hats apart");
      Synth s; s.configure(44100); run(s, 1280); s.trigger(0, 60, 110); V a = run(s, 2560); s.soloVoices(8); V b = run(s, 512); s.soloVoices(0); V c = run(s, 512); double step = 0, own = 0; for (size_t i = 1; i < a.size(); i++) if (i > 1000) own = std::max(own, std::fabs(a[i] - a[i - 1])); for (V* q : { &b, &c }) for (size_t i = 1; i < q->size(); i++) step = std::max(step, std::fabs((*q)[i] - (*q)[i - 1]));
      check(step < own * 1.6 && std::fabs(b.back()) < .02 && rms(c) > .01, "solo switches without a click", step / own); }
    { double worst = 0, was = 0; for (int at = 640; at < 1280; at += 64) { Synth s; s.configure(44100); s.param(PAR_VOL1, 60); run(s, 1280); s.trigger(0, 60, 120); V a = run(s, at); s.trigger(0, 60, 120); V b = run(s, 64); worst = std::max(worst, std::fabs(b[0] - a.back())); was = std::max(was, std::fabs(a.back())); }
      check(was > .1 && worst < was / 4, "a repeated note starts without a jump: largest step against the level cut off", worst / was); }
    { Synth a, b; a.configure(44100); b.configure(44100); // instances do not touch each other
      V ref; { Synth c; c.configure(44100); c.trigger(0, 60, 120); ref = run(c, 44100); }
      a.trigger(0, 60, 120); V got; std::mt19937 g(5); bool fin = true;
      for (int i = 0; i < 44100; i += 64) { V x = run(a, std::min(64, 44100 - i)); got.insert(got.end(), x.begin(), x.end()); fuzz(b, g, 1, fin); }
      check(diff(ref, got) == 0, "two instances are independent"); }
    { std::vector<std::unique_ptr<Synth>> s; std::vector<V> out(16); for (int i = 0; i < 16; i++) { s.emplace_back(new Synth); s[i]->configure(44100); s[i]->trigger(i % 7, 60, 120); }
      std::vector<std::thread> t; for (int i = 0; i < 16; i++) t.emplace_back([&, i] { out[i] = run(*s[i], 22050); }); for (auto& x : t) x.join();
      double d = 0; for (int i = 0; i < 16; i++) { Synth c; c.configure(44100); c.trigger(i % 7, 60, 120); d = std::max(d, diff(out[i], run(c, 22050))); } check(d == 0, "16 instances on 16 threads match single runs", d); }
    { Synth s; s.configure(44100); V a[3]; int vec[3] = { 64, 1, 333 }; for (int i = 0; i < 3; i++) { Synth t; t.configure(44100); t.trigger(3, 60, 100); a[i] = run(t, 9000, vec[i]); } check(diff(a[0], a[1]) == 0 && diff(a[0], a[2]) == 0, "result does not depend on the vector size"); }
    for (double sr : { 48000.0, 96000.0, 32000.0 }) { Synth s; s.configure(sr); run(s, (int)(sr / 50)); s.trigger(0, 60, 120); double x = rms(run(s, (int)(sr / 2))), y = rms(voice(0)); check(std::fabs(x / y - 1) < 0.02, "level is the same at another sample rate", x / y); }
    { bool fin = true; std::mt19937 g(1); for (int k = 0; k < 20; k++) { Synth s; s.configure(k % 2 ? 48000 : 44100); fuzz(s, g, 1500, fin); } check(fin, "random parameters, notes and targets: output finite, peak (resampled square waves overshoot 1)", peak); }
    { Synth s; s.configure(48000); std::atomic<bool> stop{ false }; std::thread w([&] { std::mt19937 g(9); while (!stop) { s.param(g() % 256, g() % 128); if (g() % 50 == 0) s.trigger(g() % 7, 60, 100); } }); run(s, 480000); stop = true; w.join(); check(true, "parameters from another thread while playing"); }
    { Synth s; s.configure(48000); auto t0 = std::chrono::steady_clock::now(); for (int i = 0; i < 200; i++) { for (int v = 0; v < 6; v++) s.trigger(v, 60, 120); run(s, 4800); } double sec = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); printf("      CPU at 48 kHz, all voices playing: %.2f %% of one core\n", 100 * sec / 20); }
    { Synth s, r; s.configure(44100); r.configure(44100); run(s, 1280); run(r, 1280); s.trigger(0, 60, 120); r.trigger(0, 60, 120); run(s, 1280); run(r, 1280); // values that belong together
      s.hold(true); s.param(PAR_VOL1, 0); check(diff(run(s, 2560), run(r, 2560)) == 0, "hold: the old sound goes on"); s.param(PAR_VOL1, r.base[PAR_VOL1]); s.param(PAR_VOL1 + 1, 40); s.hold(false); s.trigger(1, 60, 120);
      run(s, TW_BLOCK); const bool waits = s.tail != s.head; run(s, 13 * TW_BLOCK); check(waits && s.tail == s.head && !s.notesWait, "hold: a note waits for the blend, then plays");
      s.hold(true); s.param(PAR_VOL1, 0); run(s, 44100 * 2 + 640); check(!s.held && s.layer[0].sent[PAR_VOL1] == 0, "hold: lets go by itself"); }
    printf("%s\n", fails ? "FAILED" : "ALL PASSED"); return fails != 0;
}
