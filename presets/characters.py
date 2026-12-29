"""Gives every kit a character of its own. A character (glass, rubber, metal, a broken chip ...) says which kinds of kick, snare, bass, drum,
cymbal and hat belong together; every kind has wide ranges. For each voice many candidates are rendered and measured, and one is taken that is
far enough from the same voice of all kits before it and still useful: a kick has weight, a snare a hit, a closed hat is short and bright.
Drum 2 and drum 3 stay a bass or a drum as in kits.py; the chords of the kits 101 to 150 stay untouched.
Writes cast.json, which make_presets.py takes instead of the voices in kits.py.
python3 presets/characters.py <shared library of the engine> [name of a kit, voice 0 to 5, kind: only this one again]     | more: only the kits that are missing in cast.json
   SPDX-License-Identifier: GPL-3.0-only"""
import json, math, random, zlib
from kits import *
from kits import _low, _hit, clip, pitch
class R(random.Random):
    def l(s, a, b): return a * (b / a) ** s.random()                # evenly in octaves
    def u(s, a, b): return s.uniform(a, b)
    def n(s, a, b): return s.randint(a, b)
    def p(s, *x): return s.choice(x)
RET = lambda v: (None, v)                                           # LFO starts with its own voice
# ------------------------------------------------------------------ kicks: always dry
def k909(r): return K9(r.u(45, 57), r.u(230, 430), r.u(4.5, 9), r.u(80, 160), r.n(60, 120), r.n(40, 88), r.p("click2", "kick", "kick2", "click", "tick"), r.n(26, 64), r.n(32, 48))
def k808(r): return K8(r.u(40, 50), r.l(500, 1500), r.u(1.8, 3), r.n(14, 70), r.n(30, 74))
def press(r): return D(r.u(44, 54), r.u(260, 420), r.n(34, 54), "tri", up=(r.u(7, 12), r.u(150, 240), r.n(12, 20)), f=("lp", r.l(600, 1600), 0, r.n(44, 64)), tr=("rim", r.n(70, 110), r.n(8, 28)), dr=44)
def grain(r): return D(r.u(44, 56), r.u(230, 420), r.n(34, 50), up=(r.u(6, 11), r.u(120, 200), 18), fm=(r.n(20, 44), 9000, "noise"), f=("lp", r.l(700, 2400), 10, 50), tr=("drip", r.n(80, 120), r.n(6, 30)), dr=50)
def knock(r): return D(r.u(45, 55), r.u(240, 400), r.n(34, 48), up=(r.u(6, 9), r.u(100, 180), 20), fm=(6, r.l(74, 260), "sin"), f=("lp", r.l(1400, 4000), 0, 44), tr=("kick2", 84, r.n(20, 44)), dr=50, lfo=("FM Amt", r.n(48, 80), "xdn", r.n(20, 32), *RET(1)))
def thud(r): return D(r.u(56, 72), r.u(140, 230), r.n(50, 80), "tri", up=(r.u(4, 7), r.u(60, 100), 24), f=("lp", r.l(900, 3000), 0, 50), tr=(r.p("rim", "tom", "kick"), r.n(60, 110), r.n(10, 34)), dr=48)
def hollow(r): h = r.u(48, 62); return D(h, r.u(260, 400), r.n(40, 60), up=(r.u(3, 6), 80, 24), fm=(r.n(22, 40), h * r.u(2.2, 4.4), "sin", "mix"), f=("lp", r.l(700, 1800), 14, 46), tr=("drip", r.n(60, 100), r.n(10, 26)), dr=44)
def block(r): return D(r.u(42, 54), r.u(230, 420), r.n(86, 112), r.p("tri", "sin"), up=(r.u(6, 11), r.u(160, 230), 14), f=("lp", r.l(420, 1100), 8, 58), tr=("rim", r.n(50, 100), r.n(6, 16)), dr=40)
def torn(r): h = r.u(44, 56); return D(h, r.u(280, 440), r.n(46, 66), up=(r.u(6, 10), 140, 18), fm=(r.n(34, 60), h * r.p(1, 1.5, 2.02, .5), r.p("tri", "saw", "rec")), f=("lp", r.l(600, 1500), 20, 52), tr=("kick2", 90, 20), dr=46)
def laser(r): return D(r.u(46, 58), r.u(220, 420), r.n(36, 60), up=(r.u(20, 31), r.u(40, 110), r.n(26, 44)), tr=("snap", 0, 0), dr=r.n(40, 80), f=("lp", r.l(3000, 9000), 0, 30))
def pillow(r): return D(r.u(41, 52), r.u(300, 640), r.n(40, 70), "sin", up=(r.u(1.3, 2), r.u(30, 60), 30), tr=("offs", r.n(20, 60), 0), dr=r.n(26, 50))
def crushed(r): return D(r.u(46, 58), r.u(220, 420), r.n(36, 70), r.p("tri", "sin"), up=(r.u(5, 10), r.u(90, 170), 24), sr=r.n(38, 66), tr=(r.p("click", "tick", "kick"), r.n(50, 110), r.n(20, 60)), dr=r.n(40, 90), f=("lp", r.l(1500, 6000), 0, 30))
def wood(r): return D(r.u(52, 66), r.u(170, 300), r.n(30, 50), "sin", up=(r.u(2.5, 4), r.u(24, 60), 30), tr=("rim", 127, r.n(24, 56)), fm=(r.n(10, 26), r.l(200, 520), "tri", "mix"), f=("lp", r.l(1200, 3500), 0, 34), dr=44)
def rattle(r): return D(r.u(45, 54), r.u(280, 460), r.n(40, 60), up=(r.u(5, 9), r.u(90, 150), 22), fm=(r.n(12, 26), r.l(2000, 8000), "noise", "mix"), f=("lp", r.l(1200, 5000), 30, 40), tr=("snare", r.n(40, 90), r.n(10, 30)), dr=48)
def ringing(r): h = r.u(45, 54); return D(h, r.l(420, 900), r.n(28, 44), up=(r.u(4, 8), 110, 26), fm=(r.n(8, 20), h * r.p(5.4, 6.8, 9.2, 11.7), "sin", "mix"), tr=("click", 70, 30), dr=r.n(40, 60))
def pumped(r): return D(r.u(43, 52), r.l(500, 1000), r.n(60, 90), "tri", up=(r.u(6, 10), 170, 16), f=("lp", r.l(200, 420), r.n(30, 80), 60), tr=("rim", 80, 10), dr=40, lfo=("Filt Freq", r.n(30, 60), "xdn", r.n(12, 26), *RET(1)))
def warmk(r): return D(r.u(40, 49), r.l(480, 1100), 24, "tri", up=(r.u(1.8, 3), 40, 30), f=("lp", r.l(240, 520), 20, r.n(46, 64)), tr=("rim", r.n(30, 70), 8), dr=40)
# ------------------------------------------------------------------ snares
def fx1(r): return int(r.random() < .75)
def s909(r): return S(r.u(170, 240), r.u(130, 230), 24, mix=r.n(84, 104), f=("hp", r.l(500, 1400)), up=(r.u(1.3, 2), 26), tr=("snare", r.n(40, 80), 30), dr=r.n(50, 90), fx=fx1(r))
def s808(r): return S(r.u(160, 210), r.u(110, 240), 22, "sin", mix=r.n(60, 84), f=("hp", r.l(900, 2600)), up=(1.4, 20), tr=("snap", 50, 40), dr=40, fx=fx1(r))
def srim(r): return S(r.l(330, 760), r.u(36, 90), 16, r.p("sin", "tri"), mix=r.n(24, 56), f=("hp", 1800), tr=("rim", r.n(70, 120), r.n(20, 60)), fx=1)
def sdeep(r): return S(r.u(92, 140), r.u(160, 330), r.n(28, 60), "tri", mix=r.n(80, 104), up=(r.u(1.8, 3.4), 60, 22), f=(r.p("lp", "lp2"), r.l(3000, 7000), r.n(20, 64), r.n(36, 56)), tr=(r.p("snare", "rim", "kick2"), r.n(80, 120), r.n(10, 30)), dr=50, fx=fx1(r))
def sgate(r): return S(r.u(150, 230), r.u(120, 260), r.n(96, 120), r.p("tri", "sin"), mix=r.n(90, 112), f=(r.p("bp", "hp", "peak"), r.l(700, 2600), r.n(10, 50), 30), tr=("snare", 80, r.n(16, 40)), dr=60, fx=1)
def scrush(r): return S(r.u(150, 330), r.u(80, 220), r.n(24, 80), r.p("rec", "saw"), mix=r.n(70, 104), sr=r.n(36, 76), f=("bp", r.l(900, 3200), r.n(10, 50), 30), tr=("tick", 80, r.n(30, 90)), dr=70, fx=fx1(r))
def ssing(r): return S(r.l(180, 520), r.u(140, 340), r.n(24, 40), "sin", mix=r.n(76, 104), f=("bp", r.l(700, 3400), r.n(86, 112), 26), tr=("rim", r.n(30, 80), r.n(20, 60)), dr=44, fx=1)
def szap(r): return S(r.l(120, 300), r.u(90, 240), 28, r.p("sin", "tri"), mix=r.n(30, 80), up=(r.u(6, 18), r.u(40, 120), 34), f=("hp", r.l(800, 4000)), tr=("snap", 60, 20), dr=50, fx=fx1(r))
def sclap(r): return S(r.u(170, 420), r.u(120, 260), 26, "sin", mix=r.n(100, 120), rep=r.n(2, 6), att=r.n(1, 5), f=("bp", r.l(800, 2400), r.n(20, 54)), tr=("clap", r.n(60, 110), r.n(14, 44)), dr=60, fx=1)
def sbrush(r): return S(r.u(180, 300), r.u(110, 260), r.n(20, 50), mix=r.n(108, 124), att=r.n(8, 22), f=(r.p("bp", "hp"), r.l(1500, 6000), r.n(0, 40)), dr=30, fx=1)
def smetal(r): h = r.l(280, 900); return S(h, r.u(80, 260), r.n(22, 40), "rec", mix=r.n(56, 92), noise=r.n(60, 110), f=(r.p("peak", "bp", "notch"), h * r.u(1.5, 4), r.n(40, 90), 30), tr=("tick", 90, r.n(20, 80)), dr=70, fx=fx1(r))
def sbox(r): return S(r.u(110, 190), r.u(90, 180), r.n(40, 90), "sin", mix=r.n(60, 90), noise=r.n(50, 90), f=("lp2", r.l(900, 2400), r.n(30, 80), 40), up=(2, 30), tr=("tom", 100, r.n(20, 50)), dr=50, fx=fx1(r))
def stear(r): return S(r.u(130, 260), r.u(160, 380), r.n(40, 70), "saw", mix=r.n(84, 110), f=("lp", r.l(2000, 7000), r.n(30, 90), r.n(60, 90)), tr=("snare", 100, 24), dr=90, fx=0, lfo=("Filt Freq", r.n(40, 80), "xdn", r.n(24, 50), *RET(4)))
def sdrip(r): return S(r.l(420, 1300), r.u(60, 170), 24, "sin", mix=r.n(16, 60), up=(r.u(1.6, 4), r.u(18, 50), 40), f=("bp", r.l(1500, 5000), 60), tr=("drip", 120, r.n(20, 80)), dr=36, fx=1)
# ------------------------------------------------------------------ claps and cymbals
def pan(r, w=26): return r.n(-w, w)
def cclap(r): return CLAP(r.l(800, 2600), r.u(120, 330), rep=r.n(3, 6), fx=1, sr=r.p(127, 127, 104, 88), pan=pan(r, 10))
def ccrash(r): return C(r.l(3000, 7000), r.l(500, 1500), r.n(24, 50), "noise", f=(r.p("hp", "bp"), r.l(3500, 7000), r.n(10, 70)), fx=1, pan=pan(r), lv=-4)
def cbell(r): h = r.l(420, 1100); return C(h, r.l(90, 420), r.n(18, 30), "rec", (h * r.p(1.48, 1.5, 1.41), 120, "rec"), (h * r.u(2, 3.1), r.n(0, 80), "rec"), f=("bp", h * r.u(1.5, 4), r.n(20, 60)), fx=fx1(r), pan=pan(r))
def cride(r): h = r.l(2600, 5600); return C(h, r.l(300, 1100), r.n(20, 34), "rec", (h * 1.33, r.n(80, 120), "rec"), (h * r.u(.6, .9), 90, "rec"), f=("hp", r.l(4000, 8000), r.n(0, 50)), pan=pan(r), lv=-4)
def cglass(r): h = r.l(900, 3600); return C(h, r.l(90, 700), r.n(18, 30), "sin", (h * r.u(1.3, 2.9), r.n(40, 110)), (h * r.u(3, 5), r.n(20, 90)), f=("hp", 700), fx=1, pan=pan(r, 40), lv=-2)
def cshake(r): return C(7000, r.l(50, 160), 24, "noise", att=r.n(6, 22), f=("bp", r.l(3000, 9000), r.n(20, 80)), rep=0, fx=fx1(r), pan=pan(r, 40))
def cswell(r): return C(r.l(2000, 7000), r.l(400, 1100), r.n(30, 60), r.p("noise", "rec"), (r.l(60, 3000), r.n(0, 90)), att=r.n(34, 62), f=("bp", r.l(1200, 6000), r.n(30, 90)), fx=1, pan=pan(r), lv=-4)
def ctin(r): h = r.l(700, 2600); return C(h, r.l(40, 160), 20, "saw", (h * r.u(1.2, 1.9), 127, r.p("rec", "saw")), (h * r.u(.3, .8), 100, "rec"), f=("bp", h * r.u(1, 3), r.n(40, 90)), sr=r.p(127, 96, 80), fx=fx1(r), pan=pan(r, 34))
def cblip(r): h = r.l(500, 2400); return C(h, r.l(24, 90), 16, "sin", (h * r.p(2, 3, .5, 1.5), r.n(0, 90)), f=("bp", h * r.u(1, 2.4), 40), rep=r.p(0, 0, 3, 6), att=1, fx=1, pan=pan(r, 44))
def cgong(r): h = r.l(140, 420); return C(h, r.l(500, 1500), r.n(26, 40), "sin", (h * r.p(1.41, 1.73, 2.76), r.n(70, 127)), (h * r.p(3.3, 5.4), r.n(30, 90)), f=("bp", h * r.u(3, 6), 40), fx=1, pan=pan(r, 20), lv=-2)
def ccrackle(r): return C(r.l(3000, 9000), r.l(100, 500), r.n(40, 90), "noise", (r.l(20, 90), 127, "noise"), f=("bp", r.l(2500, 8000), r.n(50, 100)), sr=r.n(48, 90), fx=fx1(r), pan=pan(r, 34), lfo=("Filt Freq", r.n(30, 70), "rnd", r.n(66, 100)))
def cstroke(r): return C(9000, r.l(30, 120), r.n(70, 110), "noise", f=("bp", r.l(700, 5000), r.n(0, 40)), tr=(r.p("clap", "rim", "tick", "hat"), 110, r.n(10, 80)), fx=fx1(r), pan=pan(r, 34))
def claser(r): h = r.l(2000, 6000); return C(h, r.l(80, 260), 26, "sin", (h * .51, r.n(60, 127), r.p("sin", "tri")), f=("hp", 900), lfo=("Coarse", r.n(50, 100), "xdn", r.n(24, 60), *RET(5)), fx=1, pan=pan(r, 40))
def cbuzz(r): h = r.l(300, 1400); return C(h, r.l(120, 460), r.n(30, 60), "rec", (r.l(30, 120), 127, "saw"), (h * 2.7, 80), f=("bp", h * r.u(2, 5), r.n(30, 80)), sr=r.p(127, 90, 70), fx=fx1(r), pan=pan(r, 30), lv=-2)
# ------------------------------------------------------------------ hats: closed and open
def ho(r, a=130, b=600): return r.l(a, b)
def hnoise(r): return C(8000, r.l(22, 60), 18, "noise", ms2=ho(r), f=("hp", r.l(5000, 10000), r.n(0, 40)), dr=30, pan=pan(r, 14))
def hmetal(r): h = r.l(2600, 7000); return C(h, r.l(24, 80), 20, "rec", (h * r.u(1.25, 1.6), 110, "rec"), (h * r.u(.55, .85), 90, "rec"), ms2=ho(r), f=("hp", r.l(3500, 8000), r.n(0, 60)), pan=pan(r, 18))
def hglass(r): h = r.l(3000, 6500); return C(h, r.l(20, 80), 20, "sin", (h * r.u(1.3, 2.3), r.n(80, 127)), (h * r.u(.4, .8), r.n(60, 120)), ms2=ho(r, 160, 800), f=("hp", r.l(2000, 5000), r.n(20, 70)), fx=fx1(r), pan=pan(r, 30))
def hthin(r): return C(7000, r.l(20, 70), 18, "noise", ms2=ho(r, 120, 500), f=("bp", r.l(3500, 11000), r.n(76, 112), 24), pan=pan(r, 26), fx=int(r.random() < .3))
def hcrush(r): return C(r.l(2500, 8000), r.l(24, 90), r.n(20, 70), r.p("noise", "rec", "saw"), (r.l(500, 5000), r.n(40, 127), "rec"), ms2=ho(r, 120, 420), sr=r.n(44, 86), f=("hp", r.l(2200, 5000), r.n(0, 60)), dr=50, pan=pan(r, 20))
def hshake(r): return C(8000, r.l(50, 130), 24, "noise", att=r.n(5, 16), ms2=ho(r, 220, 700), f=("bp", r.l(4000, 9000), r.n(10, 70)), pan=pan(r, 26))
def htick(r): return C(r.l(6000, 10000), r.l(18, 30), 14, "noise", ms2=ho(r, 70, 200), f=("hp", r.l(6000, 10000)), tr=(r.p("tick", "hat", "click"), r.n(70, 120), r.n(60, 110)), pan=pan(r, 34))
def htrash(r): h = r.l(900, 2600); return C(h, r.l(40, 130), 26, "rec", (h * r.u(1.3, 1.9), 127, r.p("saw", "rec")), (h * r.u(2, 3), 110, "noise"), ms2=ho(r, 220, 800), f=("hp", r.l(1800, 4000), r.n(20, 80), 30), pan=pan(r, 22))
def hsizzle(r): return C(8000, r.l(36, 110), r.n(20, 40), "noise", (r.l(40, 200), 127, "rec"), ms2=ho(r, 260, 900), f=("bp", r.l(4000, 10000), r.n(40, 90)), pan=pan(r, 22), lfo=("Filt Freq", r.n(18, 46), "rnd", r.n(60, 100)))
def hchip(r): h = r.l(1800, 5200); return C(h, r.l(20, 60), r.n(40, 100), "rec", (h * r.p(1.5, 2, 3.01), 127, "rec"), ms2=ho(r, 80, 260), sr=r.p(127, 96, 80), f=("hp", r.l(1800, 4500)), pan=pan(r, 34), fx=int(r.random() < .4))
def hblock(r): return C(8000, r.l(30, 80), r.n(90, 116), "noise", ms2=ho(r, 110, 300), f=(r.p("hp", "bp"), r.l(4000, 9000), r.n(0, 50)), dr=50, pan=pan(r, 14))
def hrubber(r): h = r.l(3000, 7000); return C(h, r.l(30, 100), 22, "sin", (h * .37, 127, "noise"), (h * 1.7, 70), ms2=ho(r, 200, 700), f=("bp", r.l(3000, 7000), r.n(60, 100)), pan=pan(r, 26), lfo=("Filt Freq", r.n(30, 70), "xdn", r.n(30, 60), *RET(6)))
# ------------------------------------------------------------------ basses: drum 2, now and then drum 3. hz is the note of the kit
def bsub(r, h): return SUB(h, r.l(320, 1100), r.l(180, 420), r.p("4/1", "2/1", "1/1"), r.p("tri", "sin", "saw", "rec"), r.n(16, 40))
def bdive(r, h): return DIVE(h, r.l(600, 1700), r.u(2.5, 7), r.l(260, 1100), r.p("sin", "tri", "saw"), r.l(380, 1200), sr=r.p(127, 127, 90, 74))
def bswell(r, h): return SWELL(h, r.l(400, 1100), r.n(24, 58), r.l(180, 420), r.p("saw", "rec", "tri"), r.p("2/1", "1/2", "1/1"))
def bgrowl(r, h): return GROWL(h, r.l(300, 1100), r.l(180, 420), r.p("1/1", "1/4", "1/2", "1/6"), r.n(60, 104), r.n(30, 64), r.p(1.008, 1.013, 1.5, 2.005))
def bmurk(r, h): return MURK(h, r.l(260, 1300), r.n(50, 120), r.p(.5, 1, 1.5, 2), r.p("2/1", "1/1", "1/4", "1/2"), r.l(260, 800), sr=r.p(127, 127, 84))
def bthrob(r, h): return THROB(h, r.l(700, 1500), r.p("1/8", "1/6", "1/16", "1/4", "1/12"), r.p("saw", "rec", "tri"), r.l(170, 380), r.n(56, 100))
def bquake(r, h): return QUAKE(r.l(700, 1600), r.l(90, 240), r.p("2/1", "1/1", "1/2"), r.n(70, 112))
def bpluck(r, h): return _low(D(h, r.l(130, 340), r.n(26, 44), r.p("saw", "rec", "tri"), f=("lp2", r.l(110, 200), r.n(40, 96), 40), dr=70, fx=fx1(r), lfo=("Filt Freq", r.n(26, 60), "xdn", r.n(20, 44), *RET(2))))
def bgate(r, h): return _low(D(h, r.l(200, 480), r.n(96, 116), r.p("rec", "sin", "tri"), f=("lp", r.l(160, 420), r.n(0, 60), r.n(30, 60)), dr=70, fx=fx1(r), pwm=r.n(20, 64)))
def bdrive(r, h): return _low(D(h, r.l(240, 800), r.n(40, 80), "sin", fm=(r.n(50, 110), h * r.p(1, 2, .5), r.p("saw", "rec", "tri")), f=("lp", r.l(170, 420), r.n(20, 70), r.n(56, 90)), dr=60, fx=0, lfo=("FM Amt", r.n(30, 70), "xdn", r.n(12, 36), *RET(2))))
def brubber(r, h): return _low(D(h, r.l(200, 520), r.n(30, 50), r.p("sin", "tri"), up=(r.u(1.5, 3), r.u(60, 200), r.n(24, 50)), f=("lp2", r.l(200, 500), r.n(70, 104), 30), dr=60, fx=fx1(r)))
# ------------------------------------------------------------------ drums: drum 3, now and then drum 2
def side(r): return r.p(-1, 1) * r.n(10, 34)
def dtom(r, h): return _hit(D(h * r.p(2, 2.67, 3, 4), r.u(140, 290), 30, r.p("sin", "tri"), up=(r.u(1.4, 3), r.u(50, 110)), tr=("tom", r.n(30, 90), r.n(14, 40)), pan=side(r), dr=r.n(30, 60), fx=fx1(r)))
def dconga(r, h): return CONGA(h * r.p(4, 5.33, 6, 8), r.u(70, 170), side(r), fx=1)
def dblock(r, h): return BLOCK(h * r.p(8, 10.7, 12, 16), r.u(30, 80), side(r), fx=1)
def dknock(r, h): return KNOCK(h * r.p(3, 4, 6), r.u(60, 130), side(r), fx=fx1(r))
def dmetal(r, h): return METAL(h * r.u(4, 14), r.u(70, 280), side(r), sr=r.p(127, 127, 90), fx=fx1(r))
def dshake(r, h): return SHAKE(r.u(30, 120), r.l(2500, 9000), side(r), att=r.p(0, 0, 8), fx=fx1(r))
def dzap(r, h): return _hit(D(h * r.p(1.5, 2, 4), r.u(60, 200), 26, r.p("sin", "tri", "rec"), up=(r.u(6, 28), r.u(30, 120), r.n(24, 50)), pan=side(r), dr=50, fx=1))
def dtick(r, h): return TICK(r.l(900, 5000), side(r), r.p("tick", "drip", "click", "hat"), fx=1)
def dcrunch(r, h): return CRUNCH(r.l(400, 3600), r.u(50, 220), side(r), r.n(34, 76), fx=fx1(r))
def ddrip(r, h): return _hit(D(r.l(350, 1100), r.u(50, 160), 22, "sin", fm=(r.n(0, 40), r.l(200, 900)), tr=("drip", r.n(80, 127), r.n(20, 90)), pan=side(r), lfo=("Coarse", r.n(20, 50), "xup", r.n(40, 70), *RET(3)), fx=1))
def dbounce(r, h): return _hit(D(h * r.p(3, 4, 6), r.u(120, 280), r.n(30, 50), "sin", up=(r.u(1.2, 2), 40), f=("lp2", r.l(400, 1400), r.n(60, 104), 30), pan=side(r), dr=44, lfo=("Coarse", r.n(14, 40), "sin", r.n(44, 74), *RET(3)), fx=fx1(r)))
def dbell(r, h): q = r.l(300, 1100); return _hit(D(q, r.u(130, 310), 22, "sin", fm=(r.n(60, 110), q * r.u(1.4, 3.6)), pan=side(r), dr=30, fx=1))
def dspit(r, h): return _hit(D(2000, r.u(40, 160), r.n(60, 110), "noise", f=(r.p("bp", "lp2", "peak"), r.l(500, 5000), r.n(70, 112), 30), pan=side(r), dr=60, fx=fx1(r)))
def dclank(r, h): q = r.l(160, 700); return _hit(D(q, r.u(60, 200), 26, "rec", fm=(r.n(70, 120), q * r.u(.4, 2.8), r.p("rec", "saw", "noise")), f=("bp", q * r.u(1.5, 6), r.n(20, 80), 30), pan=side(r), dr=60, fx=fx1(r)))
def dbox(r, h): return _hit(D(h * r.p(3, 4, 5.33), r.u(60, 160), r.n(70, 110), "tri", fm=(r.n(10, 40), 6000, "noise"), f=("lp", r.l(600, 2400), 20, 50), tr=("rim", 80, r.n(10, 40)), pan=side(r), dr=50, fx=fx1(r)))
# ------------------------------------------------------------------ effects. Echoes stay quiet
def eecho(r, b): return delay(b, r.p(.75, .5, 1, .25, 1.5), r.n(44, 110), r.n(40, 90), r.n(28, 52), r.n(0, 1))
def eroom(r, b): return verb(r.n(4, 60), r.n(56, 112), r.n(26, 96), r.n(20, 110), r.n(18, 44))
def etube(r, b): return dist("tube", r.n(30, 84), r.n(0, 50), r.n(60, 100), 70, r.n(30, 80))
def efold(r, b): return dist("fold", r.n(24, 64), r.n(0, 40), r.n(60, 96), 66, r.n(24, 62))
def ering(r, b): return ring(r.l(60, 800), r.p("sin", "tri", "rec"), r.n(18, 46))
def epump(r, b): return comp(r.u(-30, -18), r.p(4, 6, 8), r.n(6, 30), r.n(16, 50), 55)
# ------------------------------------------------------------------ the characters: kicks | snares | claps and cymbals | hats | basses | drums | effects
def _c(*names): return [[globals()[n] for n in x.split()] for x in names]
CH = dict(
 classic=_c("k909 k808 press", "s909 s808 srim", "cclap ccrash cride", "hnoise hmetal", "bsub bgrowl bpluck", "dtom dconga dblock", "eecho eroom epump"),
 rubber=_c("pumped thud laser", "sbox sdrip szap", "cblip cbell cshake", "hrubber hthin", "brubber bpluck bdive", "dbounce dconga ddrip", "eecho eroom"),
 glass=_c("ringing pillow k808", "ssing sdrip srim", "cglass cblip", "hglass htick", "bsub bmurk bswell", "dbell ddrip dtick", "eecho eroom ering"),
 metal=_c("ringing knock press", "smetal ssing sgate", "cbell cride cgong", "hmetal htrash", "bdrive bgrowl bmurk", "dmetal dclank dbell", "etube ering eroom"),
 wood=_c("wood hollow thud", "srim sbox sclap", "cstroke cshake cblip", "hshake htick", "brubber bgate bsub", "dblock dconga dbox", "eroom eecho epump"),
 dust=_c("grain rattle warmk", "sbrush scrush srim", "ccrackle cshake cclap", "hcrush hshake", "bquake bmurk bswell", "dshake dspit dtick", "eecho eroom"),
 chip=_c("crushed laser block", "scrush szap smetal", "ctin cblip cbuzz", "hchip hcrush", "bgate bthrob bpluck", "dclank dzap dcrunch", "ering eecho efold"),
 volt=_c("torn press crushed", "stear sgate s909", "cclap cbuzz ccrash", "htrash hblock", "bdrive bgrowl bthrob", "dknock dcrunch dclank", "etube efold"),
 water=_c("pillow hollow k808", "sdrip ssing sbrush", "cswell cglass cblip", "hthin hrubber", "bswell brubber bdive", "ddrip dbounce dtick", "eecho eroom"),
 paper=_c("thud wood rattle", "sbrush sgate s808", "cstroke cshake ccrackle", "hblock hthin", "bpluck bgate bsub", "dshake dspit dbox", "epump eroom eecho"),
 steam=_c("pumped grain k909", "sgate sbrush sclap", "cswell ccrash cstroke", "hsizzle hshake", "bquake bthrob bswell", "dspit dmetal dtom", "eroom etube eecho"),
 magnet=_c("knock torn hollow", "smetal szap sdeep", "claser cgong ctin", "hglass hmetal", "bmurk bdrive bgrowl", "dbell dclank dzap", "ering eecho efold"),
 stone=_c("block k909 warmk", "sdeep sbox stear", "cgong cstroke cclap", "htrash hnoise", "bquake bsub bgrowl", "dtom dbox dknock", "eroom etube epump"),
 neon=_c("k808 laser k909", "s808 sclap szap", "cclap cbell claser", "hmetal hchip", "bpluck bsub bgrowl", "dtom dzap dbell", "eecho eroom"),
 bone=_c("wood knock ringing", "srim sdrip smetal", "ctin cstroke cbell", "htick hblock", "bgate brubber bmurk", "dblock dtick dknock", "eecho ering eroom"),
 swarm=_c("rattle crushed torn", "scrush ssing sclap", "cbuzz ccrackle claser", "hsizzle hcrush", "bthrob bdive bmurk", "dmetal dcrunch ddrip", "efold ering eecho"))
WORDS = dict(glass="glass crystal mirror violet snow silver", rubber="rubber elastic breathing bent", metal="iron steel metal rust chrome machine", wood="tribal ritual cabin", dust="dust tape cassette static ash smoke haze faded velvet",
 chip="data circuit robot arcade android signal mainframe insect", volt="volt voltage power furnace grid fire hard collapse", water="water harbour tide tidal ferry submarine rain drowned river liquid boats", paper="paper polaroid minimal", steam="steam fog mist engine lung",
 magnet="magnetic orbit satellite planet nebula", stone="concrete bunker cellar cave black mud tectonic", neon="neon tokyo miami night metro drive", bone="hollow ghost nerve dead", swarm="swarm moth plasma reactor broken pulse", classic="warehouse detroit peak basic")
def character(kit, i, count):
    """by a word in the name, else the one that was used least"""
    n = kit["name"].lower().split(); told = [c for c, w in WORDS.items() if any(x in w.split() for x in n)]
    c = told[0] if told and count[told[0]] <= min(count.values()) + 5 else min(CH, key=lambda q: (count[q], zlib.crc32(f"{q}{i}".encode()))); count[c] += 1; return c

def features(x):
    """length, spectrum, tone or noise, and whether it gets darker: what makes two sounds different"""
    m = x.mean(0) + 1e-9; f, p = M.sig.welch(m, M.SR, nperseg=2048); T = p.sum(); ln = M.ms(x); q = p[(f > 100) & (f < 12000)]
    b = [10 * np.log10(p[(f >= lo) & (f < hi)].sum() / T + 1e-4) / 6 for lo, hi in ((0, 70), (70, 160), (160, 400), (400, 1000), (1000, 2500), (2500, 6000), (6000, 22050))]
    n = max(2048, int(ln * 44.1)); c = []
    for s in (m[:n // 3 + 512], m[n // 3:2 * n // 3 + 512]): g, w = M.sig.welch(s, M.SR, nperseg=min(1024, len(s))); c.append(np.log2((g * w).sum() / w.sum() + 30))
    return np.array([np.log2(ln + 8) * 2, *b, np.log10(np.exp(np.log(q + 1e-14).mean()) / (q.mean() + 1e-14) + 1e-6) * 1.5, (c[0] - c[1]) * 1.2])
def useful(v, x, d):
    """x: sound (for hats closed and open). Quiet is no reason, the levels are set later"""
    if min(np.abs(q).max() for q in x) < .03: return False
    a = x[0]; ln = M.ms(a); c = M.centroid(a); pk = np.abs(a).max()
    f, p = M.sig.welch(a.mean(0), M.SR, nperseg=4096); T = p.sum() + 1e-20
    if v == 0:
        z = a[0][int(.07 * M.SR):int(.16 * M.SR)]; F2, P2 = M.sig.periodogram(z * np.hanning(len(z)), M.SR, nfft=32768); top = F2[P2.argmax()]
        return 39 < top < 76 and 130 < ln < 1700 and p[f < 130].sum() / T > .55 and pk > .22
    if v in (1, 2):
        low = p[f < 200].sum() / T
        return (low > .85 and c < 190 and ln > 110) if d["_kind"] == "bass" else (22 < ln < 310 or (low > .6 and ln < 420)) and c < 9000
    if v == 3: return 32 < ln < 480 and 220 < c < 7000 and p[f > 500].sum() / T > .06
    if v == 4: return 20 < ln < 1500 and 350 < c < 12000 and p[f > 300].sum() / T > .8
    o = M.ms(x[1]); return 10 < ln < 150 and o > 1.6 * ln and 60 < o < 1000 and c > 2600 and p[f > 1500].sum() / T > .8 and M.loud(a) > M.loud(x[1]) - 9
FAR = [1.9, 3.1, 3.3, 2.4, 3.0, 2.6]                                # far enough: then the first one that fits is taken, not the strangest
def candidate(job):
    i, v, name, n = job; r = R(f"{i} {v} {n}"); kit = K[i]; h = NOTE[i]; f = globals()[name]; d = f(r, h) if v in (1, 2) else f(r)
    if d["LFO Target"] != "Off" and v in (1, 2) and d["LFO Retrig"]: d["LFO Retrig"] = v + 1
    if v == 0: d["_fx"] = 0
    try:
        k = {**kit, "voices": [d if q == v else x for q, x in enumerate(kit["voices"])], "vol": [100] * 6}; val = M.values(k)
        x = [M.solo(val, kit["bpm"], v, v, M.SR * 2)] + ([M.solo(val, kit["bpm"], v, M.OPEN, M.SR * 2)] if v == 5 else [])
        if not useful(v, x, d): return None
        return d, np.concatenate([features(q) for q in x]) / np.sqrt(len(x)), name
    except AssertionError: return None
def note(kit):
    """the lowest tone of drum 2 and drum 3, in the octave of a bass"""
    h = min(261.63 * 2 ** ((d["Osc Coarse"] + d["Osc Fine"] / 126) / 12) for d in kit["voices"][1:3]); 
    while h > 62: h /= 2
    while h < 36: h *= 2
    return h
NOTE = [note(k) for k in K]
CHORDS = range(100, 150)
def main(more=False):
    """more: keeps all that is in cast.json and only adds the kits that are missing there. Other finished kits, if there are any, count as taken: nothing new may come near them"""
    from multiprocessing import Pool
    count = {c: 0 for c in CH}; seen = [[] for _ in range(6)]; out = []; near = [[] for _ in range(6)]; used = {}
    with Pool(2) as pool:
        if more:
            out = json.loads((M.HERE / "cast.json").read_text()); jobs = [(M.values({**K[j], "voices": c["voices"], "vol": [100] * 6}), K[j]["bpm"]) for j, c in enumerate(out)]
            for c in out:
                count[c["character"]] += 1
                for v, n in enumerate(c["kinds"]): used[v, n] = used.get((v, n), 0) + 1
            if (M.HERE / "official.json").exists(): o = json.loads((M.HERE / "official.json").read_text()); jobs += [(dict(zip(o["controls"], x)), 125) for x in o["values"]]
            for x in pool.map(measured, jobs, chunksize=4):
                for v in range(6): seen[v].append(x[v])
        for i, kit in list(enumerate(K))[len(out):]:
            c = character(kit, i, count); fams = CH[c]; voices = [dict(d) for d in kit["voices"]]; told = []
            for v in range(6):
                if v in (1, 2) and i in CHORDS: told.append("-"); continue
                src = {0: fams[0], 3: fams[1], 4: fams[2], 5: fams[3]}.get(v) or (fams[4] if kit["voices"][v].get("_kind") == "bass" and (v == 1 or i % 3 == 0) else fams[5])
                best = None
                for batch in range(3):
                    if batch == 2 and best is None: src = [f for q in CH.values() for f in q[{0: 0, 3: 1, 4: 2, 5: 3}.get(v, 5)]]   # nothing fits: any other kind
                    got = [g for g in pool.map(candidate, [(i, v, src[(n + i) % len(src)].__name__, batch * 100 + n) for n in range(18)], chunksize=2) if g]
                    for g in got:
                        q = min([np.linalg.norm(g[1] - s) for s in seen[v]], default=9.) - .12 * used.get((v, g[2]), 0) * (len(src) > 3)
                        if best is None or min(q, FAR[v]) > min(best[0], FAR[v]): best = (q, g)
                    if best and best[0] >= FAR[v] * .75: break
                q, (d, x, name) = best; seen[v].append(x); near[v].append(q); voices[v] = d; used[v, name] = used.get((v, name), 0) + 1; told.append(name)
            r = R(f"fx {i}"); fx = kit["fx"] if i in CHORDS else r.choice(fams[6])(r, kit["bpm"])
            for v in range(1, 6): voices[v]["_lv"] = max(-6, min(3, voices[v].get("_lv", 0) + (r.u(-3, 2.5) if i not in CHORDS or v > 2 else 0)))
            out.append(dict(name=kit["name"], character=c, kinds=told, voices=voices, fx=fx)); print(f"{i + 1:3} {kit['name']:18} {c:8} {' '.join(told)} {fx[0]}", flush=True)
    (M.HERE / "cast.json").write_text(json.dumps(out, separators=(",", ":"))); print(count, "nearest:", [round(float(np.median(n)), 2) for n in near if n])
def measured(job):
    x, bpm = job; return [np.concatenate([features(M.solo(x, bpm, v, s, M.SR * 2)) for s in ((5, 6) if v == 5 else (v,))]) / (2 ** .5 if v == 5 else 1) for v in range(6)]
def retake(name, v, kind):
    """another sound for one voice of one kit: the candidate that is farthest from this voice in all other kits"""
    cast = json.loads((M.HERE / "cast.json").read_text()); i = [c["name"] for c in cast].index(name); K[i]["voices"] = cast[i]["voices"]; seen = []
    for j, c in enumerate(cast):
        if j != i: x = M.values({**K[j], "voices": c["voices"], "vol": [100] * 6}); seen.append(np.concatenate([features(M.solo(x, K[j]["bpm"], v, s, M.SR * 2)) for s in ((5, 6) if v == 5 else (v,))]) / (2 ** .5 if v == 5 else 1))
    got = [g for g in (candidate((i, v, kind, 1000 + n)) for n in range(60)) if g]; g = max(got, key=lambda g: min(np.linalg.norm(g[1] - s) for s in seen))
    cast[i]["voices"][v] = {**g[0], "_lv": cast[i]["voices"][v]["_lv"]}; cast[i]["kinds"][v] = kind; (M.HERE / "cast.json").write_text(json.dumps(cast, separators=(",", ":"))); print(name, v, kind)
if __name__ == "__main__":
    import numpy as np, sys, make_presets as M
    if len(sys.argv) > 4: retake(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    else: main("more" in sys.argv)
