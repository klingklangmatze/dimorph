// Dimorph: one instance of the drum synth, fed from any thread, calculated in the audio thread.
// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include "tw_engine.h"
#include "util/Resampler.hpp"
#include <atomic>
#include <cmath>
#include <cstdint>
#include <memory>

namespace dimorph
{
class Synth
{
  public:
    static constexpr int kOutputs = 16; // stereo mix, then a stereo pair for each of the six voices and for the effect
    Synth();
    ~Synth();
    // any thread except the audio thread; callers from different threads must not overlap (see lock in the Max object)
    void param(int par, int value);
    void veloTarget(int voice, int target);
    void lfoTarget(int voice, int targetVoice, int target); // targetVoice 0..5
    void fx(int type, int index, int value);                // type 1..5; every effect keeps its own four values
    // Morph: moves every parameter from its own value towards a second kit. As in the firmware the modulation targets stay.
    static constexpr int kMorphSize = 256 + TW_FX_TYPES * 4;
    void morphKit(int slot, int value) { if (slot >= 0 && slot < kMorphSize) kitB[slot].store(value); } // slot: parameter, or 256 + 4 * effect + knob; -1 = stays
    void morphOn(bool on) { hasB.store(on); newB.store(true); } // after the kit is complete
    void morph(double amount) { morphTo.store(!(amount > 0) ? 0 : amount >= 1 ? 255 : (int)std::lround(amount * 255)); } // 0..1
    // Many values that belong together, a whole kit: hold(true), the values, hold(false). Until then the old sound goes on, then all
    // arrives at once in one blend; notes in this moment (9 ms) wait for its end, so that they start clean. Lets go by itself after 2 s.
    void hold(bool on) { if (on) held.store(true); else { together.store(true); held.store(false); fresh.store(1); } }
    void noteMap(int voice, int note);                      // voice 0..6
    void keysMode(bool on) { keys.store(on); }              // off: note map, on: selected voice, chromatic
    void inMix(int voice, bool on) { if (voice >= 0 && voice < 7) { mixOn[voice].store(on); fresh.store(1); } } // 6 = effect; off: only at its own output
    void soloVoices(int mask) { solo.store(mask & 127); } // bit for each of the 7 voices; 0: no solo
    void muteVoices(int mask) { mute.store(mask & 127); }
    // How loud each of the 6 voices is now, compared with the sound that stays when the present state is stored as one kit.
    // Between two kits with different waves or filters two engines sound together, a stored kit is only one of them.
    void weigh(double ratio[6]) const;
    void loudness(bool ofB, double rms[6]) const; // of one of the two kits alone: each voice struck once
    void selectVoice(int v) { if (v >= 0 && v < TW_VOICES) selected.store(v); }
    void noteOn(int note, int velocity);
    void trigger(int voice, int note, int velocity);
    void gainDb(double db);
    // audio configuration; not while process() runs
    void configure(double sampleRate);
    int latencySamples() const { return latency; }
    // audio thread
    void tempo(double bpm) { bpmNow = (float)bpm; }
    void process(double* const* outs, long n);  // kOutputs channels
    void process(double* l, double* r, long n); // mix only

  private:
    // Changes never jump: the engine goes on with the old values beside the new ones for a moment, and the outputs are blended.
    // Morph: what is chosen from a list (waves, filters, effect, routing) cannot lie in between. So while the fader is between
    // the ends two engines play, layer 0 with the choices of the own kit and layer 1 with those of the second kit. All other
    // values are the same in both, and the fader blends the outputs. A layer at zero is switched off.
    static constexpr int kFade = 4, kSwitch = 12, kGlide = 24; // blocks per blend, also for another wave, filter or effect; morph steps (of 255) per blend
    struct Layer
    {
        void *state, *old; // old: the same engine before the last change
        bool on = false, fading = false, mix[7];
        int sent[256], next[256], velo[6] = {}, lfo[6] = {};
        alignas(16) int16_t block[TW_BLOCK * 2], was[TW_BLOCK * 2];
        const int16_t* pair(int c, bool before) const { return c ? tw_engine_tap(before ? old : state, c - 1) : before ? was : block; }
    };
    int blend(int slot, int own) const
    {
        const int b = second ? kitB[slot].load(std::memory_order_relaxed) : -1;
        return b >= 0 ? own + (int)std::lround((b - own) * (morphStep / 255.0)) : own;
    }
    std::unique_ptr<Synth> twin() const;
    void strike(double energy[6]);
    void want(int which);
    bool twoNeeded() const;
    bool differs(const Layer& l) const;
    void change(Layer& l);
    void start(Layer& l, const Layer& from);
    void look(bool hits);
    void renderBlock();
    void run(double* const* outs, int channels, long n);
    struct Hit { uint8_t voice, note, vel; };
    static constexpr unsigned kRing = 256;
    Layer layer[2];
    std::atomic<int> base[256], fxBase[TW_FX_TYPES][4], kitB[kMorphSize], morphTo{ 0 };
    std::atomic<bool> hasB{ false }, newB{ false };
    std::atomic<int> veloT[6], lfoT[6];
    std::atomic<bool> held{ false }, together{ false };
    std::atomic<uint32_t> fresh{ 1 }; // anything set since the last look
    // audio thread
    int morphStep = 0, fadePos = 0, fadeLen = 0, heldFor = 0;
    bool notesWait = false;
    int lastHat = 5;
    float part = 0, partTo = 0; // of layer 1
    bool second = false;
    Hit ring[kRing];
    std::atomic<unsigned> head{ 0 }, tail{ 0 };
    std::atomic<int> map[TW_VOICES];
    std::atomic<bool> keys{ false }, mixOn[7];
    std::atomic<int> selected{ 0 }, solo{ 0 }, mute{ 0 };
    std::atomic<float> gain{ 1.0f };
    float gainNow = 1.0f, bpmNow = 120.0f;
    double dcIn[kOutputs] = {}, dcOut[kOutputs] = {}, dcR = 0.9993; // the outputs of the hardware are AC coupled, too
    alignas(16) int16_t blended[kOutputs / 2][TW_BLOCK * 2];
    int pos = TW_BLOCK;
    bool resample = false;
    int latency = 0;
    const int16_t* source[kOutputs / 2];
    Resampler rs;
};
} // namespace dimorph
