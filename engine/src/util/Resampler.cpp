// Band-limited windowed-sinc resampler (Kaiser beta 9, interpolated polyphase table).
// From Clonk (https://github.com/klingklangmatze/clonk), MIT License, Copyright (c) 2026 kkm, see LICENSES/Clonk-MIT.txt.
#include "Resampler.hpp"
#include <algorithm>
#define _USE_MATH_DEFINES
#include <cmath>
#include <cstring>
#include <map>
#include <mutex>

namespace dimorph
{
namespace
{
double besselI0(double x)
{
    double sum = 1, term = 1;
    for (int k = 1; k < 50; k++)
    {
        term *= (x / (2 * k)) * (x / (2 * k));
        sum += term;
        if (term < 1e-12 * sum)
            break;
    }
    return sum;
}

} // namespace

// ------------------------------------------------------------------ Resampler
void Resampler::configure(double inRate, double outRate)
{
    step = inRate / outRate;
    const double ratio = std::min(1.0, outRate / inRate);
    const double cutoff = ratio * 0.97;                     // fraction of input Nyquist
    half = std::min(64, (int)std::ceil(24.0 / ratio));       // keep the transition band fixed
    static std::mutex m;                                     // tables are shared between instances
    static std::map<std::pair<long, long>, std::shared_ptr<const std::vector<float>>> cache;
    std::lock_guard<std::mutex> l(m);
    auto key = std::make_pair(std::lround(inRate * 100), std::lround(outRate * 100));
    auto it = cache.find(key);
    if (it != cache.end())
    {
        table = it->second;
        reset();
        return;
    }
    const double beta = 9.0;
    const double i0b = besselI0(beta);
    auto t = std::make_shared<std::vector<float>>((size_t)(kPhases + 1) * 2 * half, 0.0f);
    for (int p = 0; p <= kPhases; p++)
    {
        const double frac = (double)p / kPhases;
        double sum = 0;
        std::vector<double> h(2 * half);
        for (int jj = 0; jj < 2 * half; jj++)
        {
            const int j = jj - half + 1;
            const double tau = j - frac; // distance of tap j from the read position
            const double x = std::abs(tau) / half;
            const double w = x < 1.0 ? besselI0(beta * std::sqrt(1 - x * x)) / i0b : 0.0;
            const double a = M_PI * cutoff * tau;
            const double s = tau == 0 ? 1.0 : std::sin(a) / a;
            h[jj] = cutoff * s * w;
            sum += h[jj];
        }
        for (int jj = 0; jj < 2 * half; jj++) // unity DC gain for every phase
            (*t)[(size_t)p * 2 * half + jj] = (float)(h[jj] / sum);
    }
    table = t;
    cache[key] = t;
    reset();
}

void Resampler::reset()
{
    std::memset(hist, 0, sizeof hist);
    for (int& q : quiet) q = kRing;
    histPos = 0;
    available = 2 * half; // zeros of history, read position half a filter behind the newest needed tap
    t = 0.0;
}

void Resampler::push(const float* x, int groups)
{
    for (int g = 0; g < groups; g++, x += kGroup)
    {
        const bool sound = x[0] != 0 || x[1] != 0 || x[2] != 0 || x[3] != 0;
        quiet[g] = sound ? 0 : std::min(quiet[g] + 1, kRing);
        std::memcpy(hist[g][histPos], x, sizeof hist[g][0]);
        std::memcpy(hist[g][histPos + kRing], x, sizeof hist[g][0]);
    }
    histPos = (histPos + 1) & (kRing - 1);
    available++;
}

namespace
{
// N groups side by side: their sums do not wait for each other. Four channels fit one vector on every processor.
typedef float Four __attribute__((vector_size(16)));
template <int N> void filter(const float (*const* x)[4], const float* h, int taps, float (*acc)[4])
{
    Four s[N] = {};
    for (int j = 0; j < taps; j++)
    {
        const Four k = { h[j], h[j], h[j], h[j] };
        for (int g = 0; g < N; g++)
        {
            Four v;
            std::memcpy(&v, x[g][j], sizeof v);
            s[g] += v * k;
        }
    }
    std::memcpy(acc, s, sizeof s);
}
} // namespace

void Resampler::pull(float* out, int groups)
{
    const long base = (long)t; // t >= 0
    const double pp = (t - base) * kPhases;
    const int p = (int)pp, taps = 2 * half;
    const float mix = (float)(pp - p);
    const float *h0 = &(*table)[(size_t)p * taps], *h1 = h0 + taps;
    const int start = (histPos - (int)available + (int)base) & (kRing - 1); // oldest sample that is still needed
    const float(*x[kGroups])[kGroup];
    int which[kGroups], n = 0;
    for (int g = 0; g < groups; g++)
        if (quiet[g] < taps + 2) { which[n] = g; x[n++] = &hist[g][start]; }
    std::memset(out, 0, sizeof(float) * kGroup * groups);
    if (n)
    {
        float h[128], acc[kGroups][kGroup];
        for (int j = 0; j < taps; j++) h[j] = h0[j] + mix * (h1[j] - h0[j]);
        (n == 1 ? filter<1> : n == 2 ? filter<2> : n == 3 ? filter<3> : filter<4>)(x, h, taps, acc);
        for (int k = 0; k < n; k++) std::memcpy(out + kGroup * which[k], acc[k], sizeof acc[k]);
    }
    t += step;
    const long drop = (long)t; // input that is no longer needed
    t -= drop;
    available -= drop;
}

} // namespace dimorph
