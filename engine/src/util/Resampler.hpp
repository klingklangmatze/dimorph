#pragma once
#include <memory>
#include <vector>

namespace dimorph
{
// All outputs of one instance at once: they share the read position, so the filter is worked out only once per frame.
// Groups of four channels that have been silent for the length of the filter cost nothing.
class Resampler
{
  public:
    static constexpr int kChannels = 16, kGroup = 4, kGroups = kChannels / kGroup;
    void configure(double inRate, double outRate); // main thread
    void reset();
    void push(const float* frame, int groups);     // kChannels values
    bool canPull() const { return (long)t + 2 * half <= available; } // taps needed: floor(t) .. floor(t) + 2 * half - 1
    void pull(float* frame, int groups);
    int halfTaps() const { return half; }

  private:
    static constexpr int kPhases = 512, kRing = 256;  // the ring is mirrored
    std::shared_ptr<const std::vector<float>> table; // (kPhases + 1) * 2 * half, shared per rate pair
    int half = 24, histPos = 0;
    int quiet[kGroups]{};   // frames since the last sound
    alignas(64) float hist[kGroups][2 * kRing][kGroup]{};
    double step = 1.0;      // input samples per output sample
    double t = 0.0;         // read time relative to the oldest needed input
    long available = 0;     // input samples pushed and not yet discarded
};

} // namespace dimorph
