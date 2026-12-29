"""Morph must not jump: plays all voices at 33 fader positions and compares the loudness in seven bands from one position to the next.
python3 presets/check_jumps.py <shared library>     SPDX-License-Identifier: GPL-3.0-only"""
import sys; from make_presets import *; from check_morph import second
L.morph.argtypes = [H, ctypes.c_double]; p = json.loads((HERE / "presets.json").read_text()); V = [dict(zip(p["controls"], v)) for v in p["values"]]
E = [30, 120, 300, 800, 2000, 5000, 10000, 20000]; NF = 30000; fr = np.fft.rfftfreq(NF, 1 / SR); B = [(fr >= a) & (fr < b) for a, b in zip(E, E[1:])]
def bands(i, j, m):
    h = load(V[i], 120); second(h, V[j]); L.morph(h, m); run(h, 9000)
    for v in range(7): L.trig(h, v, 60, 100); x = run(h, 4000) if v == 0 else np.hstack([x, run(h, 4000 if v < 6 else 6000)])
    dele(h); f = (np.abs(np.fft.rfft(x, axis=1)) ** 2).sum(0); return 10 * np.log10(np.array([f[b].sum() for b in B]) + 1e-1)
if __name__ == "__main__":
    r = np.random.default_rng(7); mid, rest, big = [], [], []
    for _ in range(40):
        i, j = r.choice(len(V), 2, replace=False); X = np.array([bands(i, j, k / 32) for k in range(33)]); lim = X.max() - 40; d = np.abs(np.diff(np.maximum(X, lim), axis=0)).max(1)
        mid.append(d[15:17].max()); rest.append(np.sort(np.delete(d, [15, 16]))[-2:].mean()); k = int(d.argmax()); big.append((round(float(d[k]), 1), k / 32, p["presets"][i], p["presets"][j]))
    print("largest step, median over 40 pairs: in the middle %.1f dB, elsewhere %.1f dB; pairs with more than 6 dB in the middle: %d, elsewhere: %d" % (np.median(mid), np.median(rest), sum(m > 6 for m in mid), sum(m > 6 for m in rest))); print(sorted(big, reverse=True)[:6])
