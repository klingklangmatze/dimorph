"""Kits written for the LXR-02 must sound there as they do here: the engine with the original filter gets the raw bytes of the file.
python3 presets/check_export.py <shared library> <library built with -DTW_FILTER_EVEN=0>     SPDX-License-Identifier: GPL-3.0-only"""
import subprocess, sys; from make_presets import *
from check_presets import apply
text = (HERE.parent / "device/make_device.py").read_text(); space = {}; exec(text[:text.index("WAVES = [")].replace("Path(__file__)", f"Path({str(HERE.parent / 'device/x.py')!r})"), space); P = space["P"]
T = [P[n] for n in (HERE / "mod_targets.txt").read_text().splitlines()[1:]]
O = ctypes.CDLL(sys.argv[2]); O.mk.restype = H; O.mk.argtypes = [ctypes.c_double]; O.run.argtypes = [H, DP, DP, ctypes.c_long]; O.par.argtypes = O.rawlfo.argtypes = O.rawvelo.argtypes = [H, I, I]; O.trig.argtypes = [H, I, I, I]; getattr(O, "del").argtypes = [H]
def runo(h, n): b = np.zeros((2, n)); O.run(h, b[0].ctypes.data_as(DP), b[1].ctypes.data_as(DP), n); return b
def bands(x):
    s = np.abs(np.fft.rfft(x.mean(0) * np.hanning(x.shape[1]))) ** 2; f = np.fft.rfftfreq(x.shape[1], 1 / SR); e = [30 * 2 ** (i) for i in range(10)]
    r = np.array([s[(f >= a) & (f < 2 * a)].sum() for a in e]); r /= r.sum() + 1e-20; return 10 * np.log10(r + 1e-3)
p = json.loads((HERE / "presets.json").read_text()); files = json.loads(subprocess.run(["node", str(HERE.parent / "engine/tests/import_kits.js"), "--export"], capture_output=True, text=True, check=True).stdout); bad = []; quiet = []; bal = []; tone = []
for n, v, f in zip(p["presets"], p["values"], files):
    assert len(f) == 255 and all(0 <= x < 256 for x in f); raw = f[8:]; val = dict(zip(p["controls"], v))
    for i, x in enumerate(VOICE):
        if val[x + " LFO Wave"] == 7: val[x + " LFO Amount"] = raw[P["PAR_AMOUNT_LFO1"] + i] = 0   # random: never the same twice
    a = L.mk(float(SR)); b = O.mk(float(SR)); apply(a, val)
    O.par(b, P["PAR_FX_TYPE"], raw[P["PAR_FX_TYPE"]])
    for q in range(247): O.par(b, q, (raw[q] == 6) if P["PAR_AUDIO_OUT1"] <= q <= P["PAR_AUDIO_OUT6"] else raw[q])
    for i in range(6): O.rawlfo(b, i, T[raw[P["PAR_TARGET_LFO1"] + i]]); O.rawvelo(b, i, T[raw[P["PAR_VEL_DEST_1"] + i]])
    run(a, 8192); runo(b, 8192); d = []; t = []
    for k in range(14):
        L.trig(a, k % 7, 60, 100); O.trig(b, k % 7, 60, 100); x, y = run(a, 12032), runo(b, 12032)
        if k > 6 and loud(x) > -45: d.append(loud(y) - loud(x)); t.append(np.sqrt(np.mean((bands(x) - bands(y)) ** 2)))
    dele(a); getattr(O, "del")(b); m = np.median(d); quiet.append(m); w = np.abs(np.array(d) - m).max(); bal.append(w); tone.append(np.max(t))
    if w > 4 or np.max(t) > 6: bad.append((n, "level %.1f" % m, "balance %.1f" % w, "tone %.1f" % np.max(t)))
print("FAIL" if bad else "PASS", len(files), "kits; level on the LXR median %.1f, lowest %.1f dB; balance between voices median %.2f, worst %.1f dB; octave bands median %.2f, worst %.1f dB" % (np.median(quiet), min(quiet), np.median(bal), max(bal), np.median(tone), max(tone)), len(bad), bad[:12])
