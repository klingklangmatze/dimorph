"""Puts kit files of the LXR-02 into the device: presets/official.json, which device/make_device.py adds after the own kits, with [ES] behind the name.
The file is not part of the source, because the kits belong to their authors. python3 presets/add_official.py <library> <folder> [names, comma separated]
The balance of the voices stays; only the volume of the whole kit is set to that of the others. SPDX-License-Identifier: GPL-3.0-only"""
import subprocess, sys; from make_presets import *
p = json.loads((HERE / "presets.json").read_text()); (HERE / "official.json").unlink(missing_ok=True); subprocess.run([sys.executable, HERE.parent / "device/make_device.py"], check=True)
got = json.loads(subprocess.run(["node", HERE.parent / "engine/tests/import_kits.js", sys.argv[2]], capture_output=True, text=True, check=True).stdout); names = sys.argv[3].split(",") if len(sys.argv) > 3 else got["menu"]
assert len(names) == len(got["kits"]), (len(names), got["menu"]); out = []
for n, m, k in zip(names, got["menu"], got["kits"]):
    val = {c: C[c]["start"] for c in p["controls"]} | {c: v for c, v in k["values"].items() if c in p["controls"]}; kit = dict(bpm=125, groove="electro", tune=None)
    for _ in range(4):
        x, _t = groove(val, kit); g = min(10 ** ((WHOLE - loud(x)) / 20), .92 / np.abs(x).max(), 127 / max(val[f"{v} Mix Volume"] for v in VOICE)); lo = loud(x)
        for v in VOICE: val[f"{v} Mix Volume"] = int(min(127, round(val[f"{v} Mix Volume"] * g)))
        if abs(np.log10(g)) < .02: break
    print(f"{n:12} from file {m:10} loud {lo:6.1f}"); out.append([val[c] for c in p["controls"]])
(HERE / "official.json").write_text(json.dumps({"presets": [n + " [ES]" for n in names], "controls": p["controls"], "values": out}))
