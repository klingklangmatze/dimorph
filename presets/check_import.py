"""Imported LXR kits must sound like the firmware with the raw values of the file. The second library is built with -DTW_FILTER_EVEN=0:
there a filter makes the sound quieter, as in the firmware; the import makes up for that with drive and volume.
python3 presets/check_import.py <shared library> <folder with .SND files> <library with the original filter>     SPDX-License-Identifier: GPL-3.0-only"""
import re, subprocess, sys; from make_presets import *
from check_presets import apply
text = (HERE.parent / "device/make_device.py").read_text(); space = {}; exec(text[:text.index("WAVES = [")].replace("Path(__file__)", f"Path({str(HERE.parent / 'device/x.py')!r})"), space); P = space["P"]
T = [P[n] for n in (HERE / "mod_targets.txt").read_text().splitlines()[1:]]
O = ctypes.CDLL(sys.argv[3]); O.mk.restype = H; O.mk.argtypes = [ctypes.c_double]; O.run.argtypes = [H, DP, DP, ctypes.c_long]; O.par.argtypes = O.rawlfo.argtypes = O.rawvelo.argtypes = [H, I, I]; O.trig.argtypes = [H, I, I, I]; getattr(O, "del").argtypes = [H]
def runo(h, n): b = np.zeros((2, n)); O.run(h, b[0].ctypes.data_as(DP), b[1].ctypes.data_as(DP), n); return b
L.rawlfo.argtypes = L.rawvelo.argtypes = [H, I, I]
got = json.loads(subprocess.run(["node", str(HERE.parent / "engine/tests/import_kits.js"), sys.argv[2]], capture_output=True, text=True, check=True).stdout); worst = 0; bad = []
for name, k in zip(got["menu"], got["kits"]):
    raw = Path(k["file"]).read_bytes()[8:]; raw += bytes(260 - len(raw)); a = L.mk(float(SR)); b = O.mk(float(SR))
    apply(a, k["values"])
    O.par(b, P["PAR_FX_TYPE"], raw[P["PAR_FX_TYPE"]])
    for p in range(247): O.par(b, p, (raw[p] == 6) if P["PAR_AUDIO_OUT1"] <= p <= P["PAR_AUDIO_OUT6"] else raw[p])
    for i in range(6): O.rawlfo(b, i, T[raw[P["PAR_TARGET_LFO1"] + i]]); O.rawvelo(b, i, T[raw[P["PAR_VEL_DEST_1"] + i]])
    vs = []; e = 0; run(a, 8192); runo(b, 8192)
    for n in range(14):
        L.trig(a, n % 7, 60, 100); O.trig(b, n % 7, 60, 100); x, y = run(a, 6016), runo(b, 6016); n > 6 and (vs.append(loud(x) - loud(y)) if loud(y) > -45 else 0); e = max(e, np.abs(y).max())
    d = np.abs(vs).max(); worst = max(worst, d); dele(a); getattr(O, "del")(b)
    if d > 3.6 or np.mean(np.abs(vs)) > 1 or e < .05: bad.append((name, round(d, 4), round(e, 3)))
print("PASS" if not bad and got["kits"] else "FAIL", len(got["kits"]), "kits", got["menu"][:20], "largest difference in loudness %.2f dB" % worst, bad)
