"""Gives drum 2, drum 3, snare, cymbal/clap and hats an LFO where the kit has none, so that a pattern moves by itself.
The depth is measured, not guessed: it grows until 16 equal hits differ clearly but not much. SPDX-License-Identifier: GPL-3.0-only"""
import make_presets as M, numpy as np
from kits import LW, SY
WAVE = ["tri", "sin", "rnd", "up", "tri", "dn", "rnd", "sin"]; RATE = ["2/1", "1/1", "1/2", "4/1", "1/3", "1/1", "2/1", "1/2"]
DEPTH = [6, 10, 15, 21, 28, 36, 46, 58, 72]
def aims(kit, v):
    d = kit["voices"][v]; filt = d["Filter Type"] != 7 and d["Filter Freq"] > 4; out = []
    if v == 5: out = ["Filt Freq", "Decay" if d["_ch"] > 5 else "Pan", "Pan", "Filt Freq", "Coarse"]   # a very short hat would vanish
    elif v == 4: out = ["Filt Freq", "Decay", "Pan", "Filt Reso"] if d.get("Amp EG Repeat", 0) >= 2 else ["Filt Freq", "Decay", "FM1 Gain", "Pan"]
    elif v == 3: out = ["Filt Freq", "Decay", "Mix", "Trans Vol" if d["Transient Volume"] > 40 else "Filt Freq", "Noise"]
    else: out = ["Decay", "Filt Freq" if filt else "Coarse", "Pan", "FM Amt" if d["FM Amount"] > 30 else "Decay", "Coarse"]
    return [a for a in out if filt or not a.startswith("Filt")]
def hits(kit, v):
    val = M.values(kit); val["FX Effect Type"] = 0; h = M.load(val, kit["bpm"]); M.run(h, 8192); step = int(60 / kit["bpm"] / 2 * M.SR); out = []
    for i in range(16):
        M.L.trig(h, v, 60, 100); x = M.run(h, step); e = (x ** 2).sum(0); c = np.cumsum(e); f, p = M.sig.welch(x.mean(0) + 1e-9, M.SR, nperseg=2048)
        out.append((10 * np.log10(c[-1] / 1e2 + 1e-9), np.log2((f * p).sum() / p.sum() + 20), np.log2(np.searchsorted(c, .95 * c[-1]) + 200), 10 * np.log10(((x[0] ** 2).sum() + 1e-6) / ((x[1] ** 2).sum() + 1e-6))))
    M.dele(h); return np.array(out).std(0) / (1.1, .16, .22, 1.8)       # 1 = clearly audible: 1.1 dB, a sixth of an octave, 16 % in length, 1.8 dB left to right
def move(kit, n):
    """n: number of the kit; returns what was added"""
    kit["vol"] = [90] * 6; done = []
    for v in range(1, 6):
        d = kit["voices"][v]
        if d["LFO Amount"]: continue
        a = aims(kit, v); still = np.linalg.norm(hits(kit, v)); best = None
        for t in range(len(a)):
            q = n + 2 * v + t; d.update({"LFO Target": a[(n + v + t) % len(a)], "LFO Wave": LW[WAVE[(q + q // 8) % 8]], "LFO Sync": SY[RATE[(q * 3 + v) % 8]], "LFO Rate": 0, "LFO Voice": None, "LFO Retrig": 0})
            for x in DEPTH:
                d["LFO Amount"] = x; m = hits(kit, v); s = np.linalg.norm(m)
                if m[0] > 2.6 or s > 3: break                             # too much: another target
                if s >= max(1.05, still + .6): best = dict(d); break
            if best: break
        if best: d.update(best); done.append((M.VOICE[v], d["LFO Target"], d["LFO Amount"], round(float(s), 2)))
        else: d["LFO Amount"] = 0; d["LFO Target"] = "Off"
    return done
