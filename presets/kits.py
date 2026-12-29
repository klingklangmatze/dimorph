"""The 150 factory kits of Dimorph, written in Hz and ms. make_presets.py renders, measures and levels them.
SPDX-License-Identifier: GPL-3.0-only"""
import math
W = dict(sin=0, tri=1, saw=2, rec=3, noise=4, pwm=5)
T = dict(snap=0, offs=1, click=2, click2=3, tick=4, kick=5, rim=6, drip=7, hat=8, clap=9, kick2=10, snare=11, tom=12, snap2=13)
F = dict(lp=0, hp=1, bp=2, ubp=3, notch=4, peak=5, lp2=6, off=7)
LW = dict(sin=0, tri=1, up=2, dn=3, sqr=4, rnd=5, xup=6, xdn=7)
SY = {"free": 0, "4/1": 1, "2/1": 2, "1/1": 3, "1/2": 4, "1/3": 5, "1/4": 6, "1/6": 7, "1/8": 8, "1/12": 9, "1/16": 10, "1/32": 11}
clip = lambda x, a=0, b=127: int(max(a, min(b, round(x))))
semi = lambda hz: 12 * math.log2(hz / 261.63)
def pitch(hz):
    s = semi(hz); c = clip(s, -60, 67); return c, clip((s - c) * 126, -63, 64)
length = lambda ms: clip(127 * ms / (1455 + ms))                       # amp envelope, measured
def sweep(ratio, ms, slope=36):                                        # pitch envelope: start = ratio x pitch
    k = ms / 1.45; return clip(127 * math.sqrt(max(0, ratio - 1) / 32)), clip(127 * max(0, k - 1) / (198 + k)), slope
LPF = [(0, 27), (10, 70), (20, 129), (30, 210), (40, 307), (50, 425), (60, 576), (70, 775), (80, 1055), (90, 1464), (100, 2105), (110, 3348), (120, 6729), (127, 18000)]
def cut(hz):
    for (a, x), (b, y) in zip(LPF, LPF[1:]):
        if hz <= y: return clip(a + (b - a) * math.log(max(hz, x) / x) / math.log(y / x))
    return 127
def lift(f):   # a filter with little drive no longer makes the sound quieter: so much louder is it now
    return 1 if f[0] == "off" else max(1, 1 / (.4 + 6 * ((f[3] if len(f) > 3 else 0) / 127) ** 2))
def even(dr, m):   # less drive after it keeps the character
    s = dr / 127 - .0078; k = 2 * s / (1 - s) / m; return clip(127 * (k / (2 + k) + .0078))
def common(ms, sl, tr, f, dr, att, pwm, sr, pan, fx, lfo, vel, lv, w):
    d = {"Osc PWM": pwm, "Osc Wave": W[w], "Amp EG Slope": sl, "Amp EG Attack": att, "Transient Wave": T[tr[0]], "Transient Volume": tr[1], "Transient Freq": tr[2],
         "Filter Type": F[f[0]], "Filter Freq": cut(f[1]), "Filter Reso": f[2] if len(f) > 2 else 0, "Filter Drive": f[3] if len(f) > 3 else 0,
         "Mix Drive": dr, "Mix S.Rate": sr, "Mix Pan": pan, "_fx": fx, "_lv": lv, "Velocity To Vol": 1, "Velocity Amount": 0, "Velocity Target": "Off",
         "LFO Rate": 0, "LFO Amount": 0, "LFO Offset": 0, "LFO Wave": 0, "LFO Sync": 0, "LFO Voice": None, "LFO Target": "Off", "LFO Retrig": 0}
    if lfo:  # (target, amount, wave, sync or rate, other voice or None, retrigger)
        t, amt, wave, rate = lfo[:4]; o = lfo[4:] + (None, 0)[len(lfo[4:]):]
        d.update({"LFO Target": t, "LFO Amount": amt, "LFO Wave": LW[wave], "LFO Sync": SY.get(rate, 0), "LFO Rate": 0 if rate in SY else rate, "LFO Voice": o[0], "LFO Retrig": o[1]})
    if vel: d.update({"Velocity Target": vel[0], "Velocity Amount": vel[1]})
    if ms: d["Amp EG Decay"] = length(ms)
    return d
def D(hz, ms, sl=30, w="sin", up=(1, 1), fm=None, tr=("snap", 0, 0), f=("off", 20000), dr=30, att=0, pwm=64, sr=127, pan=0, fx=0, lfo=None, vel=None, lv=0):
    """drum voice: pitch, length; up = pitch envelope; fm = (amount, Hz, wave, fm or mix)"""
    d = common(ms, sl, tr, f, even(dr, lift(f)), att, pwm, sr, pan, fx, lfo, vel, lv, w); d["Osc Coarse"], d["Osc Fine"] = pitch(hz)
    d["Pitch EG Amount"], d["Pitch EG Decay"], d["Pitch EG Slope"] = sweep(*up)
    a, q, fw, m = (fm + ("sin", "fm")[len(fm) - 2:]) if fm else (0, 100, "sin", "fm")
    d.update({"FM Amount": a, "FM Freq": pitch(q)[0], "FM Wave": W[fw], "FM Mode": int(m == "mix")}); return d
def K9(hz=50, ms=340, punch=6, sweep=120, click=80, dr=65, tr="click2", tone=40, sl=38):
    """kick in the manner of the 909: fast fall in pitch, click, tight body. Always dry, clean and unmodulated."""
    return D(hz, ms, sl, up=(punch, sweep, 30), tr=(tr, click, tone), dr=dr)
def K8(hz=46, ms=1100, punch=2.2, click=36, dr=36, sl=24, sweep=40):
    """kick in the manner of the 808: long sine, hardly any fall in pitch, soft click"""
    return D(hz, ms, sl, up=(punch, sweep, 30), tr=("click", click, 30), dr=dr)
def S(hz, ms, sl=28, w="tri", mix=80, noise=127, rep=0, up=(1, 1), tr=("snap", 0, 0), f=("hp", 400), dr=40, att=0, pwm=64, sr=127, pan=0, fx=0, lfo=None, vel=None, lv=0):
    x = min(mix, 126) / 127; y = x / (1 - x) / lift(f); y /= 1 + y; mix = clip(127 * y)   # only the noise goes through the filter
    if tr[0] != "snap": tr = (tr[0], min(127, tr[1] * (1 - y) / (1 - x)), *tr[2:]); tr = (tr[0], clip(tr[1]), *tr[2:])
    d = common(ms, sl, tr, f, dr, att, pwm, sr, pan, fx, lfo, vel, lv, w); d["Osc Coarse"], d["Osc Fine"] = pitch(hz)
    d["Pitch EG Amount"], d["Pitch EG Decay"], d["Pitch EG Slope"] = sweep(*up); d.update({"Osc Mix": mix, "Osc Noise": noise, "Amp EG Repeat": rep}); return d
def C(hz, ms, sl=28, w="noise", m1=(100, 0, "sin"), m2=(100, 0, "sin"), rep=0, ms2=None, tr=("snap", 0, 0), f=("hp", 4000), dr=30, att=0, pwm=64, sr=127, pan=0, fx=0, lfo=None, vel=None, lv=0):
    """cymbal voice, or both hats when ms2 (open hat) is given; m1, m2 = modulators (Hz, gain, wave)"""
    if tr[0] != "snap": tr = (tr[0], clip(tr[1] * lift(f)), *tr[2:])   # the transient does not go through the filter
    d = common(None if ms2 else ms, sl, tr, f, dr, att, pwm, sr, pan, fx, lfo, vel, lv, w); d["Osc Coarse"], d["Osc Fine"] = pitch(hz)
    for i, m in (("1", m1), ("2", m2)): d["FM Freq " + i], d["FM Gain " + i], d["FM Wave " + i] = pitch(m[0])[0], m[1], W[m[2] if len(m) > 2 else "sin"]
    if ms2: d["_ch"], d["_oh"] = length(ms), length(ms2)
    else: d["Amp EG Repeat"] = rep
    return d
def CLAP(hz=1300, ms=180, **k):
    """like the 808: strokes about 10 ms apart, then the room. The clap sample of the transient gives the hands."""
    return C(8000, ms, **{**dict(sl=20, rep=4, att=5, f=("bp", hz, 52), tr=("clap", 70, 24), dr=60), **k})
# ------------------------------------------------------------------ What drum 2 and drum 3 play: either a deep bass that moves slowly, or a drum
def _low(d): d["_kind"] = "bass"; return d
def SUB(hz, ms=900, cut=340, wob="4/1", w="tri", amt=22, **k):
    """round and deep, the filter breathes over bars"""
    return _low(D(hz, ms, 62, w, f=("lp2", cut, 44, 20), **{**dict(dr=84, lfo=("Filt Freq", amt, "sin", wob), fx=1), **k}))
def DIVE(hz, ms=1300, start=5, fall=700, w="sin", cut=900, **k):
    """falls slowly into the sub, like a tape that is stopped"""
    return _low(D(hz, ms, 56, w, up=(start, fall, 56), f=("lp", cut, 10), **{**dict(dr=56, fx=1), **k}))
def SWELL(hz, ms=700, att=50, cut=240, w="saw", wob="2/1", amt=28, **k):
    """comes up from nothing"""
    return _low(D(hz, ms, 50, w, att=att, f=("lp2", cut, 56, 20), **{**dict(dr=66, lfo=("Filt Freq", amt, "tri", wob), fx=1), **k}))
def GROWL(hz, ms=1100, cut=230, wob="1/1", reso=84, amt=40, beat=1.012, **k):
    """two saws beating against each other under a filter with resonance"""
    return _low(D(hz, ms, 64, "saw", fm=(62, hz * beat, "saw", "mix"), f=("lp2", cut, reso, 40), **{**dict(dr=86, lfo=("Filt Freq", amt, "sin", wob), fx=1), **k}))
def MURK(hz, ms=1200, amount=80, ratio=.5, wob="2/1", cut=420, **k):
    """low FM whose overtones come and go"""
    return _low(D(hz, ms, 60, "sin", fm=(amount, hz * ratio, "sin"), f=("lp", cut, 30), **{**dict(dr=60, lfo=("FM Amt", 60, "tri", wob), fx=1), **k}))
def THROB(hz, ms=1200, beat="1/8", w="saw", cut=200, amt=70, **k):
    """one long note that pumps"""
    return _low(D(hz, ms, 72, w, f=("lp2", cut, 50, 30), **{**dict(dr=76, lfo=("Filt Freq", amt * .5, "dn", beat), fx=1), **k}))
def QUAKE(ms=1300, cut=170, wob="2/1", reso=104, **k):
    """filtered noise: wind and distant thunder"""
    return _low(D(60, ms, 60, "noise", f=("lp2", cut * 2.1, reso, 40), **{**dict(dr=90, lfo=("Filt Freq", 26, "sin", wob), fx=1), **k}))
def _hit(d): d["_kind"] = "drum"; return d
def TOM(hz, ms=260, pan=0, click=50, fall=1.8, **k): return _hit(D(hz, ms, 30, "sin", up=(fall, 90), tr=("tom", click, 24), pan=pan, **k))
def BOOM(hz, ms=480, pan=0, **k): return _hit(D(hz, ms, 34, "sin", up=(2.2, 70), tr=("kick2", 40, 26), pan=pan, **{**dict(dr=60), **k}))
def CONGA(hz, ms=130, pan=0, **k): return _hit(D(hz, ms, 22, "sin", up=(1.35, 24), tr=("snap", 60, 40), pan=pan, **k))
def BLOCK(hz, ms=45, pan=0, **k): return _hit(D(hz, ms, 16, "tri", tr=("rim", 80, 40), f=("bp", hz, 50), pan=pan, **k))
def KNOCK(hz, ms=80, pan=0, **k): return _hit(D(hz, ms, 20, "tri", up=(2.4, 14), fm=(60, hz * 1.47), tr=("rim", 60, 26), pan=pan, **{**dict(dr=60), **k}))
def METAL(hz, ms=130, pan=0, **k): return _hit(D(hz, ms, 22, "rec", fm=(100, hz * 1.41, "rec"), f=("bp", hz * 2.6, 40), pan=pan, **{**dict(dr=60), **k}))
def SHAKE(ms=50, hz=6000, pan=0, **k): return _hit(D(2000, ms, 22, "noise", f=("bp", hz, 30), pan=pan, **k))
def ZAP(hz, ms=90, pan=0, **k): return _hit(D(hz, ms, 24, "sin", up=(14, 40), pan=pan, **{**dict(dr=50), **k}))
def TICK(hz=1200, pan=0, tr="tick", **k): return _hit(D(hz, 18, 14, "sin", tr=(tr, 100, 80), pan=pan, **k))
def CRUNCH(hz, ms=110, pan=0, sr=60, **k): return _hit(D(hz, ms, 30, "noise", f=("bp", hz, 50), sr=sr, pan=pan, **{**dict(dr=90), **k}))
def delay(bpm, beats, tone=70, fb=60, wet=35, pp=0):
    ms = 60000 / bpm * beats; full = 347 if pp else 723
    wet, fb = round(6 + (wet - 18) * .27), round(fb * .62)   # echoes stay well below the dry sound
    return ("Delay", wet, pp, clip((ms - 20) / full * 127, 0, 126), 127, tone, fb)
def verb(pre=20, dec=80, tone=64, refl=50, wet=30): return ("Reverb", wet, 0, pre, dec, tone, refl)
def dist(kind, drive, color=0, tone=90, vol=80, wet=60): return ("Distortion", wet, dict(tube=0, fold=1, clip=2)[kind], drive, color, tone, vol)
def ring(hz, wave="sin", wet=50): return ("Ringmod", wet, W[wave], clip(hz / 880 * 127), 0, 0, 0)
def comp(thr=-24, ratio=4, att=8, rel=30, gain=50, wet=100): return ("Compressor", wet, [1, 2, 3, 4, 6, 8].index(ratio), att, rel, clip((thr + 96) / 96 * 127), gain)
OFF = ("Off", 50, 0, 0, 0, 0, 0)

HAT = lambda ms=32, oh=210, hz=8000, **k: C(8000, ms, 18, "noise", ms2=oh, f=("hp", hz), dr=20, **k)
RIM = lambda **k: S(420, 70, 16, "sin", mix=46, f=("hp", 1800), tr=("rim", 80, 34), **k)
SNARE = lambda hz=200, ms=170, **k: S(hz, ms, 24, mix=80, f=("hp", 800), tr=("snare", 60, 34), dr=56, **k)

K = []
def kit(genre, name, bpm, groove, d1, d2, d3, sn, cy, hh, fx=OFF): K.append(dict(genre=genre, name=name, bpm=bpm, groove=groove, voices=[d1, d2, d3, sn, cy, hh], fx=fx))

# ------------------------------------------------------------------ Techno
kit("Techno", "Warehouse", 132, "four", K9(48, 380, 6.5, 130, 90, 85), D(48, 260, 44, up=(1.6, 30), f=("lp", 180, 20), dr=70, lv=-4), D(420, 60, 20, "tri", up=(2.5, 12), tr=("rim", 80, 30), pan=18, fx=1),
    S(190, 170, 22, mix=90, f=("hp", 900), up=(1.8, 25), fx=1), CLAP(1500, 190, fx=1), C(5200, 45, 20, "rec", (3100, 90, "rec"), (4700, 70), ms2=260, f=("hp", 7000)), verb(10, 62, 58, 70, 28))
kit("Techno", "Tunnel Rumble", 134, "rumble", K9(46, 420, 6, 140, 60, 86, "kick2", 30), D(41, 520, 60, up=(1.2, 80), f=("lp", 110, 10), dr=90, att=2, fx=1, lv=-2), D(90, 180, 30, "tri", up=(2, 40), f=("lp", 420, 30), fx=1, pan=-20),
    S(140, 120, 20, mix=110, noise=70, f=("bp", 700, 40), fx=1), C(700, 90, 24, "noise", f=("bp", 2400, 60), fx=1, pan=20), C(7000, 30, 18, "noise", ms2=170, f=("hp", 8500)), verb(40, 92, 22, 20, 45))
kit("Techno", "Low Cellar", 130, "lowtechno", K9(51, 330, 6, 110, 90, 70), GROWL(46, 900, 240, "1/2", 96, 44), KNOCK(196, 90, 20, fx=1),
    S(210, 150, mix=95, f=("hp", 1200), dr=70), CLAP(1700, 140), C(6200, 35, 20, "noise", ms2=230, f=("hp", 8000, 30), pan=-10), delay(130, .75, 82, 62, 26))
kit("Techno", "Hard Line", 145, "hard", K9(53, 310, 8, 150, 110, 100, "kick", 50, 52), D(52, 200, 70, "tri", dr=118, f=("lp", 500, 40), fx=1, lv=-5), D(260, 90, 22, "rec", up=(3, 20), fm=(60, 390, "rec"), dr=90, fx=1, pan=-22),
    S(230, 130, 26, mix=100, f=("hp", 700), dr=110, tr=("snare", 70, 25), fx=1), CLAP(2100, 130, dr=110), C(5800, 40, 26, "rec", (4100, 110, "rec"), (2900, 90, "rec"), ms2=180, f=("hp", 6000), dr=90), dist("tube", 80, 20, 70, 60, 65))
kit("Techno", "Hypnotic Drift", 128, "hypno", K9(47, 380, 5, 110, 50, 60), MURK(49, 700, 90, .5, "4/1"), CONGA(311, 110, 26, fx=1),
    S(330, 60, 18, "sin", mix=55, f=("bp", 1800, 50), fx=1, pan=10), C(3000, 70, 20, "noise", f=("bp", 5200, 70), lfo=("Filt Freq", 30, "tri", "1/1"), pan=-15), C(8000, 28, 18, "noise", ms2=210, f=("hp", 9000), lfo=("Decay", 25, "tri", "1/2")), delay(128, .75, 72, 78, 42, pp=0))
kit("Techno", "Steel Works", 136, "indu", K9(49, 360, 8, 140, 120, 86, "click", 60), D(170, 240, 30, "rec", fm=(90, 247, "sin"), f=("bp", 900, 50), dr=80, fx=1, pan=-20), D(610, 160, 24, "sin", fm=(110, 873, "rec"), dr=60, fx=1, pan=24),
    S(180, 260, 32, "rec", mix=85, noise=100, f=("bp", 1500, 60), dr=100, fx=1), C(900, 420, 22, "rec", (1370, 120, "rec"), (2210, 110), f=("hp", 2500, 40), fx=1), C(3700, 50, 24, "rec", (5300, 127, "rec"), (1900, 100, "rec"), ms2=300, f=("hp", 5000)), ring(310, "sin", 34))
kit("Techno", "Minimal Click", 126, "minimal", K9(54, 230, 5, 90, 90, 45, "tick", 60), D(880, 22, 14, "sin", tr=("tick", 90, 70), pan=-34, fx=1), D(1320, 18, 14, "tri", up=(2, 5), tr=("click2", 70, 90), pan=34, fx=1),
    S(520, 45, 16, "sin", mix=40, f=("hp", 3500), tr=("rim", 60, 60)), C(9000, 24, 16, "noise", f=("bp", 6200, 50), tr=("click", 60, 80), pan=16), C(10000, 14, 14, "noise", ms2=90, f=("hp", 10000)), delay(126, .75, 90, 40, 24, pp=0))
kit("Techno", "Detroit Night", 127, "four", K9(51, 340, 6, 120, 70, 60, "kick2", 40), D(110, 330, 28, "sin", up=(1.8, 90), tr=("tom", 60, 20), pan=-24), D(155, 280, 28, "sin", up=(1.8, 80), tr=("tom", 60, 34), pan=24),
    S(200, 210, 24, mix=78, f=("hp", 600), up=(1.6, 30), dr=45, fx=1), C(4300, 900, 22, "rec", (5700, 100, "rec"), (3300, 90, "rec"), f=("hp", 6500), pan=12, lv=-3), C(6100, 50, 22, "rec", (4300, 110, "rec"), (7900, 90), ms2=330, f=("hp", 7800)), comp(-22, 4, 14, 35, 55))
kit("Techno", "Peak Time", 138, "four", K9(50, 370, 7.5, 140, 110, 86, "kick", 50, 44), D(98, 160, 40, "saw", f=("lp2", 420, 80, 30), dr=80, lfo=("Filt Freq", 40, "up", "4/1"), lv=-2), D(520, 110, 24, "tri", fm=(60, 780), up=(1.5, 30), pan=20, fx=1),
    S(220, 190, 26, mix=100, f=("hp", 1000), rep=2, att=1, dr=80, fx=1), CLAP(1800, 260, rep=5, dr=80, fx=1), C(7400, 38, 24, "noise", ms2=280, f=("hp", 8200), dr=60), delay(138, .5, 78, 45, 22, pp=1))

# ------------------------------------------------------------------ Dub
kit("Dub", "Echo Chamber", 118, "dub", K8(48, 800, 2.4, 40, 44), SUB(41, 1100, 360, "2/1", "saw"), D(622, 40, 16, "sin", tr=("rim", 80, 34), fx=1, pan=20),
    S(200, 120, 20, mix=70, f=("bp", 1400, 40), tr=("rim", 60, 20), fx=1), C(6000, 60, 20, "noise", f=("bp", 3200, 40), fx=1, pan=-22), C(7000, 40, 20, "noise", ms2=240, f=("hp", 6000)), delay(118, .75, 52, 88, 48))
kit("Dub", "Basic Depth", 124, "lowdub", K9(47, 400, 4.5, 110, 40, 50), SWELL(43.7, 900, 34, 300, wob="4/1"), BLOCK(740, 50, 20, fx=1),
    S(300, 50, 16, "sin", mix=60, f=("hp", 2500), fx=1, pan=-16), C(5000, 520, 34, "noise", att=6, f=("bp", 1500, 30), fx=1, lv=-7), C(8500, 26, 18, "noise", ms2=190, f=("hp", 8000), pan=10), delay(124, .75, 60, 92, 55))
kit("Dub", "Kingston Steppers", 140, "steppers", K9(54, 320, 5, 110, 60, 60, "kick2", 30), D(41.2, 560, 70, up=(1.1, 40), f=("lp", 220), dr=60, lv=-1), D(740, 50, 16, "tri", tr=("rim", 110, 30), fx=1, pan=-14),
    S(240, 190, 22, mix=74, f=("hp", 500), up=(1.7, 26), tr=("snare", 60, 34), fx=1), C(1900, 90, 20, "rec", (2700, 80, "rec"), (1300, 60), f=("hp", 1800), pan=18, fx=1), C(6500, 45, 20, "rec", (4900, 90, "rec"), (3900, 80), ms2=260, f=("hp", 6500)), delay(140, .75, 58, 84, 45))
kit("Dub", "Submarine", 112, "dub", K8(42, 1100, 2, 24, 50), D(55, 700, 74, "tri", f=("lp", 200, 30), lfo=("Volume", 25, "sin", "1/8"), lv=-2), QUAKE(1500, 160, "4/1", lv=-3),
    S(160, 260, 26, "sin", mix=80, noise=60, f=("lp", 1300, 50), fx=1), C(3000, 700, 24, "noise", f=("bp", 900, 80), lfo=("Filt Freq", 40, "sin", 22), fx=1, lv=-5), C(5000, 50, 20, "noise", ms2=330, f=("bp", 5000, 50)), verb(50, 100, 30, 25, 48))
kit("Dub", "Tape Fog", 115, "lowdub", K8(45, 700, 2.6, 30, 70), DIVE(41, 1700, 3, 1300, "tri", 500, sr=100), SHAKE(60, 3200, 22, sr=92, fx=1),
    S(190, 90, 18, mix=80, noise=80, f=("bp", 1000, 30), sr=100, fx=1), C(2000, 1500, 60, "noise", f=("bp", 2600, 10), att=10, lv=-11, sr=104), C(5500, 34, 18, "noise", ms2=180, f=("bp", 6000, 20), sr=108), delay(115, 1, 40, 90, 50))
kit("Dub", "Deep Cave", 120, "lowdub", K9(45, 440, 5, 130, 50, 62, "kick2", 30), THROB(41, 1300, "1/6", cut=240), BLOCK(520, 60, -24, fx=1),
    S(420, 70, 16, "sin", mix=70, f=("bp", 2200, 60), fx=1), C(1200, 340, 22, "rec", (1800, 70), (2600, 60), f=("bp", 1500, 60), fx=1, pan=18), C(7800, 30, 18, "noise", ms2=240, f=("hp", 7000), fx=1), verb(64, 108, 40, 35, 50))

# ------------------------------------------------------------------ Electro
kit("Electro", "Robot Funk", 122, "lowelectro", K8(47, 1000, 2.4, 60, 40), MURK(49, 420, 110, 1.5, "1/2", 700, fx=0), D(784, 70, 18, "rec", up=(2, 40), pan=22, fx=1),
    S(185, 190, 22, mix=70, f=("hp", 1000), up=(1.4, 20), dr=40), CLAP(1200, 220, fx=1), C(5400, 34, 18, "rec", (8100, 80, "rec"), (3700, 60, "rec"), ms2=240, f=("hp", 8200)), delay(122, .75, 80, 40, 24, pp=0))
kit("Electro", "Miami Sub", 126, "electro", K8(41, 1800, 2.4, 60, 62), D(196, 220, 24, "sin", up=(1.8, 60), tr=("tom", 40, 30), pan=-20), D(1175, 90, 18, "rec", fm=(40, 789, "rec", "mix"), f=("bp", 1500, 30), pan=16),
    S(180, 230, 24, mix=80, f=("hp", 700), tr=("snare", 50, 30), dr=56, fx=1), CLAP(1100, 280, rep=5, fx=1), C(5600, 40, 20, "rec", (7600, 90, "rec"), (4200, 90, "rec"), ms2=300, f=("hp", 7600)), verb(10, 66, 70, 70, 24))
kit("Electro", "Cold Wave", 118, "lowwave", K9(54, 290, 5, 100, 110, 66, "click", 40), D(98, 200, 36, "rec", f=("lp2", 700, 40), dr=50, pwm=40), TOM(147, 240, 22, 90, fx=1),
    S(175, 300, 34, mix=94, f=("hp", 350), dr=90, tr=("snare", 60, 20), fx=1), CLAP(1000, 240, fx=1), C(4500, 50, 22, "noise", ms2=260, f=("bp", 7000, 40)), verb(20, 78, 66, 90, 40))
kit("Electro", "Voltage Snap", 124, "lowelectro", K8(49, 760, 2.4, 70, 50), GROWL(41, 700, 300, "1/4", 104, 50), ZAP(120, 90, 20),
    S(200, 150, 20, "saw", mix=70, f=("bp", 2400, 70), dr=50), CLAP(2200, 150, sr=104), C(6000, 30, 18, "rec", (3900, 110, "saw"), (8300, 90), ms2=200, f=("hp", 6500)), ring(130, "sin", 30))
kit("Electro", "Night Drive", 110, "wave", K9(51, 350, 6, 120, 100, 70, "kick", 40), D(110, 380, 30, "sin", up=(2.2, 110), tr=("tom", 90, 14), pan=-28, fx=1), D(165, 320, 30, "sin", up=(2.2, 100), tr=("tom", 90, 24), pan=28, fx=1),
    S(190, 340, 44, mix=92, f=("hp", 300), dr=84, tr=("snare", 90, 20), fx=1), CLAP(1200, 320, rep=5, fx=1), C(6400, 46, 22, "noise", ms2=280, f=("hp", 7500)), verb(14, 84, 74, 110, 42))
kit("Electro", "Broken Android", 127, "broken", K9(53, 300, 7, 120, 110, 84, "click", 70), CRUNCH(900, 120, -18, 70), METAL(415, 100, 22, fx=1),
    S(250, 140, 24, "rec", mix=80, f=("bp", 1900, 60), sr=100, dr=80), C(2400, 110, 22, "rec", (3300, 127, "saw"), (1100, 90, "rec"), f=("bp", 3000, 40), sr=98), C(5200, 30, 18, "saw", (3700, 127, "rec"), (6100, 100), ms2=170, f=("hp", 6000), sr=106), dist("fold", 34, 20, 80, 70, 50))

# ------------------------------------------------------------------ Experimental
kit("Experimental", "Insect Swarm", 140, "broken", K9(55, 280, 7, 110, 120, 84, "tick", 80), QUAKE(1100, 120, "1/2", 100), CRUNCH(3200, 50, 34, 56, fx=1),
    S(3000, 80, 22, "saw", mix=50, noise=40, f=("bp", 5200, 100), lfo=("Filt Freq", 60, "rnd", 70)), C(6000, 200, 26, "sin", (90, 127, "rec"), (7000, 120), f=("hp", 3000), lfo=("FM1 Freq", 70, "sin", 60), pan=-20), C(4100, 30, 20, "sin", (33, 127, "saw"), (5900, 127), ms2=240, f=("hp", 5000), lfo=("Coarse", 40, "rnd", 90)), delay(140, .25, 100, 80, 40, pp=1))
kit("Experimental", "Melting Clock", 96, "sparse", K8(44, 1500, 2.6, 50, 56), DIVE(36.7, 2600, 4.5, 2200, "sin", 700, pan=-8), DIVE(55, 1500, 3, 1200, "tri", 500, pan=14, lv=-3),
    S(600, 260, 30, "sin", mix=30, up=(6, 300, 50), f=("bp", 1500, 60), rep=6, att=3, fx=1), C(1500, 1200, 30, "sin", (1507, 100), (753, 90), f=("off", 1), lfo=("Coarse", 26, "dn", 16), fx=1), C(5000, 40, 20, "rec", (4999, 100), (2503, 100), ms2=500, f=("bp", 5000, 90), lfo=("Filt Freq", 60, "tri", 24), fx=1), delay(96, .75, 70, 96, 55))
kit("Experimental", "Data Moth", 150, "glitch", K9(56, 240, 7, 100, 127, 86, "click", 90), CRUNCH(700, 90, -26, 48), CRUNCH(2300, 50, 26, 44),
    S(700, 110, 40, "rec", mix=70, noise=50, sr=50, f=("off", 1), rep=8, att=1), C(3000, 140, 40, "rec", (510, 127, "rec"), (1700, 127, "saw"), sr=56, rep=5, att=2, f=("off", 1)), C(2600, 26, 30, "rec", (3900, 127, "rec"), (700, 127, "rec"), ms2=130, sr=66, f=("hp", 3000)), ring(660, "rec", 40))
kit("Experimental", "Plasma Leak", 135, "broken", K9(47, 400, 8, 150, 100, 86, "kick", 40, 50), GROWL(44, 900, 260, "1/8", 104, 40, 1.05), ZAP(75, 160, 22, fx=1),
    S(150, 320, 50, "saw", mix=80, f=("notch", 1200, 60), lfo=("Filt Freq", 90, "sin", 50), dr=110, fx=1), C(2000, 500, 40, "noise", (30, 127), (4000, 90), f=("peak", 2000, 110), lfo=("Filt Freq", 80, "dn", 40), dr=80, fx=1), C(5000, 50, 36, "noise", ms2=260, f=("peak", 6000, 100), dr=90), dist("fold", 70, 40, 90, 60, 70))
kit("Experimental", "Zero Gravity", 90, "sparse", K8(40, 1800, 2, 20, 48), SWELL(38, 2200, 70, 300, wob="4/1", pan=-10), MURK(57, 2600, 110, .5, "4/1", 600, pan=14, att=30, lv=-3),
    S(1200, 900, 30, "sin", mix=90, noise=110, att=20, f=("bp", 2400, 90), lfo=("Filt Freq", 50, "sin", 20), fx=1), C(1800, 2200, 34, "sin", (2703, 80), (905, 80), att=20, f=("off", 1), fx=1, lv=-3), C(7000, 200, 30, "noise", ms2=900, att=10, f=("bp", 7000, 80), lfo=("Filt Freq", 50, "tri", 14), fx=1), verb(90, 118, 60, 20, 65))
kit("Experimental", "Machine Prayer", 100, "lowtechno", K9(46, 420, 6.5, 140, 110, 86, "click", 40, 46), THROB(46, 1500, "1/8", "rec", 260, 90), BOOM(73, 700, 18, fx=1),
    S(98, 420, 40, "rec", mix=70, noise=30, f=("bp", 500, 80), rep=3, att=5, dr=100, fx=1), C(233, 1300, 24, "rec", (349, 127), (523, 120, "rec"), f=("bp", 1200, 40), fx=1), C(1900, 90, 24, "rec", (2850, 120, "rec"), (950, 110, "rec"), ms2=600, f=("bp", 3800, 60), fx=1), ring(73, "tri", 45))
kit("Experimental", "Static Garden", 108, "glitch", K9(50, 300, 6, 100, 127, 50, "click", 100), D(1760, 12, 12, "sin", tr=("tick", 127, 127), pan=-50, fx=1), D(2637, 10, 12, "sin", tr=("drip", 127, 110), pan=50, fx=1),
    S(4000, 30, 14, "sin", mix=110, noise=20, rep=7, att=2, f=("bp", 6000, 60), lfo=("Repeat", 60, "rnd", "1/8")), C(10000, 600, 50, "noise", f=("bp", 9000, 90), sr=70, lfo=("Volume", 90, "rnd", 78), lv=-6, pan=-10), C(9000, 10, 12, "noise", ms2=60, f=("hp", 10000), lfo=("Pan", 100, "rnd", "1/16")), verb(5, 98, 100, 110, 44))
kit("Experimental", "Total Collapse", 170, "broken", K9(52, 330, 8, 150, 127, 100, "kick", 70, 56), DIVE(41, 1100, 6, 800, "saw", 420, dr=120, sr=80), CRUNCH(1100, 260, 20, 62, fx=1),
    S(160, 380, 70, "saw", mix=100, rep=5, att=4, f=("lp", 5000, 60), dr=56, sr=88, fx=1), C(1100, 600, 60, "saw", (1730, 127, "noise"), (330, 127, "rec"), f=("bp", 2500, 60), dr=52, sr=90, fx=1), C(4000, 60, 60, "noise", ms2=300, f=("hp", 4000), dr=52, sr=96, fx=1), dist("fold", 60, 30, 90, 50, 55))

kit("Dub", "Minor Smoke", 122, "lowdub", K9(47, 400, 4.8, 120, 40, 50), SUB(46.2, 1000, 330, "4/1", "saw"), CONGA(233, 150, 18, fx=1),
    RIM(fx=1, pan=-16), C(5000, 90, 18, "noise", f=("bp", 3600, 40), pan=22), HAT(26, 190), delay(122, .75, 58, 88, 46))
kit("Dub", "Harbour Mist", 118, "lowdub", K8(46, 620, 2.6, 34, 44), SWELL(41, 1600, 60, 260, "tri", "4/1"), QUAKE(1800, 150, "2/1", 90, lv=-5),
    RIM(fx=1), C(6000, 1300, 56, "noise", att=10, f=("bp", 2400, 10), lv=-10), HAT(24, 160, 7000), verb(40, 104, 40, 30, 46))
kit("Dub", "Long Echo", 128, "lowdub", K9(50, 340, 5.5, 115, 70, 56), BOOM(58, 420, -10, fx=1), BLOCK(880, 40, 24, fx=1),
    RIM(fx=1, pan=18), C(1700, 80, 18, "rec", (2500, 80, "rec"), (1200, 60), f=("hp", 2000), pan=-20), HAT(30, 220), delay(128, .75, 66, 94, 50))
kit("Dub", "Grey Room", 124, "lowdub", K9(48, 380, 5, 120, 50, 58, "kick2", 30), MURK(43, 900, 70, .5, "1/1", 500, sr=96), SHAKE(40, 4400, -20, fx=1),
    S(300, 60, 16, "sin", mix=80, f=("bp", 1800, 40), fx=1), C(3000, 60, 18, "noise", f=("bp", 5200, 50), pan=-22), HAT(22, 150, 9000), delay(124, .375, 60, 90, 44, 1))
kit("Dub", "Fathom", 116, "lowdub", K8(43, 900, 2.2, 24, 46), SUB(36.7, 1900, 300, "4/1", "saw", 30), DIVE(49, 1500, 2.6, 1400, "tri", 500, pan=16, lv=-3),
    RIM(fx=1, pan=-20), C(4000, 120, 20, "noise", f=("bp", 1400, 70), fx=1, pan=20), HAT(24, 170, 8000), verb(70, 112, 34, 20, 50))
kit("Dub", "Rust Pulse", 126, "lowdub", K9(49, 360, 5.5, 120, 80, 72), THROB(49, 900, "1/12", "rec", 280, 80), METAL(277, 120, -20, fx=1),
    RIM(fx=1), C(5200, 60, 18, "rec", (3700, 90, "rec"), (6100, 70), f=("hp", 6000), pan=20), HAT(28, 220), delay(126, .75, 70, 86, 44))

kit("Electro", "Planet Core", 124, "lowelectro", K8(47, 950, 2.4, 60, 44), DIVE(43.7, 1000, 7, 520, "tri", 900), TOM(131, 220, 18, 60, 2.4, fx=1),
    SNARE(190, 200, fx=1), CLAP(1200, 220, fx=1), C(5400, 34, 18, "rec", (8100, 80, "rec"), (3700, 60, "rec"), ms2=240, f=("hp", 8200)), verb(12, 72, 80, 90, 32))
kit("Electro", "Rubber Bass", 126, "lowelectro", K8(48, 700, 2.6, 60, 42), GROWL(49, 380, 320, "1/2", 90, 40, fx=0), CONGA(294, 90, 20),
    SNARE(200, 170, fx=1), CLAP(1300, 190, fx=1), C(6000, 32, 18, "rec", (7600, 90, "rec"), (4200, 80, "rec"), ms2=230, f=("hp", 7800)), verb(8, 56, 76, 80, 24))
kit("Electro", "Buried Wires", 122, "lowelectro", K8(49, 760, 2.4, 60, 46), GROWL(38.9, 1000, 380, "1/8", 112, 46), CRUNCH(1500, 70, -18, 74),
    SNARE(210, 160), CLAP(1800, 150, fx=1), C(5600, 30, 18, "rec", (3900, 110, "saw"), (8300, 90), ms2=200, f=("hp", 7000)), delay(122, .75, 84, 50, 28, 0))
kit("Electro", "Slow Machine", 116, "lowwave", K9(51, 330, 5.5, 115, 90, 66, "kick", 40), SWELL(43.7, 1500, 80, 330, wob="2/1"), TOM(110, 360, 22, 90, 2.2, fx=1),
    SNARE(180, 280, fx=1), CLAP(1100, 240, fx=1), HAT(44, 260), verb(24, 90, 72, 40, 40))
kit("Techno", "Night Weight", 132, "lowtechno", K9(49, 370, 6.5, 130, 90, 80), DIVE(41, 700, 3, 420, "saw", 420, dr=90), KNOCK(233, 100, 16, fx=1),
    SNARE(210, 160), CLAP(1600, 170, fx=1), HAT(34, 260, 7600), verb(14, 76, 72, 80, 36))
kit("Techno", "Heavy Twins", 134, "lowtechno", K9(51, 340, 6.5, 120, 100, 78), GROWL(43.7, 800, 280, "1/1", 88, 50, 1.02), BOOM(82, 260, 14, fx=1),
    SNARE(220, 150), CLAP(1700, 150), HAT(30, 230, 8200), delay(134, .75, 80, 52, 24, 0))
kit("Techno", "Sonar Deep", 126, "lowtechno", K9(48, 370, 5.2, 120, 60, 58), MURK(46, 1400, 60, 2, "4/1", 380), TICK(1900, -20, "drip", fx=1),
    RIM(pan=16), C(3000, 70, 20, "noise", f=("bp", 5600, 60), pan=-16), HAT(24, 170, 9000), delay(126, .75, 78, 92, 48))
kit("Techno", "Nebula Drop", 129, "lowtechno", K9(49, 360, 5.8, 120, 70, 64), DIVE(46, 1500, 4.6, 1000, "sin", 800), CONGA(370, 80, 20, fx=1),
    RIM(pan=-14), CLAP(1700, 140, lv=-3), HAT(26, 190, 8800), delay(129, .375, 82, 72, 40, 1))

kit("Techno", "Black Concrete", 136, "rumble", K9(45, 430, 6.5, 140, 80, 92, "kick2", 30), D(36.7, 560, 66, up=(1.15, 80), f=("lp", 100, 10), dr=100, att=3, fx=1), KNOCK(139, 160, -18, fx=1),
    S(120, 200, 26, mix=104, noise=60, f=("bp", 620, 50), dr=90, fx=1), C(311, 340, 26, "rec", (466, 120, "rec"), (659, 100), f=("bp", 900, 60), fx=1, pan=18), C(6100, 30, 20, "noise", ms2=190, f=("hp", 7600), dr=50), verb(36, 96, 20, 24, 40))
kit("Techno", "Furnace", 142, "hard", K9(47, 400, 8, 150, 110, 104, "kick", 44, 48), D(46.2, 240, 66, "saw", f=("lp2", 260, 50, 60), dr=100, lv=-7), D(185, 180, 30, "rec", lv=-2, fm=(100, 196, "rec"), f=("bp", 800, 60), dr=100, fx=1, pan=20),
    S(165, 170, 34, mix=104, f=("bp", 1300, 30), dr=112, tr=("snare", 60, 14), fx=1), C(620, 260, 34, "rec", (877, 127, "rec"), (1240, 110, "rec"), f=("bp", 1600, 50), dr=80, fx=1, pan=-20), C(4300, 36, 28, "rec", (6100, 120, "rec"), (2900, 100, "rec"), ms2=170, f=("hp", 6400), dr=90), dist("tube", 70, 16, 50, 50, 46))
kit("Techno", "Night Shift", 130, "minimal", K9(47, 400, 5.6, 125, 50, 66, "kick2", 30), D(98, 140, 24, "sin", fm=(70, 104), f=("lp", 900, 40), fx=1, pan=-26), D(147, 120, 24, "sin", fm=(80, 208), lfo=("FM Amt", 40, "tri", "2/1"), f=("lp", 1400, 40), fx=1, pan=26),
    S(280, 70, 18, mix=70, f=("bp", 1100, 60), fx=1), C(2100, 120, 20, "noise", f=("bp", 1700, 80), lfo=("Filt Freq", 34, "sin", "2/1"), fx=1, pan=14), C(7200, 24, 16, "noise", ms2=150, f=("hp", 8800)), delay(130, .75, 44, 80, 44))
kit("Techno", "Cold Storage", 127, "hypno", K9(46, 420, 5.2, 130, 44, 70, "kick2", 26), QUAKE(1200, 180, "4/1", 96, pan=-10), THROB(46, 1100, "1/8", "tri", 330, 80, pan=8),
    S(220, 110, 20, mix=88, f=("bp", 900, 50), fx=1), C(1400, 700, 36, "noise", att=8, f=("bp", 1200, 80), lfo=("Filt Freq", 36, "tri", "4/1"), fx=1, lv=-6), C(8200, 26, 18, "noise", ms2=180, f=("hp", 9000), dr=20), verb(60, 106, 28, 20, 42))
kit("Techno", "Low Ceiling", 133, "four", K9(48, 380, 7, 135, 80, 88, "kick", 34), D(49, 170, 54, "saw", f=("lp2", 210, 80, 40), dr=90, lfo=("Filt Freq", 28, "sin", "1/1")), D(233, 90, 26, "rec", fm=(90, 247, "rec"), f=("bp", 700, 70), dr=70, fx=1, pan=-22),
    S(170, 150, 26, mix=100, f=("bp", 1500, 20), dr=90, fx=1), CLAP(900, 170, dr=90, fx=1), C(5400, 34, 24, "noise", ms2=230, f=("bp", 7000, 50), dr=70), verb(8, 60, 34, 60, 30))
kit("Electro", "Sector Nine", 128, "electro", K8(46, 900, 2.4, 60, 50), D(65.4, 150, 40, "rec", f=("lp2", 420, 70, 40), dr=70, vel=("Filt Freq", 40)), D(311, 70, 20, "rec", fm=(70, 330, "rec"), f=("bp", 1100, 60), fx=1, pan=22),
    S(170, 170, 24, mix=92, f=("hp", 600), dr=70, tr=("snare", 60, 18)), CLAP(900, 180, dr=80, fx=1), C(4700, 28, 18, "rec", (6600, 110, "rec"), (3100, 90, "rec"), ms2=190, f=("hp", 6800), dr=40), delay(128, .75, 56, 60, 34))
kit("Electro", "Empty Highway", 121, "lowwave", K8(45, 820, 2.5, 50, 46), SUB(43.7, 700, 420, "2/1", "saw", 28, fx=0), TOM(98, 420, 20, 40, 2, fx=1),
    S(175, 240, 30, mix=90, f=("hp", 450), dr=60, tr=("snare", 60, 20), fx=1), CLAP(850, 220, fx=1), C(5900, 32, 18, "rec", (4300, 100, "rec"), (7700, 80), ms2=220, f=("hp", 7400)), verb(28, 92, 44, 50, 38))
kit("Electro", "Reactor", 134, "electro", K9(49, 360, 6.5, 125, 110, 86, "click", 40), D(49, 130, 44, "rec", fm=(40, 98, "saw"), f=("lp2", 520, 90, 60), dr=90, vel=("Filt Freq", 50)), D(139, 110, 26, "saw", fm=(110, 147, "rec"), f=("bp", 1000, 70), dr=80, fx=1, pan=-20),
    S(185, 150, 28, "rec", mix=98, f=("hp", 800), dr=96), CLAP(1200, 140, dr=96, fx=1), C(3900, 30, 24, "rec", (5700, 127, "rec"), (2300, 110, "rec"), ms2=160, f=("hp", 6000), dr=70), dist("fold", 30, 20, 60, 66, 40))
kit("Electro", "Silent Factory", 125, "broken", K8(48, 700, 2.6, 80, 54), D(73.4, 200, 36, "sin", fm=(110, 78), f=("lp", 800, 40), dr=70, fx=1, pan=-14), D(554, 60, 20, "sin", fm=(120, 587, "rec"), f=("bp", 1500, 60), fx=1, pan=24),
    S(150, 180, 26, mix=96, f=("bp", 1100, 30), dr=80, fx=1), C(415, 420, 24, "rec", (622, 120, "rec"), (880, 90), f=("bp", 1400, 50), fx=1, pan=-22), C(5100, 26, 18, "rec", (3600, 120, "saw"), (7300, 90), ms2=180, f=("hp", 6900)), ring(92, "sin", 30))
kit("Dub", "Black Water", 114, "lowdub", K8(42, 980, 2.1, 24, 52), SWELL(32.7, 1900, 70, 340, wob="4/1", amt=34), MURK(49, 1300, 90, .5, "2/1", 360, pan=-14, lv=-4),
    S(260, 60, 18, "sin", mix=80, f=("bp", 1000, 50), fx=1), C(1800, 1400, 60, "noise", att=10, f=("bp", 900, 30), lv=-10, sr=100), C(6200, 26, 18, "noise", ms2=170, f=("bp", 5200, 30), sr=106), delay(114, .75, 32, 90, 50))
kit("Dub", "Basement Fog", 126, "lowdub", K9(46, 420, 5, 125, 40, 62, "kick2", 24), GROWL(41.2, 1300, 210, "4/1", 70, 30, 1.008, sr=100), SHAKE(80, 1800, 18, sr=88, fx=1),
    S(240, 60, 18, mix=84, f=("bp", 1200, 40), fx=1, pan=-14), C(2400, 1100, 56, "noise", att=10, f=("bp", 1900, 10), lv=-11, sr=92), C(7000, 24, 18, "noise", ms2=190, f=("hp", 7200), sr=108), verb(56, 110, 26, 20, 44))
kit("Dub", "Slow Tide", 108, "dub", K8(41, 1150, 2, 20, 50), D(49, 760, 74, "tri", f=("lp", 170, 20), lfo=("Volume", 24, "sin", "1/6"), lv=-2), QUAKE(1700, 150, "4/1", 84, pan=16, lv=-4),
    S(150, 200, 28, mix=88, noise=70, f=("lp", 1400, 40), fx=1), C(900, 600, 28, "noise", f=("bp", 700, 90), lfo=("Filt Freq", 44, "sin", 20), fx=1, lv=-5), C(5200, 40, 20, "noise", ms2=260, f=("bp", 4400, 40)), delay(108, .75, 30, 92, 52))
kit("Experimental", "Buried Radio", 118, "glitch", K9(47, 380, 6, 130, 100, 78, "kick2", 30), QUAKE(900, 125, "1/8", 100, sr=64, pan=-14), CRUNCH(2000, 90, 28, 50, fx=1),
    S(320, 140, 30, mix=110, noise=70, sr=64, f=("bp", 1500, 60), fx=1), C(2200, 900, 50, "noise", att=6, sr=60, f=("bp", 1800, 80), lfo=("Volume", 70, "rnd", 70), lv=-6, fx=1), C(4600, 20, 24, "noise", ms2=140, sr=74, f=("hp", 4200)), delay(118, .375, 46, 84, 44, 1))
kit("Experimental", "Nerve", 144, "broken", K9(51, 300, 8, 130, 127, 98, "click", 70, 48), GROWL(46.2, 420, 290, "1/16", 100, 46, 1.06, dr=110), METAL(440, 70, 24, fx=1),
    S(200, 160, 40, "saw", mix=96, rep=4, att=3, f=("bp", 1600, 50), dr=100, fx=1), C(730, 240, 40, "rec", (777, 127, "rec"), (1460, 120, "rec"), f=("bp", 1900, 60), dr=60, fx=1), C(3700, 24, 30, "rec", (3920, 127, "rec"), (1900, 127, "rec"), ms2=150, f=("hp", 5200), dr=70), dist("fold", 50, 40, 64, 56, 50))
kit("Experimental", "Rust Belt", 122, "lowtechno", K9(46, 420, 7, 140, 110, 92, "kick", 30), THROB(41, 900, "1/16", "rec", 300, 100, dr=100), METAL(165, 300, 22, fx=1),
    S(110, 300, 40, "rec", mix=88, noise=70, f=("bp", 700, 70), rep=3, att=4, dr=104, fx=1), C(277, 1100, 26, "rec", (293, 127, "rec"), (587, 110, "rec"), f=("bp", 1000, 60), fx=1), C(2300, 60, 26, "rec", (3300, 120, "rec"), (1250, 110, "rec"), ms2=340, f=("bp", 3600, 50), dr=50, fx=1), ring(58, "tri", 38))
kit("Experimental", "Dark Matter", 98, "sparse", K8(41, 1900, 2, 20, 56), SWELL(34.6, 2300, 80, 280, wob="4/1", pan=-10), QUAKE(2600, 160, "2/1", 100, pan=16, lv=-3),
    S(180, 700, 34, mix=100, noise=60, att=14, f=("bp", 700, 90), lfo=("Filt Freq", 44, "sin", 20), fx=1), C(620, 2000, 36, "sin", (659, 100), (311, 90), att=16, f=("lp", 1700, 30), fx=1, lv=-3), C(4200, 90, 28, "noise", ms2=700, att=6, f=("bp", 3600, 80), lfo=("Filt Freq", 44, "tri", 16), fx=1), verb(80, 116, 30, 16, 56))
kit("Experimental", "Broken Lung", 110, "glitch", K9(48, 380, 6, 130, 90, 84, "kick2", 34), QUAKE(1300, 110, "1/2", 100, dr=100), CRUNCH(620, 160, 24, 66, fx=1),
    S(260, 240, 40, mix=120, noise=50, rep=6, att=5, f=("bp", 900, 80), dr=80, fx=1), C(1200, 800, 44, "noise", att=12, f=("bp", 1000, 100), lfo=("Filt Freq", 60, "up", "1/1"), fx=1, lv=-4), C(5200, 18, 20, "noise", ms2=220, f=("bp", 4600, 90), lfo=("Pan", 80, "rnd", "1/16")), delay(110, .25, 40, 86, 46, 1))

kit("Techno", "Dead Signal", 134, "lowtechno", K9(47, 400, 6.8, 135, 80, 88, "kick2", 34), THROB(43.7, 1000, "1/12", "saw", 250, 90), CRUNCH(1300, 90, -16, 58, fx=1),
    S(180, 140, 26, mix=100, f=("bp", 1400, 30), dr=80, fx=1), CLAP(1000, 150, dr=80, fx=1), HAT(26, 200, 7600), verb(18, 80, 36, 50, 36))
kit("Techno", "Undertow", 131, "lowtechno", K9(46, 420, 6, 135, 50, 78, "kick2", 26), SUB(41, 1200, 380, "1/1", "saw", 34), BLOCK(660, 50, 18, fx=1),
    S(200, 110, 24, mix=96, f=("bp", 1100, 40), dr=70, fx=1), CLAP(850, 150, dr=70, fx=1), HAT(24, 210, 7000), verb(30, 88, 26, 30, 34))
kit("Techno", "Iron Depth", 129, "lowtechno", K9(47, 400, 6, 130, 60, 80, "kick2", 30), MURK(43.7, 1700, 120, 1.5, "2/1", 520), METAL(208, 260, 18, fx=1),
    S(170, 150, 26, mix=100, f=("bp", 1300, 30), dr=80, fx=1), CLAP(900, 170, fx=1), HAT(26, 210, 7200), verb(44, 104, 30, 30, 42))
kit("Techno", "Sleepless", 138, "lowtechno", K9(48, 380, 7.2, 135, 90, 92, "kick", 34), GROWL(49, 300, 340, "2/1", 80, 50, fx=0), ZAP(98, 70, 18, fx=1),
    S(190, 130, 28, mix=102, f=("bp", 1500, 30), dr=96, fx=1), CLAP(1100, 130, dr=90, fx=1), HAT(24, 170, 7800), delay(138, .75, 42, 76, 40))
kit("Techno", "Red Corridor", 132, "lowtechno", K9(47, 390, 6.4, 130, 70, 84, "kick2", 32), DIVE(43.7, 1400, 2.4, 1300, "saw", 360, dr=90), TOM(87, 300, -14, 30, 1.6, fx=1),
    S(175, 160, 28, mix=100, f=("bp", 1200, 30), dr=84, fx=1), CLAP(950, 160, dr=84, fx=1), HAT(28, 220, 7000), verb(22, 90, 30, 40, 40))
kit("Electro", "Deep Space Line", 128, "lowelectro", K8(46, 860, 2.4, 60, 48), SWELL(41, 1300, 50, 280, "rec", "4/1"), ZAP(140, 120, 20, fx=1),
    SNARE(175, 180, fx=1), CLAP(950, 190, fx=1), C(5200, 30, 18, "rec", (7100, 90, "rec"), (3500, 80, "rec"), ms2=200, f=("hp", 7200)), verb(34, 98, 44, 40, 42))
kit("Electro", "Cold Circuit", 130, "lowelectro", K8(48, 720, 2.6, 70, 50), THROB(46.2, 600, "1/16", "rec", 360, 100, fx=0), TICK(880, 22, "click2", fx=1),
    SNARE(180, 160), CLAP(1000, 160, dr=80, fx=1), C(5000, 26, 18, "rec", (6900, 100, "rec"), (3300, 90, "rec"), ms2=170, f=("hp", 7000)), delay(130, .75, 52, 66, 38))
kit("Electro", "Power Grid", 127, "lowelectro", K9(49, 360, 6, 125, 90, 78, "kick2", 36), GROWL(43.7, 700, 420, "1/4", 94, 50, 1.03, fx=0), METAL(330, 90, 20, fx=1),
    SNARE(185, 170, fx=1), CLAP(1050, 170, dr=80, fx=1), C(5300, 28, 18, "rec", (7300, 100, "rec"), (3700, 90, "rec"), ms2=180, f=("hp", 7000)), verb(10, 62, 46, 60, 28))
kit("Electro", "Central Unit", 124, "lowelectro", K8(47, 780, 2.5, 70, 50), MURK(46.2, 520, 127, 3, "1/2", 800), KNOCK(165, 110, -16, fx=1),
    SNARE(180, 170), CLAP(950, 170, dr=70, fx=1), C(4900, 26, 18, "rec", (3500, 110, "saw"), (7000, 90), ms2=170, f=("hp", 6800)), ring(65, "sin", 28))
kit("Electro", "Far Transmission", 120, "lowwave", K8(46, 840, 2.4, 50, 48), DIVE(41, 2100, 4, 1900, "tri", 800), SHAKE(70, 2600, 20, sr=80, fx=1),
    SNARE(170, 220, fx=1), CLAP(900, 200, fx=1), HAT(30, 200, 7200), delay(120, .75, 44, 84, 46))
kit("Electro", "Last Commuter", 126, "lowelectro", K9(48, 370, 5.6, 125, 70, 74, "kick2", 34), SUB(49, 520, 460, "2/1", "rec", 30, fx=0), TOM(123, 260, 18, 70, fx=1),
    SNARE(175, 180, fx=1), CLAP(950, 180, fx=1), C(5100, 28, 18, "rec", (6800, 100, "rec"), (3600, 90, "rec"), ms2=190, f=("hp", 7100)), verb(20, 82, 40, 50, 34))
kit("Dub", "Concrete Echo", 125, "lowdub", K9(46, 420, 5.2, 128, 44, 66, "kick2", 26), BOOM(52, 520, 0, fx=1), CRUNCH(1000, 60, 20, 70, fx=1),
    RIM(fx=1, pan=-18), C(1600, 90, 18, "noise", f=("bp", 1500, 60), fx=1, pan=20), HAT(22, 170, 7600), delay(125, .75, 36, 94, 54))
kit("Dub", "Ash", 119, "lowdub", K8(43, 860, 2.2, 22, 50), QUAKE(1900, 170, "4/1", 78, sr=92), BOOM(69, 360, -16, fx=1),
    RIM(fx=1), C(1700, 1300, 58, "noise", att=10, f=("bp", 1300, 20), lv=-10, sr=90), HAT(22, 150, 6400), verb(60, 110, 24, 20, 48))
kit("Experimental", "Hollow", 123, "lowtechno", K9(46, 420, 6, 135, 90, 82, "kick2", 30), MURK(38.9, 1900, 127, .5, "1/1", 460), BLOCK(430, 90, 20, fx=1),
    S(150, 220, 34, mix=108, f=("bp", 800, 60), dr=90, fx=1), C(466, 300, 28, "rec", (494, 127, "rec"), (932, 110), f=("bp", 1300, 60), fx=1), HAT(22, 180, 6800), verb(50, 106, 28, 24, 46))
kit("Experimental", "Mainframe Dream", 116, "glitch", K9(47, 390, 6, 130, 90, 80, "click", 40), THROB(41, 800, "1/16", "saw", 420, 110, sr=70), CRUNCH(1700, 60, -20, 46, fx=1),
    S(165, 200, 34, mix=104, sr=80, f=("bp", 1100, 40), dr=80, fx=1), CLAP(900, 180, sr=80, fx=1), HAT(22, 160, 6600, sr=86), delay(116, .375, 40, 84, 46, 1))

# ------------------------------------------------------------------ 25 more: deep and slow, or only drums
PERC = lambda hz=5200, ms=34, oh=200, **k: C(hz, ms, 18, "rec", (hz * 1.41, 100, "rec"), (hz * .73, 90, "rec"), ms2=oh, f=("hp", 7000), **k)
RIDE = lambda hz=4100, ms=700, **k: C(hz, ms, 24, "rec", (hz * 1.33, 100, "rec"), (hz * .77, 90, "rec"), f=("hp", 6000), **{**dict(lv=-4), **k})
kit("Techno", "Pressure Hull", 135, "lowtechno", K9(46, 420, 6.6, 135, 70, 88, "kick2", 30), DIVE(38.9, 1800, 4, 1400, "saw", 400, dr=100), KNOCK(147, 130, 18, fx=1),
    S(160, 150, 26, mix=100, f=("bp", 1200, 40), dr=90, fx=1), CLAP(950, 170, dr=84, fx=1), HAT(26, 200, 7000), verb(30, 96, 26, 30, 38))
kit("Techno", "Slow Collapse", 130, "lowtechno", K9(45, 440, 6, 140, 50, 80, "kick2", 26), GROWL(36.7, 2200, 260, "2/1", 92, 46, 1.01), BOOM(65, 420, -14, fx=1),
    S(140, 180, 28, mix=108, noise=80, f=("bp", 800, 50), dr=90, fx=1), C(1100, 500, 34, "noise", att=6, f=("bp", 1400, 70), fx=1, lv=-6), HAT(24, 180, 7600), verb(60, 108, 24, 20, 44))
kit("Techno", "Tom Ritual", 132, "tribal", K9(49, 370, 6, 125, 70, 74, "kick2", 34), TOM(92, 300, -22, 70), TOM(138, 220, 22, 70),
    S(330, 60, 16, "sin", mix=56, f=("bp", 1700, 50), fx=1), C(4000, 60, 20, "noise", f=("bp", 5200, 40), pan=16), HAT(24, 170, 8000), delay(132, .75, 50, 60, 34))
kit("Techno", "Engine Room", 138, "hard", K9(48, 380, 7.6, 145, 110, 100, "kick", 40, 46), THROB(46.2, 700, "1/16", "saw", 300, 110, dr=110), METAL(233, 150, 20, fx=1),
    S(180, 150, 32, mix=104, f=("bp", 1500, 30), dr=108, tr=("snare", 60, 18), fx=1), CLAP(1300, 140, dr=100, fx=1), PERC(4600, 34, 170, dr=80), dist("tube", 60, 14, 54, 56, 44))
kit("Techno", "Concrete Lung", 128, "rumble", K9(46, 420, 5.8, 135, 44, 78, "kick2", 24), QUAKE(1000, 190, "1/2", 100), CONGA(196, 150, -20, fx=1),
    S(210, 100, 22, mix=94, f=("bp", 1000, 50), fx=1), CLAP(850, 160, fx=1), HAT(22, 170, 7400), verb(44, 102, 22, 20, 42))
kit("Techno", "Bunker Drums", 140, "tribal", K9(50, 340, 7.4, 130, 110, 94, "kick", 40), BOOM(78, 260, -18, fx=1), CRUNCH(1500, 80, 20, 64, fx=1),
    S(200, 130, 30, mix=100, f=("hp", 700), dr=100, tr=("snare", 60, 22)), C(900, 110, 24, "noise", f=("bp", 2600, 60), fx=1, pan=-16), PERC(5600, 28, 160, dr=70), comp(-24, 4, 10, 30, 52))
kit("Techno", "Dead Weight", 126, "lowtechno", K9(45, 440, 5.4, 135, 40, 72, "kick2", 22), SWELL(41, 1400, 70, 300, "rec", "2/1"), BLOCK(590, 60, 22, fx=1),
    S(170, 160, 26, mix=100, f=("bp", 900, 40), dr=80, fx=1), CLAP(900, 190, fx=1), HAT(22, 190, 6800), delay(126, .75, 34, 86, 44))
kit("Techno", "Low Orbit", 129, "hypno", K9(47, 400, 5.6, 130, 50, 70, "kick2", 28), MURK(41, 1600, 100, .5, "4/1", 520), DIVE(61.7, 600, 3, 500, "sin", 600, pan=14, lv=-4),
    S(260, 70, 18, mix=76, f=("bp", 1300, 50), fx=1), RIDE(4300, 500, pan=12), HAT(24, 180, 8200), verb(50, 104, 30, 24, 40))
kit("Dub", "Tidal Floor", 120, "lowdub", K8(43, 860, 2.2, 24, 46), SUB(38.9, 1700, 360, "2/1", "saw", 34), CONGA(208, 160, 20, fx=1),
    RIM(fx=1, pan=-18), C(1500, 1200, 58, "noise", att=10, f=("bp", 1100, 30), lv=-10), HAT(22, 160, 7000), delay(120, .75, 32, 92, 50))
kit("Dub", "Drowned Tower", 112, "dub", K8(41, 1100, 2, 22, 50), DIVE(34.6, 2400, 4, 2100, "tri", 700), BLOCK(480, 110, -22, fx=1),
    S(180, 150, 24, "sin", mix=86, noise=70, f=("bp", 900, 50), fx=1), C(1700, 160, 22, "noise", f=("bp", 1300, 80), fx=1, pan=18), HAT(26, 210, 6200), verb(70, 114, 26, 20, 50))
kit("Dub", "Heavy Steam", 124, "steppers", K9(47, 390, 5, 120, 40, 58, "kick2", 26), THROB(43.7, 1100, "1/8", "tri", 420, 90), SHAKE(90, 2200, 20, sr=90, fx=1),
    RIM(fx=1), CLAP(850, 200, fx=1), HAT(24, 190, 6600), delay(124, .75, 38, 90, 48))
kit("Dub", "Cellar Echo", 122, "lowdub", K9(46, 410, 4.8, 125, 34, 56, "kick2", 22), BOOM(55, 640, -6, fx=1), KNOCK(262, 90, 24, fx=1),
    S(240, 60, 18, mix=84, f=("bp", 1100, 50), fx=1), C(2000, 100, 20, "noise", f=("bp", 1800, 60), fx=1, pan=-22), HAT(22, 170, 7200), delay(122, .75, 36, 94, 52))
kit("Dub", "Mud Level", 116, "lowdub", K8(42, 940, 2.1, 22, 52), GROWL(34.6, 2100, 230, "4/1", 76, 36, 1.007, sr=100), QUAKE(1500, 150, "2/1", 80, pan=-16, lv=-5),
    RIM(fx=1, pan=18), C(1300, 1400, 60, "noise", att=10, f=("bp", 900, 20), lv=-11, sr=94), HAT(20, 150, 6000), verb(66, 112, 20, 18, 48))
kit("Dub", "Night Harbour", 118, "steppers", K8(44, 780, 2.4, 30, 48), SWELL(41.2, 1100, 44, 280, "tri", "4/1"), TOM(104, 300, 20, 30, 1.6, fx=1),
    RIM(fx=1, pan=-14), C(2600, 90, 20, "rec", (3700, 90, "rec"), (1900, 70), f=("hp", 2400), fx=1, pan=16), HAT(24, 200, 7200), delay(118, 1, 34, 88, 50))
kit("Electro", "Undervolt", 125, "lowelectro", K8(45, 1000, 2.4, 60, 52), DIVE(43.7, 1300, 4.4, 800, "rec", 420, dr=76), ZAP(110, 80, 20),
    SNARE(175, 180, fx=1), CLAP(950, 180, fx=1), PERC(4900, 28, 180), verb(18, 74, 44, 50, 30))
kit("Electro", "Machine Funeral", 118, "lowwave", K8(42, 1300, 2.2, 50, 58), SWELL(36.7, 1700, 80, 320, "rec", "2/1"), TOM(82, 460, -20, 90, 2.4, fx=1),
    S(165, 280, 36, mix=96, f=("hp", 350), dr=84, tr=("snare", 70, 16), fx=1), CLAP(900, 240, rep=5, fx=1), HAT(30, 220, 6800), verb(36, 100, 36, 60, 44))
kit("Electro", "Cable Snake", 130, "lowelectro", K9(49, 350, 6.4, 125, 100, 84, "click", 40), MURK(46.2, 480, 127, 4, "1/8", 700, fx=0), CRUNCH(1900, 60, 22, 60, fx=1),
    SNARE(185, 150), CLAP(1100, 150, dr=84, fx=1), PERC(4300, 26, 160, dr=60), dist("fold", 24, 16, 56, 60, 36))
kit("Electro", "Iron Pulse", 127, "electro", K8(47, 820, 2.5, 70, 52), BOOM(73, 300, -14), METAL(311, 90, 20, fx=1),
    SNARE(180, 170, fx=1), CLAP(1000, 170, fx=1), PERC(5100, 26, 180, dr=50), delay(127, .75, 48, 56, 34))
kit("Electro", "Sub Station", 123, "lowelectro", K8(43, 1500, 2.2, 56, 60), THROB(49, 900, "1/8", "rec", 340, 80, fx=0), CONGA(330, 80, -18),
    SNARE(170, 200, fx=1), CLAP(900, 210, rep=5, fx=1), PERC(5400, 30, 210), verb(14, 66, 50, 60, 28))
kit("Electro", "Ghost Relay", 131, "lowelectro", K9(48, 360, 6, 125, 90, 78, "kick2", 36), MURK(43.7, 700, 127, 2, "1/1", 700), TICK(1500, 24, "click2", fx=1),
    SNARE(190, 150), CLAP(1000, 160, dr=76, fx=1), PERC(4700, 24, 160), ring(48, "sin", 24))
kit("Experimental", "Tectonic", 104, "sparse", K8(40, 1900, 2, 22, 60), QUAKE(2800, 180, "2/1", 108, dr=110), DIVE(32.7, 2800, 3, 2600, "saw", 420, pan=10, dr=100, lv=-2),
    S(130, 420, 36, mix=112, noise=60, f=("bp", 600, 70), dr=90, fx=1), C(520, 1200, 34, "rec", (733, 120, "rec"), (311, 100), f=("bp", 900, 60), fx=1, lv=-3), HAT(40, 420, 5400, fx=1), verb(84, 116, 24, 18, 54))
kit("Experimental", "Tape Autopsy", 114, "glitch", K9(47, 390, 6, 130, 90, 84, "kick2", 34), DIVE(41, 900, 4.4, 700, "tri", 500, sr=66), CRUNCH(850, 130, -24, 46, fx=1),
    S(240, 160, 34, mix=112, noise=60, sr=66, f=("bp", 1100, 70), rep=4, att=4, fx=1), C(1500, 700, 44, "noise", att=8, sr=62, f=("bp", 1300, 80), lv=-5, fx=1), HAT(18, 140, 5600, sr=78), delay(114, .375, 38, 82, 44, 1))
kit("Experimental", "Furnace Heart", 121, "indu", K9(45, 440, 7, 145, 110, 98, "kick", 30), THROB(38.9, 1600, "1/12", "saw", 360, 110, dr=110), METAL(147, 340, 20, fx=1),
    S(120, 280, 40, "rec", mix=96, noise=70, f=("bp", 700, 60), dr=100, fx=1), C(330, 800, 28, "rec", (467, 127, "rec"), (701, 110, "rec"), f=("bp", 1100, 50), fx=1), PERC(3900, 40, 260, dr=70, fx=1), ring(41, "tri", 34))
kit("Experimental", "Pale Signal", 109, "sparse", K8(43, 1300, 2.2, 30, 54), SWELL(38.9, 2000, 90, 360, "saw", "1/1", sr=84), TICK(640, -26, "drip", fx=1),
    S(420, 120, 24, "sin", mix=88, noise=90, f=("bp", 1500, 80), fx=1), C(1900, 1500, 54, "noise", att=12, f=("bp", 1500, 90), lfo=("Filt Freq", 40, "sin", 18), fx=1, lv=-5), HAT(20, 260, 6200, fx=1), delay(109, 1, 30, 94, 52))
kit("Experimental", "Black Box", 146, "broken", K9(50, 310, 8, 135, 127, 100, "click", 60, 48), DIVE(41, 520, 4, 300, "rec", 400, dr=112), CRUNCH(2600, 60, 26, 42, fx=1),
    S(190, 140, 40, "saw", mix=104, rep=3, att=4, f=("bp", 1500, 50), dr=100, fx=1), C(690, 200, 38, "rec", (740, 127, "rec"), (1390, 120, "rec"), f=("bp", 1800, 60), dr=60, fx=1), PERC(3500, 22, 140, dr=70), dist("fold", 40, 36, 60, 58, 44))

# ------------------------------------------------------------------ 50 with synths: drum 2 and drum 3 are one instrument, tuned to C.
# Played together they give a chord of four notes. The two oscillators of a voice and the two voices are a few cents apart, so the sound floats.
note = lambda semis: 130.8128 * 2 ** (semis / 12)          # semitones above C2 = 130.8 Hz
rate = lambda hz: clip(((hz / 200) ** (1 / 3) - .0078) / .9922 * 127)
def _syn(d, cents): d["_kind"] = "synth"; d["Osc Fine"] = clip(cents * 1.26, -63, 64); return d
_count = [0]
def DUO(chord, ms, hz=900, reso=40, cents=6, w=("saw", "saw"), sl=40, att=0, wide=20, dr=36, move=22, slow="4/1", pluck=0, bal=62, ft="lp2", **k):
    """chord = (low, second, third, high) in semitones above C; move = how far the filter breathes; pluck = filter falls with each note, in ms"""
    out = []; _count[0] += 1; hz *= (2.2, 3.4, 2.7, 4.2, 3.0)[_count[0] % 5]
    for v, (a, b, side) in enumerate(((chord[0], chord[1], -1), (chord[2], chord[3], 1))):
        lfo = ("Filt Freq", max(move, 30), "xdn", rate(1000 / pluck), None, v + 2) if pluck else ("Filt Freq", move, "sin" if v else "tri", slow)
        out.append(_syn(D(note(a), ms, sl, w[0], fm=(bal, note(b), w[1], "mix"), f=(ft, hz * (1.25 if v else 1), reso, 16), dr=dr, att=att, pan=side * wide, **{**dict(fx=1, lfo=lfo, lv=3), **k}), side * cents))
    return out
def BELL(chord, ms, amount=44, ratio=12, cents=5, sl=30, wide=24, move=20, slow="4/1", w="sin", w2="sin", **k):
    """soft FM: electric piano, glass, bells. ratio = semitones between the note and its modulator"""
    return [_syn(D(note(a), ms, sl, w, fm=(amount, note(a + ratio), w2, "fm"), pan=side * wide, **{**dict(fx=1, lfo=("FM Amt", move, "sin" if side > 0 else "tri", slow), lv=3), **k}), side * cents) for a, side in ((chord[0], -1), (chord[1], 1))]
def LINE(low, high, ms=200, hz=500, cents=6, w=("saw", "rec"), reso=60, pluck=260, **k):
    """drum 2 the bass line, drum 3 the melody"""
    a = DUO((low, low, high, high), ms, hz, reso, cents, w, pluck=pluck, move=36, wide=0, **k); a[1]["Mix Pan"] = 18; a[1]["Filter Freq"] = min(127, a[1]["Filter Freq"] + 14); return a
# chords
M7 = (0, 10, 3, 7); M9 = (0, 7, 3, 14); M11 = (0, 10, 3, 17); SUS = (0, 7, 5, 14); OPEN = (0, 7, 12, 19); ADD9 = (0, 7, 14, 15); SIX = (-4, 3, 0, 7); SIX9 = (-4, 3, 7, 10); MIN = (0, 7, 3, 12); HIGH = (0, 7, 15, 22); QUART = (0, 5, 10, 15)
# drums around the synths
def dub(n, **k): return RIM(fx=1, pan=(-18, 16, 0)[n % 3]), C(1500 + 420 * (n % 5), (90, 1300, 130)[n % 3], (20, 58, 22)[n % 3], "noise", att=10 if n % 3 == 1 else 0, f=("bp", 1300 + 500 * (n % 4), 40), lv=-9 if n % 3 == 1 else -2, fx=int(n % 3 != 1), pan=(20, 0, -20)[n % 3]), HAT(20 + 3 * (n % 4), 150 + 20 * (n % 4), 6600 + 500 * (n % 5))
def tech(n): return S(175 + 9 * (n % 5), 130 + 14 * (n % 4), 26, mix=96, f=("bp", 1150 + 140 * (n % 4), 34), dr=66, fx=1), CLAP(900 + 130 * (n % 6), 150 + 16 * (n % 4), fx=1), HAT(24 + 3 * (n % 4), 190 + 18 * (n % 5), 7000 + 350 * (n % 5))
def elec(n): return SNARE(174 + 6 * (n % 6), 150 + 14 * (n % 5), fx=1), CLAP(950 + 110 * (n % 5), 160 + 15 * (n % 4), fx=1), PERC(4500 + 260 * (n % 6), 24 + 3 * (n % 4), 170 + 16 * (n % 4))
def wav(n): return S(166 + 7 * (n % 5), 220 + 26 * (n % 4), 34, mix=90, f=("hp", 380 + 40 * (n % 4)), dr=64, tr=("snare", 64, 20), fx=1), CLAP(900 + 90 * (n % 5), 210 + 20 * (n % 3), rep=5, fx=1), HAT(28 + 4 * (n % 4), 220 + 20 * (n % 3), 6800 + 300 * (n % 4))
k9 = lambda n: K9(46 + n % 5, 350 + 16 * (n % 6), 5 + .4 * (n % 5), 120 + 4 * (n % 5), 44 + 11 * (n % 5), 56 + 6 * (n % 5), "kick2", 24 + 4 * (n % 4))
k8 = lambda n: K8(43 + n % 6, 700 + 90 * (n % 6), 2.1 + .1 * (n % 5), 26 + 8 * (n % 5), 44 + 3 * (n % 4))
def syn(genre, name, bpm, groove, kick, pair, drums, fx): kit(genre, name, bpm, groove, kick, pair[0], pair[1], *drums, fx)

syn("Dub", "Velvet Smoke", 122, "chorddub", k9(1), DUO(M7, 380, 620, 46, 5, pluck=480), dub(0), delay(122, .75, 58, 86, 42))
syn("Dub", "Amber Haze", 118, "chorddub", k8(2), DUO(M9, 900, 480, 30, 7, ("tri", "saw"), att=3), dub(1), verb(40, 102, 40, 30, 44))
syn("Dub", "Copper Rain", 124, "chorddub", k9(3), DUO(SUS, 260, 980, 52, 6, ("rec", "saw"), pluck=300, pwm=44), dub(2), delay(124, .75, 62, 84, 40))
syn("Dub", "Soft Harbour", 116, "chordlong", k8(4), DUO(SIX9, 1400, 420, 26, 8, ("saw", "tri"), att=6), dub(1), verb(56, 108, 36, 24, 46))
syn("Dub", "Moonlit Pier", 120, "chorddub", k9(5), BELL((0, 7), 620, 58, 12, 5), dub(3), delay(120, .75, 56, 88, 44))
syn("Dub", "Dusty Rhodes", 114, "chorddub", k8(6), BELL((3, 10), 900, 52, 24, 6, sr=100, tr=("tick", 60, 30)), dub(5), verb(30, 88, 44, 30, 34))
syn("Dub", "Warm Static", 126, "chorddub", k9(7), DUO(M11, 300, 700, 58, 7, sr=94, pluck=360), dub(4), delay(126, .75, 54, 88, 44))
syn("Dub", "Low Sun", 112, "chordlong", k8(8), DUO(SIX, 1700, 380, 34, 9, att=8, move=30, slow="2/1"), dub(7), verb(64, 112, 32, 20, 48))
syn("Dub", "Paper Boats", 119, "chorddub", k9(9), DUO(ADD9, 220, 1250, 40, 5, ("tri", "rec"), pluck=260, pwm=30), dub(6), delay(119, .5, 66, 82, 40, 1))
syn("Dub", "Late Ferry", 123, "chorddub", k9(10), DUO(QUART, 420, 560, 60, 6, pluck=520, wide=30), dub(8), delay(123, .75, 50, 90, 46))
syn("Dub", "Green Lamp", 117, "chorddub", k8(11), DUO(M7, 520, 760, 70, 8, ("saw", "pwm"), move=34, slow="1/1", pwm=40), dub(9), delay(117, .75, 60, 80, 38))
syn("Dub", "Tidal Glow", 121, "chordlong", k9(12), DUO(OPEN, 1500, 520, 50, 10, att=7, move=34, slow="4/1"), dub(10), verb(48, 106, 44, 26, 44))

syn("Techno", "Night Bloom", 128, "chordtechno", k9(13), DUO(M9, 320, 900, 44, 7, pluck=380), tech(0), verb(24, 86, 60, 50, 36))
syn("Techno", "Violet Hour", 126, "chordtechno", k9(14), DUO(M11, 460, 640, 50, 8, move=34, slow="2/1"), tech(1), delay(126, .75, 66, 78, 38))
syn("Techno", "Silver Coast", 130, "chordlong", k9(15), DUO(SUS, 1500, 760, 24, 9, att=8), tech(2), verb(36, 98, 56, 36, 40))
syn("Techno", "Glass Tunnel", 132, "chordtechno", k9(16), BELL((12, 19), 240, 64, 7, 6, move=30, slow="2/1"), tech(3), delay(132, .75, 74, 74, 40))
syn("Techno", "Long Exposure", 125, "chordlong", k9(17), DUO(SIX9, 1800, 540, 30, 11, ("saw", "saw"), att=9, slow="4/1", move=32), tech(4), verb(60, 110, 48, 26, 46))
syn("Techno", "Pale Fire", 131, "chordtechno", k9(18), DUO(MIN, 180, 1400, 48, 6, ("saw", "rec"), pluck=220), tech(5), delay(131, .375, 76, 66, 34, 1))
syn("Techno", "Soft Engine Room", 127, "chordtechno", k9(19), DUO(M7, 260, 820, 66, 9, ("rec", "rec"), pwm=36, pluck=300), tech(6), verb(18, 80, 58, 56, 34))
syn("Techno", "Blue Corridor", 129, "chordtechno", k9(20), DUO(HIGH, 340, 1050, 36, 7, ("tri", "saw"), move=30, slow="1/1"), tech(7), delay(129, .75, 70, 80, 40))
syn("Techno", "First Train", 133, "arptechno", k9(21), LINE(-12, 12, 190, 520, 6), tech(8), delay(133, .75, 72, 56, 28))
syn("Techno", "Metro Lights", 128, "arptechno", k9(22), LINE(0, 15, 150, 700, 7, ("rec", "saw")), tech(9), delay(128, .375, 78, 64, 32, 1))
syn("Techno", "Distant Shore", 124, "chordlong", k9(23), DUO(ADD9, 1300, 880, 28, 8, ("saw", "tri"), att=5, wide=34), tech(10), verb(44, 104, 54, 30, 42))
syn("Techno", "Open Window", 130, "chordtechno", k9(24), DUO(QUART, 240, 1100, 54, 8, pluck=280, wide=30), tech(19), verb(20, 84, 66, 50, 36))

syn("Techno", "Quiet Engine", 126, "chordtechno", k9(50), BELL((0, 10), 460, 56, 12, 6, move=26, slow="2/1", w="tri"), tech(33), verb(30, 92, 50, 44, 38))

syn("Electro", "Neon Rain", 124, "chordelectro", k8(25), DUO(M9, 360, 1000, 40, 8, ("saw", "saw"), pluck=420), elec(0), delay(124, .75, 76, 62, 34))
syn("Electro", "Chrome Heart", 118, "chordlongelectro", k8(26), DUO(SIX, 1500, 900, 22, 11, att=6), wav(1), verb(28, 94, 62, 40, 40))
syn("Electro", "Satellite Love", 122, "chordelectro", k8(27), DUO(M7, 420, 780, 56, 9, ("pwm", "saw"), pwm=36, move=30, slow="1/1"), elec(2), delay(122, .75, 72, 66, 34))
syn("Electro", "Analog Tears", 112, "chordlongelectro", k9(28), DUO(SUS, 1700, 700, 28, 12, ("saw", "pwm"), pwm=44, att=8), wav(3), verb(40, 104, 54, 34, 44))
syn("Electro", "Crystal Circuit", 126, "chordelectro", k8(29), BELL((12, 15), 280, 52, 19, 7, w2="tri"), elec(4), delay(126, .75, 82, 60, 36))
syn("Electro", "Tokyo Underpass", 120, "arpelectro", k8(30), LINE(-12, 12, 210, 460, 8, ("saw", "saw")), elec(5), verb(16, 72, 64, 60, 28))
syn("Electro", "Dream Relay", 116, "chordlongelectro", k8(31), DUO(M11, 1300, 640, 38, 10, att=5, move=30, slow="2/1"), wav(6), verb(36, 100, 52, 34, 42))
syn("Electro", "Silent Arcade", 128, "arpelectro", k8(32), LINE(0, 12, 130, 860, 7, ("rec", "rec"), pwm=40), elec(7), delay(128, .5, 84, 58, 30, 1))
syn("Electro", "Magnetic Skies", 121, "chordelectro", k8(33), DUO(OPEN, 520, 700, 62, 11, move=36, slow="1/2"), elec(8), verb(24, 86, 58, 44, 36))
syn("Electro", "Afterglow", 110, "chordlongelectro", k9(34), DUO(MIN, 1900, 820, 20, 13, att=9, wide=36), wav(9), verb(50, 110, 56, 28, 46))
syn("Electro", "Pulse Garden", 125, "arpelectro", k9(35), LINE(-12, 19, 170, 600, 6, ("tri", "saw")), elec(10), delay(125, .75, 78, 62, 34))
syn("Electro", "Cassette Dawn", 114, "chordelectro", k8(36), DUO(SIX9, 700, 620, 34, 12, ("tri", "saw"), sr=96, att=2), wav(11), delay(114, .75, 56, 72, 36))
syn("Electro", "Mirror City", 127, "chordelectro", k8(37), DUO(HIGH, 420, 900, 74, 9, ("rec", "rec"), pwm=28, move=40, slow="1/4"), elec(21), verb(14, 76, 72, 56, 32))
syn("Electro", "Lonely Robot", 119, "arpelectro", k8(38), LINE(0, 24, 260, 720, 10, ("pwm", "saw"), pwm=40), elec(17), delay(119, .75, 70, 70, 38))
syn("Electro", "Winter Motorway", 115, "chordlongelectro", k9(39), DUO(M7, 1600, 560, 32, 9, ("saw", "saw"), att=7, move=28), wav(14), verb(44, 104, 46, 30, 42))

syn("Experimental", "Slow Aurora", 96, "chordlongelectro", k8(40), DUO(ADD9, 2600, 640, 44, 14, att=14, move=38, slow="4/1", wide=40), wav(15), verb(80, 116, 50, 20, 54))
syn("Experimental", "Glass Forest", 104, "chorddub", k8(41), BELL((7, 14), 1600, 58, 19, 8, move=34), dub(11), verb(60, 110, 70, 26, 50))
syn("Experimental", "Bent Choir", 108, "chordlong", k8(42), DUO(SIX, 2000, 760, 76, 15, att=12, ft="bp", move=34, slow="2/1", dr=60), dub(13), verb(56, 112, 50, 24, 50))
syn("Experimental", "Orbit Waltz", 100, "chorddub", k8(43), BELL((0, 15), 1300, 70, 5, 9, move=40, slow="2/1", att=2), dub(12), delay(100, .75, 62, 90, 50))
syn("Experimental", "Faded Polaroid", 106, "chordelectro", k8(44), DUO(M9, 900, 700, 36, 16, sr=84, att=3), wav(17), delay(106, .75, 50, 82, 44))
syn("Experimental", "Breathing Room", 92, "chordlongelectro", k8(45), DUO(SUS, 3000, 620, 88, 10, ("pwm", "rec"), att=18, ft="bp", move=44, slow="1/1", pwm=34), wav(18), verb(90, 118, 40, 18, 56))
syn("Experimental", "Liquid Clock", 111, "arpelectro", k9(46), LINE(0, 14, 320, 820, 12, ("tri", "tri"), reso=80, pluck=420), elec(27), delay(111, .375, 72, 78, 42, 1))
syn("Experimental", "Snow Signal", 102, "chorddub", k8(47), BELL((12, 26), 800, 34, 12, 11, sr=92), dub(14), delay(102, 1, 68, 86, 48))
syn("Experimental", "Magenta Drift", 98, "chordlong", k8(48), DUO(M11, 2300, 840, 50, 13, ("pwm", "saw"), pwm=30, att=11, move=36), dub(16), verb(70, 114, 56, 22, 52))
syn("Experimental", "Last Light", 90, "chordlongelectro", k8(49), DUO(QUART, 2800, 600, 40, 12, att=15, move=34, wide=38), wav(20), verb(86, 118, 46, 18, 56))
# 32 more, out of the tales about shape shifters. characters.py finds all their sounds; what stands here is tempo, pattern for the levels, and which drum is a bass
for n, (genre, name, bpm, groove, bass) in enumerate((
    ("Techno", "Second Skin", 132, "lowtechno", 1), ("Dub", "Under Hill", 118, "lowdub", 1), ("Electro", "Stolen Child", 128, "lowelectro", 1), ("Experimental", "Fairy Ring", 122, "glitch", 0),
    ("Techno", "Iron Nail", 138, "hard", 0), ("Dub", "Salt Circle", 114, "dub", 1), ("Electro", "False Face", 126, "electro", 1), ("Experimental", "Milk Tooth", 108, "broken", 0),
    ("Techno", "Crow Road", 134, "four", 1), ("Dub", "Deep Well", 110, "lowdub", 1), ("Electro", "Silver Thread", 130, "lowwave", 1), ("Experimental", "Old Tongue", 104, "sparse", 1),
    ("Techno", "Red Cap", 140, "hypno", 0), ("Dub", "Witch Elm", 116, "steppers", 1), ("Electro", "Copper Teeth", 124, "broken", 0), ("Experimental", "Thorn Gate", 120, "indu", 0),
    ("Techno", "Black Orchard", 130, "rumble", 1), ("Dub", "Swamp Light", 112, "lowdub", 1), ("Electro", "Shadow Twin", 127, "lowelectro", 1), ("Experimental", "Bone Flute", 98, "sparse", 0),
    ("Techno", "Ash Door", 136, "lowtechno", 1), ("Dub", "Borrowed Name", 115, "dub", 0), ("Electro", "Moth Wing", 132, "wave", 1), ("Experimental", "Broken Cradle", 118, "glitch", 1),
    ("Techno", "Pale Horse", 133, "tribal", 0), ("Dub", "Barrow", 106, "lowdub", 1), ("Electro", "Night Errand", 129, "lowwave", 1), ("Experimental", "Hollow Crown", 124, "broken", 1),
    ("Techno", "Cold Hearth", 131, "minimal", 0), ("Dub", "Last Candle", 113, "steppers", 1), ("Electro", "Wrong Mirror", 125, "electro", 0), ("Experimental", "Lost Hour", 100, "sparse", 1))):
    k9 = K9(48 + n * 5 % 9, 300, 6, 110, 80, 60, "click", 40, 40); low = SUB(40 + n * 7 % 17, 600, 260, "2/1", "tri", 24); hit = _hit(D(180, 160, 30, "sin")); kit(genre, name, bpm, groove, k9, low if bass else hit, hit, K[n]["voices"][3], K[n]["voices"][4], K[n]["voices"][5], K[n]["fx"])
assert len(K) == 182 and len({k["name"] for k in K}) == 182, len(K)
