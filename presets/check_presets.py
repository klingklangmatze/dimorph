"""Every kit is silent without notes, and sounds the same whether it is loaded fresh or after another kit.
python3 presets/check_presets.py <shared library>     SPDX-License-Identifier: GPL-3.0-only"""
import sys; from make_presets import *
p = json.loads((HERE / "presets.json").read_text()); idle = []; bad = []
def apply(h, val):
    lv, lt = [0] * 6, [0] * 6
    for n, v in val.items():
        cmd, *a = C[n]["message"].split(); a = [int(x) for x in a]
        if cmd == "p": L.par(h, a[0], a[1] + v)
        elif cmd == "fx": L.fx(h, a[0], a[1], v)
        elif cmd == "velotarget": L.velo(h, a[0], v)
        elif cmd == "lfovoice": lv[a[0]] = v
        elif cmd == "lfotarget": lt[a[0]] = v
    for i in range(6): L.lfo(h, i, lv[i], lt[i])
if __name__ == "__main__":
    one = L.mk(float(SR)); worst = 0
    for i, (n, v) in enumerate(zip(p["presets"], p["values"])):
        val = dict(zip(p["controls"], v)); val.update({f"{x} LFO Amount": 0 for x in VOICE})   # LFOs run freely, their phase differs
        bpm = K[i]["bpm"]
        h = load(val, bpm); q = np.abs(run(h, SR * 2)[:, SR:]).max(); idle.append(q)
        if q > 2e-3: bad.append((n, "idle", q))
        L.tempo(one, bpm); apply(one, val); run(one, SR * 12)      # let the previous kit ring out
        for s in (0, 1, 2, 3, 4, 6): L.trig(h, s, 60, 110); L.trig(one, s, 60, 110); 
        a, b = loud(run(h, SR)), loud(run(one, SR)); worst = max(worst, abs(a - b))
        if abs(a - b) > 3: bad.append((n, "fresh/after", round(a, 1), round(b, 1)))
        dele(h)
    print("FAIL" if bad else "PASS", len(idle), "kits; idle max %.2g; largest level difference after switching %.1f dB" % (max(idle), worst), bad)
