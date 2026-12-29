"""Every kit has a dry kick that carries the groove, of whatever kind characters.py has chosen: pitch, fall, length and weight.
python3 presets/check_kicks.py <shared library>     SPDX-License-Identifier: GPL-3.0-only"""
import sys; from make_presets import *
CAST = [c["kinds"][0] for c in json.loads((HERE / "cast.json").read_text())]; import collections
p = json.loads((HERE / "presets.json").read_text()); bad = []; low = sig.butter(4, 110, "lp", fs=SR, output="sos")
for i, (n, v) in enumerate(zip(p["presets"], p["values"])):
    val = dict(zip(p["controls"], v)); x = solo(val, K[i]["bpm"], 0, 0, SR * 4)[0]; y = np.pad(x, 4410)
    an = sig.hilbert(sig.sosfiltfilt(sig.butter(2, 1200, fs=SR, output="sos"), y))[4410:-4410]; f = np.convolve(np.diff(np.unwrap(np.angle(an))) * SR / 2 / np.pi, np.ones(220) / 220, "same")
    e = np.abs(an); ln = np.nonzero(e > e.max() * .0316)[0][-1] / 44.1; at = lambda t: f[int(t * 44.1)]; body = np.median(f[int(110 * 44.1):int(170 * 44.1)])
    kind = CAST[i]
    full, _ = groove(val, K[i]); kick, _ = groove({**val, **{f"{o} Mix Volume": 0 for o in VOICE[1:]}}, K[i]); share = loud(kick) - loud(full); lowshare = 10 * np.log10((sig.sosfilt(low, kick) ** 2).sum() / ((sig.sosfilt(low, full) ** 2).sum()))
    if ln < 180: body = np.median(f[int(70 * 44.1):int(110 * 44.1)])
    ok = 38 < body < 80 and 120 < ln < 2200 and val["Drum 1 Output Send"] == 0 and np.abs(x).max() > .2 and share > -3.5
    if not ok: bad.append(n)
    print(f"{'ok ' if ok else 'BAD'} {n:18} {kind:8} {at(8):4.0f} Hz -> {body:3.0f} Hz  {ln:5.0f} ms  peak {np.abs(x).max():.2f}  kick vs groove {share:5.1f} dB, below 110 Hz {lowshare:5.1f} dB")
print("FAIL" if bad else "PASS", bad)
print(collections.Counter(CAST))
