#!/usr/bin/env python3
"""Turns kits.py into presets.json: renders every sound with the real engine, levels the voices, measures the result.
python3 presets/make_presets.py <shared library of the engine> [folder for audio]      SPDX-License-Identifier: GPL-3.0-only"""
import ctypes, json, sys, wave
from pathlib import Path
import numpy as np, scipy.signal as sig
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from kits import K, W
SR = 44100
if (HERE / "cast.json").exists() and not sys.argv[0].endswith("characters.py"):   # the voices that characters.py has chosen
    for k, c in zip(K, json.loads((HERE / "cast.json").read_text())): assert k["name"] == c["name"]; k.update(voices=c["voices"], fx=tuple(c["fx"]))
C = json.loads((HERE / "controls.json").read_text())
L = ctypes.CDLL(sys.argv[1]); H, I, DP = ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_double)
L.mk.restype = H; L.mk.argtypes = [ctypes.c_double]; L.run.argtypes = [H, DP, DP, ctypes.c_long]; L.par.argtypes = [H, I, I]; L.trig.argtypes = [H, I, I, I]
L.fx.argtypes = [H, I, I, I]; L.lfo.argtypes = [H, I, I, I]; L.velo.argtypes = [H, I, I]; L.tempo.argtypes = [H, ctypes.c_double]; dele = getattr(L, "del"); dele.argtypes = [H]
SKIP = {"Morph", "Morph Kit", "Volume", "Voice", "Note Mode", "FX Effect Morph"}
NAMES = [n for n in C if n not in SKIP and not n.endswith((" Note", " In Mix", " Mute", " Solo"))]   # presets leave notes and routing alone
VOICE = ["Drum 1", "Drum 2", "Drum 3", "Snare", "Cymbal", "Hats"]

def values(kit):
    """kit -> {control: value}"""
    out = {n: C[n]["start"] for n in NAMES}
    def put(n, v):
        c = C[n]
        if c["labels"] and isinstance(v, str): v = c["labels"].index(v)
        assert n in out and c["low"] <= v <= c["high"], (kit["name"], n, v); out[n] = int(v)
    for i, (v, d) in enumerate(zip(VOICE, kit["voices"])):
        for k, x in d.items():
            if k == "_fx": put(v + " Output Send", x)
            elif k == "_ch": put("Closed Hat Amp EG Decay", x)
            elif k == "_oh": put("Open Hat Amp EG Decay", x)
            elif k == "LFO Voice": put(f"{v} LFO Voice", i if x is None else x)
            elif k[0] != "_": put(f"{v} {k}", x)
        put(v + " Mix Volume", kit["vol"][i])
    t, wet, menu, *p = kit["fx"]
    put("FX Effect Type", t); put("FX Effect Dry/Wet", wet)
    for n, m in (("Distortion", ["Type", "Drive", "Color", "Tone", "Volume"]), ("Ringmod", ["Wave", "Freq"]), ("Compressor", ["Ratio", "Attack", "Release", "Thresh", "Gain"]),
                 ("Delay", ["Type", "Time", "Range", "Tone", "Feedback"]), ("Reverb", [None, "PreDelay", "Decay", "Tone", "Reflect"])):
        if n == t:
            for name, x in zip(m, [menu] + p):
                if name: put(f"FX {n} {name}", x)
    return out

def load(val, bpm):
    h = L.mk(float(SR)); L.tempo(h, bpm); lv, lt = [0] * 6, [0] * 6
    for n, v in val.items():
        cmd, *a = C[n]["message"].split(); a = [int(x) for x in a]
        if cmd == "p": L.par(h, a[0], a[1] + v)
        elif cmd == "fx": L.fx(h, a[0], a[1], v)
        elif cmd == "velotarget": L.velo(h, a[0], v)
        elif cmd == "lfovoice": lv[a[0]] = v
        elif cmd == "lfotarget": lt[a[0]] = v
        else: raise SystemExit(cmd)
    for i in range(6): L.lfo(h, i, lv[i], lt[i])
    return h
def run(h, n):
    b = np.zeros((2, n)); L.run(h, b[0].ctypes.data_as(DP), b[1].ctypes.data_as(DP), n); return b

# loudness: K weighting (ITU-R BS.1770), loudest 50 ms
KW = (np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585], [1, -2, 1, 1, -1.99004745483398, .99007225036621]]))
def loud(x):
    p = (sig.sosfilt(KW, x, axis=-1) ** 2).sum(0); c = np.convolve(p, np.ones(2205) / 2205, "valid") if p.size > 2205 else p
    return 10 * np.log10(c.max() + 1e-12)
DRUMS = [-7.0, -17, -19, -15, -18.5, -22]; PEAK = [.6, .5, .42, .5, .42, .42]     # LUFS-like and peak limits per voice
OPEN = 6; WHOLE = -9.0
def solo(val, bpm, v, sound, n=None):
    x = dict(val); x["FX Effect Type"] = 0
    h = load(x, bpm); run(h, 8192); L.trig(h, sound, 60, 110); b = run(h, n or SR * 2); dele(h); return b
def level(kit):
    TARGET, KICK = DRUMS, -2.5
    kit["vol"] = [100] * 6
    for _ in range(10):
        val = values(kit)
        for v in range(6):
            xs = [solo(val, kit["bpm"], v, v)] + ([solo(val, kit["bpm"], v, OPEN)] if v == 5 else [])
            db = max(loud(x) for x in xs) if v < 5 else .5 * (loud(xs[0]) + 7 + loud(xs[1])); pk = max(np.abs(x).max() for x in xs) + 1e-9
            g = min(10 ** ((TARGET[v] + kit["voices"][v]["_lv"] - db) / 20), PEAK[v] / pk)
            want = kit["vol"][v] * g
            if want > 135 and v and kit["voices"][v]["Mix Drive"] < 118: kit["voices"][v]["Mix Drive"] = min(118, kit["voices"][v]["Mix Drive"] + 14)
            kit["vol"][v] = int(max(1, min(127, round(want))))
    for _ in range(16):   # the kick leads: everything else goes down until the kick is close to the loudness of the whole groove
        val = values(kit); full, _t = groove(val, kit); alone, _t = groove({**val, **{f"{o} Mix Volume": 0 for o in VOICE[1:]}}, kit)
        if loud(alone) - loud(full) >= KICK: break
        kit["vol"][1:] = [max(1, int(a * .88)) for a in kit["vol"][1:]]; t, wet, menu, *q = kit["fx"]
        if t in ("Distortion", "Compressor"): kit["fx"] = (t, wet, menu, *q[:3], int(q[3] * .9))
    for _ in range(4):   # same loudness for all kits, as far as the peaks allow
        val = values(kit); x, _t = groove(val, kit); g = min(10 ** ((WHOLE - loud(x)) / 20), .92 / np.abs(x).max())
        if abs(np.log10(g)) < .02: break
        kit["vol"] = [int(max(1, min(127, round(a * g)))) for a in kit["vol"]]
    return values(kit)

G = dict(  # kick, drum 2, drum 3, snare, cymbal, closed, open; x loud, o soft. The low ones leave room for a long bass.
 lowtechno="x...x...x...x...|..x.......x.....|......o......x..|....x.......x...|....x.......x...|x.o.x.o.x.o.x.o.|..x...x...x...x.", lowdub="x...x...x...x...|..x.............|.....o.......x..|....x.......x..o|......o.......o.|o.x.o.x.o.x.o.x.|..x...x...x...x.",
 lowelectro="x.....x...x..x..|x.......x.......|...o......x...o.|....x.......x...|............x..o|x.xxx.xxx.xxx.xx|..x.......x.....", lowwave="x.....x.x.......|x.........x.....|......x......x..|....x.......x...|............x...|x.x.x.x.x.x.x.x.|......x.......x.",
 chorddub="x...x...x...x...|..x.......x.....|..x.......x.....|....x.......x..o|......o.......o.|o.x.o.x.o.x.o.x.|..x...x...x...x.", chordlong="x...x...x...x...|x...............|x...............|....x.......x...|......o.......o.|o.x.o.x.o.x.o.x.|..x...x...x...x.",
 chordtechno="x...x...x...x...|...x..x....x....|...x..x....x....|....x.......x...|....x.......x...|x.o.x.o.x.o.x.o.|..x...x...x...x.", arptechno="x...x...x...x...|x.xx.x.xx.xx.x.x|..x..x..x..x..x.|....x.......x...|....x.......x...|x.o.x.o.x.o.x.o.|..x...x...x...x.",
 chordelectro="x.....x...x..x..|x..x......x.....|x..x......x.....|....x.......x...|............x..o|x.xxx.xxx.xxx.xx|..x.......x.....", chordlongelectro="x.....x.x.......|x...............|x...............|....x.......x...|............x...|x.x.x.x.x.x.x.x.|......x.......x.",
 arpelectro="x.....x...x..x..|x.x.x..x.x.x..x.|...x..x....x..x.|....x.......x...|............x..o|x.xxx.xxx.xxx.xx|..x.......x.....",
 four="x...x...x...x...|..x...x...x...x.|......o....x....|....x.......x...|....x.......x..o|x.o.x.o.x.o.x.o.|..x...x...x...x.", rumble="x...x...x...x...|.oxo.oxo.oxo.oxo|...x......x.....|............x...|......x.......x.|..o...o...o...oo|..x...x...x...x.",
 acid="x...x...x...x...|x.xx.x.xx.x.xx.x|...x..x....x..x.|....x.......x...|............x...|x.o.x.o.x.o.x.o.|..x...x...x...x.", hard="x...x...x...x...|..x...x...x...xx|...x..x..x..x...|....x.......x...|....x.......x...|xoxoxoxoxoxoxoxo|..x...x...x...x.",
 hypno="x...x...x...x...|..x..x....x..x..|.....o..x.....o.|....x.......x...|...o...o...o...o|o.x.o.x.o.x.o.x.|..x...x...x...x.", indu="x...x.x.x...x...|...x......x..x..|......x.......x.|....x.......x...|x...............|x.xxx.xxx.xxx.xx|......x.......x.",
 minimal="x...x...x...x...|...x..x....x....|.x....o..x....o.|....x.......x...|..o...o...o...o.|xoooxoooxoooxooo|..x.......x.....", dub="x.........x.....|x.....x...x..o..|......o......x..|........x.......|....o.......o...|o.x.o.x.o.x.o.x.|......x.......x.",
 dubtechno="x...x...x...x...|..x.......x.....|.....o.......o..|....o.......o...|x...............|..o...o...o...o.|..x...x...x...x.", steppers="x...x...x...x...|x.x...x.x..x..x.|......x...x.....|........x.......|..o....o..o....o|x.xox.xox.xox.xo|..............x.",
 skank="x.......x.......|..x...x...x...x.|..x...x...x...x.|........x.......|...........o..x.|x.oxx.oxx.oxx.ox|......x.........", electro="x.....x...x..x..|x..x..x.x..x..x.|...o..x......o..|....x.......x...|....x.......x..o|x.xxx.xxx.xxx.xx|..x.......x.....",
 wave="x.....x.x.......|x.x.x.x.x.x.x.x.|..........x..x..|....x.......x...|............x...|x.x.x.x.x.x.x.x.|......x.......x.", broken="x..x......x..x..|...x..x...x....x|.x....x...x..x..|....x..x.x..x...|x.........x.....|xx.xx.xxx.xx.xxx|..x.......x...x.",
 house="x...x...x...x...|x..x..x.....x..x|x..x..x.....x..x|....x.......x...|....x.......x...|o.x.o.x.o.x.o.x.|..x...x...x...x.", garage="x.....x...x.....|x..x....x..x..x.|...o...x......o.|....x.......x...|....x..o....x...|x.ox.oxox.ox.oxo|..x...x...x...x.",
 tribal="x...x...x...x...|..x..x.x..x..xx.|x..x..o.x..x.o.o|...o......o.....|..x...x...x...x.|oxooxoxooxoxoxoo|..x.......x.....", techhouse="x...x...x...x...|..x..x....x..x.x|.....x........o.|....x.......x...|....x.......x..o|..o...o...o...oo|..x...x...x...x.",
 deep="x...x...x...x...|x.....x..x......|...x......x.....|....x.......x..o|....x.......x...|o.x.o.x.o.x.o.x.|..x...x...x...x.", sparse="x.........o.....|......x.........|...x........x...|........x.......|x...............|..o..o....o...o.|............x...", glitch="x..x....x.x.....|..x..x.x..x.x..x|.x..x.x..x.x..x.|....x.......x.xx|x.......x.......|xx.xxxx.x.xxx.xx|......x.......x.")
SWING = dict(house=.12, garage=.3, deep=.18, techhouse=.1, tribal=.14, skank=.12, dub=.16)
def groove(val, kit, bars=2):
    h = load(val, kit["bpm"]); run(h, 8192); step = 60 / kit["bpm"] / 4 * SR; rows = G[kit["groove"]].split("|"); out, pos = [], 0
    for i in range(16 * bars):
        for s, r in enumerate(rows):
            assert len(r) == 16, kit["groove"]
            if r[i % 16] != "." : L.trig(h, s, 60, 112 if r[i % 16] == "x" else 72)
        end = int(round((i + 1 + (SWING.get(kit["groove"], 0) if i % 2 == 0 else 0)) * step)); out.append(run(h, end - pos)); pos = end
    tail = run(h, int(SR * 1.2)); dele(h); return np.hstack(out), tail
def centroid(x):
    f, p = sig.welch(x.mean(0), SR, nperseg=min(4096, x.shape[1])); return (f * p).sum() / (p.sum() + 1e-20)
def ms(x):
    e = np.abs(x).max(0); a = np.nonzero(e > e.max() * .0316)[0]; return (a[-1] - a[0]) / SR * 1000

if __name__ == "__main__":
    from multiprocessing import Pool
    from movement import move
    def job(i):
        kit = K[i]; moved = move(kit, i); val = level(kit); x, t = groove(val, kit); feats = []; rows = []
        for v in range(7):
            b = solo(val, kit["bpm"], min(v, 5), v); a = (loud(b), centroid(b), ms(b), np.abs(b).max()); rows.append(a); feats += [np.log2(a[1] + 20), np.log2(a[2] + 5), a[0] / 6]
        full = np.abs(x).max(); clipped = (np.abs(x) > .995).mean()
        return i, val, x, t, rows, feats, loud(x), full, clipped, np.sqrt((t[:, -4410:] ** 2).mean()), kit["vol"], moved
    with Pool(2) as p: res = p.map(job, range(len(K)))
    feats = np.array([r[5] for r in res]); feats = feats / feats.std(0); dist = np.sqrt(((feats[:, None] - feats[None]) ** 2).mean(-1)) + np.eye(len(K)) * 9
    print("closest kits:", [(K[i]["name"], K[int(dist[i].argmin())]["name"], round(dist[i].min(), 2)) for i in dist.min(1).argsort()[:4]])
    for i, val, x, t, rows, _, ld, full, cl, tail, vol, moved in res:
        flag = [f"{n}:{r[0]:.0f}dB" for n, r in zip(("K", "T1", "T2", "S", "C", "CH", "OH"), rows) if r[0] < -34] + (["CLIP %.2f%%" % (cl * 100)] if cl > .0005 else []) + (["TAIL"] if tail > .05 else [])
        print(f"{i+1:2} {K[i]['genre'][:6]:6} {K[i]['name']:18} loud {ld:6.1f} peak {full:.2f} vol {str(vol):34} " + " ".join(f"{r[1]:.0f}/{r[2]:.0f}" for r in rows), *flag, "LFO", moved)
    names = NAMES
    (HERE / "presets.json").write_text(json.dumps({"presets": [k["name"] for k in K], "controls": names, "values": [[r[1][n] for n in names] for r in res]}))
    if len(sys.argv) > 2:
        out = []
        for r in res:
            x, t = r[2], r[3]; fade = np.linspace(1, 0, 13230); g = 10 ** ((-13 - r[6]) / 20); g = min(g, .95 / r[7]); y = np.hstack([x, t[:, :13230] * fade]) * g; out += [y, np.zeros((2, 6615))]
        y = np.hstack(out); w = wave.open(sys.argv[2] + "/demo.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1).T * 32767).astype("<i2").tobytes()); w.close()
        pos = 0; marks = []
        for i, a in enumerate(out):
            if i % 2 == 0: marks.append((pos / SR, K[i // 2]["name"]))
            pos += a.shape[1]
        Path(sys.argv[2] + "/marks.json").write_text(json.dumps(marks))
