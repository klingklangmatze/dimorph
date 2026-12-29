"""Drum 2 and drum 3 of the first 100 kits are either a deep bass or a drum, never a chord, a stab or a lead; the other 50 are synths, a few
cents out of tune against each other. A bass has at least 75 % of its
energy below 200 Hz; a drum is short, or a low tom. python3 presets/check_low.py <shared library>     SPDX-License-Identifier: GPL-3.0-only"""
import sys; from make_presets import *
p = json.loads((HERE / "presets.json").read_text()); bad = []; count = {"bass": 0, "drum": 0, "synth": 0}; both = 0; quiet = []
for i, (n, v) in enumerate(zip(p["presets"], p["values"])):
    val = dict(zip(p["controls"], v)); kinds = []
    for d in (1, 2):
        x = solo(val, K[i]["bpm"], d, d, SR * 4); f, q = sig.welch(x.mean(0), SR, nperseg=8192); low = q[f < 200].sum() / q.sum(); ln = ms(x); c = centroid(x)
        told = K[i]["voices"][d].get("_kind"); kind = told or ("bass" if low > .8 and c < 130 else "drum"); kinds.append(kind); count[kind] += 1; pk = np.abs(x).max()
        ok = low > .75 if kind == "bass" else ln < 330 or (low > .5 and ln < 720)
        if kind == "synth": cents = abs(val["Drum 2 Osc Fine"] - val["Drum 3 Osc Fine"]) / 1.26; ok = 100 <= i < 150 and 8 <= cents <= 34 and 60 < c < 2500
        elif 100 <= i < 150: ok = False
        if not ok: bad.append((n, f"Drum {d + 1}", kind, round(low, 2), round(ln), round(c)))
        if pk < .04: quiet.append((n, f"Drum {d + 1}", round(pk, 3)))
        if "-v" in sys.argv: print(f"{n:18} Drum {d + 1} {kind} {ln:5.0f} ms  below 200 Hz {low * 100:3.0f} %  centroid {c:5.0f} Hz  peak {pk:.2f}")
print("FAIL" if bad else "PASS", len(p["presets"]), "kits;", count, bad, "quiet:", quiet)
