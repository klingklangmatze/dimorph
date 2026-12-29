"""Clicks when the dice are thrown or a kit is chosen while a pattern plays: the same change once value by value, as it was up to 0.33, and once
between hold 1 and hold 0. Compared is the loudest millisecond above 5 kHz with the same moment of the old and of the new kit alone.
python3 presets/check_hold.py <shared library>     SPDX-License-Identifier: GPL-3.0-only"""
import subprocess, sys; from make_presets import *
L.hold.argtypes = [H, ctypes.c_int]
got = json.loads(subprocess.run(["node", HERE.parent / "engine/tests/roll_kits.js"], capture_output=True, text=True, check=True).stdout); names = json.loads((HERE / "presets.json").read_text())["controls"]
b, a = sig.butter(4, 5000 / (SR / 2), "high")
def send(h, n, v, val):
    cmd, *q = C[n]["message"].split(); q = [int(x) for x in q]
    if cmd == "p": L.par(h, q[0], q[1] + v)
    elif cmd == "fx": L.fx(h, q[0], q[1], v)
    elif cmd == "velotarget": L.velo(h, q[0], v)
    else: o = VOICE[q[0]]; L.lfo(h, q[0], val[f"{o} LFO Voice"], val[f"{o} LFO Target"])
def top(x): return np.sqrt(np.convolve(np.square(sig.lfilter(b, a, x)).mean(0), np.ones(44) / 44, "same") + 1e-12)
def play(first, then, how, at, offset, hit=False):
    h = load(first, 125); run(h, 4096); out = []; keys = [k for k in names if first[k] != then[k]]; size = max(1, -(-len(keys) // 12))
    for step in range(8):   # sixteenths; the change comes in the fifth
        for v in ((0, 5), (5,), (1, 5), (6, 2), (0, 3), (5,), (1, 6), (5,))[step]: L.trig(h, v, 60, 110)
        if step != at: out.append(run(h, 5120)); continue
        out.append(run(h, offset)); left = 5120 - offset
        if how == "all":
            L.hold(h, 1)
        if how:
            for vol in ((40, None) if how else ()):     # the dice try twice: first with a wrong level
                for i in range(0, len(keys), size):
                    for k in keys[i:i + size]: send(h, k, min(127, then[k] + vol) if vol and "Mix Volume" in k else then[k], then)
                    out.append(run(h, 32)); left -= 32
                if vol: out.append(run(h, 640)); left -= 640   # meanwhile the device measures the loudness
        if how == "all": L.hold(h, 0)
        if hit: L.trig(h, 1, 60, 110)   # the voice is played at once
        out.append(run(h, left))
    dele(h); return np.hstack(out)
def one(job):
    q, x, y, hit = job; A, B = dict(zip(names, x)), dict(zip(names, y))
    if hit: B = {k: (B if k.startswith("Drum 2") else A)[k] for k in A}   # the dice of one voice
    off = 640 + 32 * (37 * q % 80); at = 4 * 5120 + off; w = range(at - 64, at + 2400)
    ra, rb = top(play(A, B, None, 4, off, hit)), top(play(B, B, None, 4, off, hit)); own = np.maximum(ra, rb)[w.start - 800:w.stop + 1600].max(); r = []
    for how in ("one", "all"): m = top(play(A, B, how, 4, off, hit))[w.start:w.stop]; r.append((20 * np.log10(m / (own + 3e-4))).max())
    return r
if __name__ == "__main__":
    from multiprocessing import Pool
    for hit, what in ((False, "whole kit"), (True, "one voice, played at once")):
        with Pool(2) as p: r = np.array(p.map(one, [(q, x, y, hit) for q, (n, s, x, y) in enumerate(got)]))
        for v, k in zip(r.T, ("value by value", "with hold")): print("%-26s %-15s median %.1f dB, worst %.1f dB, more than 6 dB above both kits: %d of %d" % (what, k, np.median(v), v.max(), (v > 6).sum(), len(v)))
