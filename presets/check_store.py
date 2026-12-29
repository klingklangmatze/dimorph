"""A stored sound must be as loud as what was heard between the two kits. Compares every voice between the ends with the stored sound, with and without
the correction of the script (evened in device/presets_template.js). python3 presets/check_store.py <library>    SPDX-License-Identifier: GPL-3.0-only"""
import sys; from make_presets import *; from check_morph import second
L.morph.argtypes = [H, ctypes.c_double]; L.weigh.argtypes = [H, DP]
p = json.loads((HERE / "presets.json").read_text()); V = [dict(zip(p["controls"], v)) for v in p["values"]]
def heard(a, b, st):
    out = {}; late = st >= 128
    for n in a:
        c = C[n]; w = c["message"].split()
        if w[0] not in ("p", "fx"): out[n] = a[n]; continue
        if c["labels"]: out[n] = b[n] if late else a[n]; continue
        if w[0] == "fx" and a["FX Effect Type"] != b["FX Effect Type"]: out[n] = b[n] if b["FX Effect Type"] == int(w[1]) else a[n]; continue
        d = (b[n] - a[n]) * st / 255; out[n] = a[n] + int(np.sign(d) * np.floor(abs(d) + .5))
    return out
def evened(now, a, b, st, ratio):
    now = dict(now); x = st / 255; late = st >= 128; fa, fb = a["FX Effect Type"], b["FX Effect Type"]; both = 1
    if fa != fb:
        other = fa if late else fb; q = (x if late else 1 - x) if other == 0 else np.hypot(x, 1 - x); w = now["FX Effect Dry/Wet"] / 100
        if (fb if late else fa) != 0:
            if other == 0: now["FX Effect Dry/Wet"] = round(100 * w * q)
            else: both = 1 - w + q * w; now["FX Effect Dry/Wet"] = round(100 * q * w / both)
    for v, r in zip(VOICE, ratio):
        g = r * (both if now[v + " Output Send"] else 1); now[v + " Mix Volume"] = int(max(0, min(127, round(now[v + " Mix Volume"] * g))))
    return now
def each(h, kit):   # loudness of every voice at its own hits, and of the groove without the kick
    run(h, 16384); o = []
    for v in range(1, 7): L.trig(h, v, 60, 110); o.append(loud(run(h, 13230)))
    dele(h); return np.array(o)
if __name__ == "__main__":
    r = np.random.default_rng(3); plain, good = [], []
    for k in range(60):
        i, j = r.choice(len(V), 2, replace=False); m = (.6, .4, .75, .25)[k % 4]; st = int(np.rint(m * 255)); bpm = K[i]["bpm"]
        def there(): h = load(V[i], bpm); second(h, V[j]); L.morph(h, m); return h
        h = there(); q = (ctypes.c_double * 6)(); L.weigh(h, ctypes.cast(q, DP)); x = each(h, K[i]); now = heard(V[i], V[j], st)
        plain += list(each(load(now, bpm), K[i]) - x); good += list(each(load(evened(now, V[i], V[j], st, list(q)), bpm), K[i]) - x)
    f = lambda a: "median %+.1f dB, mean distance %.1f dB, a tenth more than %+.1f dB, largest %.1f dB" % (np.median(a), np.abs(a).mean(), np.quantile(a, .9), np.abs(a).max())
    print("stored as it is:", f(plain)); print("corrected:      ", f(good)); print("PASS" if np.abs(good).mean() < 1.2 and np.abs(np.median(good)) < .5 else "FAIL")
