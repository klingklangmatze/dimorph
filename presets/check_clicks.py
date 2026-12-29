"""Clicks while values change. A ringing, quiet-at-the-top tone (sine or low-passed) has almost nothing above 9 kHz, so whatever
appears there while a value moves is a click. Reports the loudest one in dB below the tone.
python3 presets/check_clicks.py <shared library>     SPDX-License-Identifier: GPL-3.0-only"""
import re, sys; from make_presets import *; from check_morph import second
L.morph.argtypes = [H, ctypes.c_double]
n = np.arange(-64, 65); hp = -np.sinc(2 * 9000 / SR * n) * 2 * 9000 / SR; hp[64] += 1; hp *= np.blackman(129)
def top(x): return np.convolve(x.mean(0), hp, "same")
DEF = {k: int(c["start"]) for k, c in C.items() if c["on_pages"] and re.match(r"(p|fx|velotarget|lfovoice|lfotarget)\b", c["message"])}
TONE = {}
for v, nm in enumerate(("Drum 1", "Drum 2", "Drum 3", "Snare", "Cymbal", "Hats")):
    TONE[nm] = {k: x for k, x in {f"{nm} Osc Wave": 0, f"{nm} Osc Coarse": -20, f"{nm} Osc Mix": 0, f"{nm} Osc Noise": 0, f"{nm} Amp EG Decay": 127, f"{nm} Amp EG Attack": 0, f"{nm} Amp EG Slope": 64, f"{nm} Amp EG Repeat": 0, f"{nm} Pitch EG Amount": 0, f"{nm} FM Amount": 0,
        f"{nm} FM Gain 1": 0, f"{nm} FM Gain 2": 0, f"{nm} Transient Volume": 0, f"{nm} Mix Drive": 0, f"{nm} Mix S.Rate": 127, f"{nm} Mix Volume": 80, f"{nm} Filter Freq": 70, f"{nm} Filter Reso": 40, f"{nm} Filter Type": 0, f"{nm} Filter Drive": 0, f"{nm} LFO Amount": 0, "Open Hat Amp EG Decay": 127, "Closed Hat Amp EG Decay": 127}.items() if k in DEF}
def sweep(nm, kit, other, steps=30, gap=882):   # like a fader in Live: a new position every 20 ms
    v = {"Hats": 6}.get(nm, list(TONE).index(nm)); out = []
    for m in (0, 1):
        h = load(kit, 120); second(h, other); run(h, 8192); L.trig(h, v, 60, 110); run(h, 6000); o = []
        for q in range(steps): 
            if m: L.morph(h, (q + 1) / steps)
            o.append(run(h, gap))
        dele(h); out.append(np.hstack(o))
    still, moved = out; e = lambda x: np.convolve(top(x) ** 2, np.ones(64) / 64, "same")
    return 10 * np.log10((e(moved)[200:-200].max() + 1e-14) / ((still ** 2).mean() + 1e-14)), 10 * np.log10((e(still)[200:-200].max() + 1e-14) / ((still ** 2).mean() + 1e-14))
if __name__ == "__main__":
    r = []
    for nm, tone in TONE.items():
        kit = {**DEF, **tone, f"{nm} Output Send": 1, "FX Effect Type": 4, "FX Effect Dry/Wet": 30}
        targets = {"Filter Freq": 100, "Filter Reso": 100, "Filter Type": 6, "Filter Drive": 60, "Osc Wave": 1, "Osc Coarse": -8, "Osc Fine": 40, "Mix Volume": 20, "Mix Pan": 40, "Mix Drive": 40, "Amp EG Decay": 90, "Output Send": 0, "FM Amount": 40, "FM Gain 1": 40, "LFO Amount": 60, "Osc Mix": 60}
        for t, x in targets.items():
            k = f"{nm} {t}"
            if k in DEF: r.append((*sweep(nm, kit, {**kit, k: x}), k))
        for t, x in (("FX Effect Type", 1), ("FX Effect Type", 5), ("FX Effect Dry/Wet", 90), ("FX Delay Time", 40), ("FX Delay Feedback", 100)): r.append((*sweep(nm, kit, {**kit, t: x}), nm + " / " + t))
        p = json.loads((HERE / "presets.json").read_text())
    r.sort(reverse=True)
    for a, b, k in sorted((x for x in r if x[0] > x[1] + 3), reverse=True, key=lambda x: x[0])[:14]: print("%6.1f dB (without moving %6.1f)  %s" % (a, b, k))
    print("median %.1f dB, louder than -50 dB: %d of %d" % (np.median([a for a, b, k in r]), sum(a > -50 and a > b + 6 for a, b, k in r), len(r)))
