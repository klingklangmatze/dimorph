"""Sorts every sound of every kit by type, for the list of single sounds. Writes "kinds" into presets.json and official.json: six digits for each
kit, one for each voice. python3 presets/kinds.py <shared library>     SPDX-License-Identifier: GPL-3.0-only"""
from make_presets import *
TYPES = ["Kicks", "Bass", "Toms", "Percussion", "Synths", "Pads", "Snares", "Claps", "Cymbals", "Hats"]
def kind(val, bpm, v, told):
    if v == 3: return 6
    if v == 4: return 7 if val["Cymbal Amp EG Repeat"] >= 2 or (val["Cymbal Transient Wave"] == 9 and val["Cymbal Transient Volume"] >= 20) else 8
    if v == 5: return 9
    if v == 0: return 0
    x = solo(val, bpm, v, v, SR * 4); f, q = sig.welch(x.mean(0) + 1e-9, SR, nperseg=8192); low = q[f < 200].sum() / q.sum(); ln = ms(x); c = centroid(x)
    if told == "synth": return 5 if ln > 800 else 4
    if told == "bass" or (not told and low > .8 and c < 130 and ln > 330): return 1
    if not told and ln > 700: return 5 if low < .8 else 1
    return 2 if c < 330 and ln > 130 else 3
if __name__ == "__main__":
    import collections
    for file in ("presets.json", "official.json"):
        if not (HERE / file).exists(): continue
        p = json.loads((HERE / file).read_text()); p["kinds"] = []; own = file == "presets.json"
        for i, v in enumerate(p["values"]):
            val = dict(zip(p["controls"], v)); p["kinds"].append("".join(str(kind(val, K[i]["bpm"] if own else 125, n, K[i]["voices"][n].get("_kind") if own else None)) for n in range(6)))
        (HERE / file).write_text(json.dumps(p)); n = collections.Counter("".join(p["kinds"])); print(file, {TYPES[int(k)]: n[k] for k in sorted(n)})
