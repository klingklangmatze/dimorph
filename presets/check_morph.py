"""Morph between factory kits: no blend may be much louder than the kits themselves, or clip.
python3 presets/check_morph.py <shared library> [demo.wav]     SPDX-License-Identifier: GPL-3.0-only"""
import sys; from make_presets import *
L.morph.argtypes = [H, ctypes.c_double]; L.morphkit.argtypes = [H, I, I]; L.morphon.argtypes = [H, I]
p = json.loads((HERE / "presets.json").read_text()); V = [dict(zip(p["controls"], v)) for v in p["values"]]; N = len(V)
def second(h, val):
    for n, v in val.items():
        k, *a = C[n]["message"].split(); a = [int(x) for x in a]
        if k == "p": L.morphkit(h, a[0], v + a[1])
        elif k == "fx": L.morphkit(h, 256 + 4 * a[0] + a[1], v)
    L.morphon(h, 1)
def play(i, j, amount, bars=1):   # amount: function of the time 0..1
    h = load(V[i], K[i]["bpm"]); second(h, V[j]); L.morph(h, amount(0)); run(h, 8192); step = 60 / K[i]["bpm"] / 4 * SR; rows = G[K[i]["groove"]].split("|"); out = []; pos = 0
    for q in range(16 * bars):
        L.morph(h, amount(q / (16 * bars)))
        for s, r in enumerate(rows):
            if r[q % 16] != ".": L.trig(h, s, 60, 112 if r[q % 16] == "x" else 72)
        e = int((q + 1) * step); out.append(run(h, e - pos)); pos = e
    dele(h); return np.hstack(out)
if __name__ == "__main__":
    r = np.random.default_rng(1); worst = []; base = loud(play(0, 1, lambda t: 0))
    for _ in range(120):
        i, j = r.choice(N, 2, replace=False); ends = max(loud(play(i, j, lambda t: 0)), loud(play(i, j, lambda t: 1)))
        for m in (.25, .5, .75): x = play(i, j, lambda t: m); worst.append((loud(x) - ends, np.abs(x).max(), p["presets"][i], p["presets"][j], m))
    worst.sort(reverse=True, key=lambda w: w[0]); print("louder than both kits, dB:", [(round(w[0], 1),) + w[2:] for w in worst[:6]]); pk = sorted(worst, key=lambda w: -w[1])[:3]; print("peaks:", [(round(w[1], 2),) + w[2:] for w in pk])
    print("median", round(np.median([w[0] for w in worst]), 1), "dB; more than +3 dB:", sum(w[0] > 3 for w in worst), "of", len(worst))
    if len(sys.argv) > 2:
        ix = p["presets"].index; parts = []; t0 = 0
        for a, b in (("Minor Smoke", "Planet Core"), ("Warehouse", "Robot Funk"), ("Iron Depth", "Heavy Twins")):
            y = play(ix(a), ix(b), lambda t: min(1, max(0, (t - .125) / .75)), 8); print(a, "->", b, "at %d:%02d" % divmod(t0 / SR, 60)); parts += [y, np.zeros((2, SR // 2))]; t0 += y.shape[1] + SR // 2
        y = np.hstack(parts); w = wave.open(sys.argv[2], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y / max(1, np.abs(y).max() / .95), -1, 1).T * 32767).astype("<i2").tobytes()); w.close()
