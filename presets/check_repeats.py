"""Clicks when a voice is struck again while it still sounds. Compares the energy above 9 kHz around each repeated note with the same
note struck from silence and with the sound just before, for a long low tone on every voice and for all presets.
python3 presets/check_repeats.py <shared library>     SPDX-License-Identifier: GPL-3.0-only"""
import sys; from check_clicks import *
env = lambda x: np.convolve(top(x) ** 2, np.ones(64) / 64, "same")
db = lambda a: 10 * np.log10(a + 1e-14)
def repeats(kit, v, note, gaps):
    h = load(kit, 120); run(h, 8192); L.trig(h, v, note, 110); first = run(h, 6000); dele(h)
    h = load(kit, 120); run(h, 8192); o = []
    for g in gaps: L.trig(h, v, note, 110); o.append(run(h, g))
    x = np.hstack(o); dele(h); e = env(x); level = (x ** 2).mean(); p = np.cumsum([0] + gaps[:-1])
    fresh = env(np.hstack([np.zeros((2, 200)), first]))[100:700].max()
    worst, base = max(((e[max(0, q - 100):q + 500].max(), max(fresh, e[max(0, q - 1100):q - 100].max())) for q in p[1:]), key=lambda z: z[0] / (z[1] + 1e-10))
    return worst / (level + 1e-14), base / (level + 1e-14), np.abs(x).max(), np.abs(first).max()
if __name__ == "__main__":
    GAPS = [5513, 5531, 2757, 2801, 1378, 1391, 5519, 2767, 1409, 4001]
    bad = n = 0
    for nm, tone in TONE.items():
        for fx in (0, 1):
            v = {"Hats": 6}.get(nm, list(TONE).index(nm)); a, b, *_ = repeats({**DEF, **tone, f"{nm} Output Send": fx, "FX Effect Type": 0}, v, 60, GAPS)
            print("%-7s fx %d  repeated %6.1f dB  from silence %6.1f dB" % (nm, fx, db(a), db(b))); n += 1; bad += db(a) > db(b) + 3 and db(a) > -50
    print("audible clicks: %d of %d" % (bad, n))
    # all presets: does a repeated note bring more above 9 kHz than the same note from silence?
    p = json.loads((HERE / "presets.json").read_text()); r = []; clip = 0
    for name, row in zip(p["presets"], p["values"]):
        for v in range(7):
            a, b, top_all, top_one = repeats(dict(zip(p["controls"], row)), v, 60, GAPS); r.append((db(a) - db(b), db(a), name, v)); clip += top_all > .99 > top_one
    r.sort(reverse=True); print("presets: more than 6 dB above the first strike and the sound before, and louder than -40 dB: %d of %d; full scale only when repeated: %d" % (sum(x[0] > 6 and x[1] > -40 for x in r), len(r), clip))
    for x in [x for x in r if x[1] > -40][:10]: print("  %5.1f dB more, %6.1f dB  %s voice %d" % x)
