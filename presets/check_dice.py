"""What the dice make: how much each voice changes, how often one is silent, and whether every kick is still a kick.
python3 presets/check_dice.py <shared library>     SPDX-License-Identifier: GPL-3.0-only"""
import subprocess, sys; from make_presets import *
got = json.loads(subprocess.run(["node", HERE.parent / "engine/tests/roll_kits.js"], capture_output=True, text=True, check=True).stdout); names = json.loads((HERE / "presets.json").read_text())["controls"]
def feat(x): return np.array([loud(x), 12 * np.log2(centroid(x) + 20), 12 * np.log2(ms(x) + 5)])
rows = {1: [], 2: [], 3: []}; silent = {1: 0, 2: 0, 3: 0}; badkick = []
for n, s, a, b in got:
    A, B = dict(zip(names, a)), dict(zip(names, b))
    for v in range(6):
        x, y = solo(A, 125, v, v), solo(B, 125, v, v)
        if loud(y) < -50: silent[s] += 1; continue
        rows[s].append([v, *np.abs(feat(x) - feat(y))])
        if v == 0:
            z = y[0]; body = z[int(.06 * SR):int(.26 * SR)]; f, p = sig.welch(body, SR, nperseg=len(body), nfft=65536); top = f[p.argmax()]; ln = ms(y)
            if not (36 < top < 90 and 110 < ln < 2300): badkick.append((K[n]["name"], s, round(top), round(ln)))
for s, w in ((1, "subtle"), (2, "medium"), (3, "wild  ")):
    r = np.array(rows[s]); print(w, "median change: loudness %.1f dB (evened out in the device), brightness %.1f semitones, length %.0f %%; largest loudness %.0f dB; silent %d of %d" % (np.median(r[:, 1]), np.median(r[:, 2]), 100 * (2 ** (np.median(r[:, 3]) / 12) - 1), r[:, 1].max(), silent[s], len(r) + silent[s]))
print("PASS" if not badkick else "FAIL", "kicks:", badkick[:8])
