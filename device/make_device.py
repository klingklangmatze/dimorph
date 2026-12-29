#!/usr/bin/env python3
"""Writes device/source/Dimorph.json and packs device/Dimorph.amxd with both externals.  python3 device/make_device.py
SPDX-License-Identifier: GPL-3.0-only"""
import copy, io, json, re, struct, sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.51"

# ---- parameter numbers and init kit from the engine sources
text = (ROOT / "engine/lxr/Inc/Parameters.h").read_text("latin-1")
body = re.sub(r"/\*.*?\*/|//[^\n]*", "", text[text.index("enum ParamEnums"):], flags=re.S)
P, n = {}, 0
for item in body[body.index("{") + 1:body.index("}")].split(","):
    if not item.strip(): continue
    k, _, v = (s.strip() for s in item.partition("="))
    n = P[v] if v else n
    P[k] = n; n += 1
assert P["END_OF_SOUND_PARAMETERS"] == 247 and P["PAR_VOL1"] == 88
kit = [int(x, 16) for x in re.findall(r"0x[0-9a-f]{2}", (ROOT / "engine/lxr/Src/Preset/initKit.c").read_text("latin-1"))]
init = lambda p: kit[P[p] + 8]
src = (ROOT / "engine/src/tw_engine.c").read_text()
tb = src[src.index("targets[] = {"):]; tb = tb[:tb.index("};")]
TARGETS = [(m[1], [0 if x.strip() == "0" else P[x.strip()] for x in m[2].split(",")] if m[2] else [0] * 6)
           for m in re.finditer(r'\{ "([^"]+)", (?:V6\(([^)]*)\)|\{ 0 \}) \}', tb)]
assert len(TARGETS) == 47, len(TARGETS)

sys.path.insert(0, str(ROOT / "presets")); import kits as sounds
WAVES = ["Sine", "Tri", "Saw", "Rect", "Noise", "PWM"]
TRANS = ["Snap", "Offset", "Click", "Click 2", "Tick", "Kick", "Rim", "Drip", "Hat", "Clap", "Kick 2", "Snare", "Tom", "Snap 2"]
FILT = ["LP", "HP", "BP", "Unity BP", "Notch", "Peak", "LP2", "Off"]
LFOW = ["Sine", "Tri", "Saw Up", "Saw Dn", "Square", "Random", "Exp Up", "Exp Dn"]
# engine order of the LFO waves: sine, tri, saw up, saw down, rect, noise, exp up, exp down
SYNC = ["Free", "4/1", "2/1", "1/1", "1/2", "1/3", "1/4", "1/6", "1/8", "1/12", "1/16", "1/32"]
RETRIG = ["Off", "Drum 1", "Drum 2", "Drum 3", "Snare", "Cym/Clap", "Hats"]
VOICES6 = RETRIG[1:]

boxes, lines, params, banks = [], [], {}, []   # boxes and lines: the patch being written, main or pages
prefix = ""                                    # "obj-N::" while the inside of the bpatcher is written
def add(cls, rect=None, **kw):
    i = f"obj-{len(boxes) + 1}"
    k = len(boxes)
    b = {"id": i, "maxclass": cls, "numinlets": 1, "numoutlets": 0, "patching_rect": [20.0 + 150 * (k % 12), 240.0 + 80 * (k // 12), 60.0, 20.0]}
    if rect: b.update(presentation=1, presentation_rect=[float(x) for x in rect], patching_rect=[20.0 + 150 * (k % 12), 240.0 + 80 * (k // 12), min(140.0, float(rect[2])), float(rect[3])])
    b.update(kw); boxes.append({"box": b}); return i
def obj(text, ins=1, outs=1, **kw): return add("newobj", **{"numinlets": ins, "numoutlets": outs, "outlettype": [""] * outs, "text": text, **kw})
def wire(a, b, o=0, i=0): lines.append({"patchline": {"source": [a, o], "destination": [b, i]}})
names_of, controls = {}, {}
def param(cls, rect, name, long, short, valueof, group, **kw):
    v = {"parameter_longname": long, "parameter_shortname": short, "parameter_modmode": 0, "parameter_initial_enable": 1, **valueof}
    outs = 2 if cls in ("live.dial", "live.numbox", "live.text", "live.slider") else 3
    kw.setdefault("varname", name)
    kw = {**LETTER.get(cls, {}), **kw}
    i = add(cls, rect, numoutlets=outs, outlettype=["", ""] if cls == "live.text" else ["", "float"] if outs == 2 else ["", "", "float"], parameter_enable=1,
            saved_attribute_attributes={"valueof": v}, **kw)
    assert long not in [x[0] for x in params.values()], long
    names_of[i, prefix] = long; boxes[-1]["box"]["varname"] = name or re.sub(r"\W+", "_", long)
    controls[long] = {"name": boxes[-1]["box"]["varname"], "id": i, "on_pages": bool(prefix), "low": v.get("parameter_mmin", 0), "high": v["parameter_mmax"], "labels": v.get("parameter_enum"), "start": v["parameter_initial"][0]}
    params[prefix + i] = [long, short, 0]; return i

LETTER = {"live.text": {"activetextoncolor": [0.0, 0.0, 0.0, 1.0]}, "live.tab": {"textoncolor": [0.0, 0.0, 0.0, 1.0]}}   # on a lit button, which takes the color of the morph
def stock(cls, rect, name, long, labels, hint, **kw):
    """a button or tab of Live that is not a value of the device: hidden from automation, not in the kits"""
    n = 2 if cls == "live.text" else 3
    kw = {**LETTER.get(cls, {}), **kw}
    i = add(cls, rect, varname=name, numoutlets=n, outlettype=["", ""] if n == 2 else ["", "", "float"], parameter_enable=1, annotation=hint, **kw)
    boxes[-1]["box"].setdefault("saved_attribute_attributes", {})["valueof"] = {"parameter_longname": long, "parameter_shortname": long, "parameter_type": 2, "parameter_mmax": len(labels) - 1, "parameter_enum": labels, "parameter_invisible": 2, "parameter_initial": [0], "parameter_initial_enable": 0, "parameter_modmode": 0, "parameter_unitstyle": 9 if n == 3 else 0}
    params[prefix + i] = [long, long, 0]; return i
engine = obj("dimorph2~", 1, 17, outlettype=["signal"] * 16 + [""], varname="engine")
# 1 2 stereo mix, 3 4 drum 1, 5 6 drum 2, 7 8 drum 3, 9 10 snare, 11 12 cymbal, 13 14 hats, 15 16 effect
out = obj("plugout~ " + " ".join(str(n + 1) for n in range(16)), 16, 16, outlettype=["signal"] * 16)
for n in range(16): wire(engine, out, n, n)
midi = obj("midiin", 1, 1, outlettype=["int"]); wire(midi, engine)
loaded = obj("live.thisdevice", 1, 3, outlettype=["bang", "int", "int"]); wait = obj("delay 200", 2, 1, outlettype=["bang"]); wire(loaded, wait)

to_engine = engine
def send(i, message):
    controls[names_of[i, prefix]]["message"] = message; p = obj("prepend " + message); wire(i, p); wire(p, to_engine)
    if prefix: wire(p, touched)

DW, DH, MW, MH = 44, 48, 60, 15   # dial, menu
class Page:
    """one voice: sections in two rows, each one on a card. layout() then spreads the columns of a row evenly over the
    whole width, so that all pages have the same edges. The pages lie below each other, nothing overlaps."""
    all = []
    def __init__(s, group, prefix, voice):
        s.g, s.prefix, s.v, s.k = group, prefix, voice, 0
        s.bank, s.rows = [], []; Page.all.append(s)
    def at(s, row, x): s.dw = 40 if s.v in (5, 6) and row == 0 else DW; s.x, s.y = x, TOP + (s.v - 1) * STEP + ROWS[row]; s.rows.append([])
    def next(s, width):   # closes a column: all visible boxes since the last one
        s.rows[-1][-1][1].append((s.x, width, [b["box"] for b in boxes[s.mark:] if "presentation_rect" in b["box"]])); s.x += width; s.mark = len(boxes)
    def natural(s, row): return sum(sum(c[1] for c in cols) + 2 * PAD for _t, cols in row) + GAP * (len(row) - 1)
    def layout(s, width):
        for r, row in enumerate(s.rows):
            more = (width - s.natural(row)) / sum(len(cols) for _t, cols in row); x = float(LEFT)
            for title, cols in row:
                left = x; x += PAD
                for old, w, inside in cols:
                    for b in inside: b["presentation_rect"][0] = round(b["presentation_rect"][0] - old + x + more / 2, 1)
                    x += w + more
                x += PAD; title["presentation_rect"][0] = round(left + 5, 1)
                add("panel", (round(left, 1), TOP + (s.v - 1) * STEP + ROWS[r], round(x - left, 1), CARD), mode=0, background=1, ignoreclick=1, border=0, rounded=8, bgcolor=[0.0, 0.0, 0.0, 0.16], **s.base("C"))
                x += GAP
    def base(s, kind):
        s.k += 1
        return {"varname": f"{s.g}_{kind}{s.k}"}
    def section(s, title):
        s.title = title; add("live.comment", (s.x + 1, s.y + 2, 90, 14), text=title, fontface=1, fontsize=9.0, textjustification=0, **s.base("L"))
        s.rows[-1].append((boxes[-1]["box"], [])); s.mark = len(boxes)
    def dial(s, short, par, off=0, long=None):
        i = param("live.dial", (s.x, s.y + 17, s.dw, DH), "", f"{s.prefix} {s.title} {long or short}", short, {
            "parameter_type": 1, "parameter_unitstyle": 0, "parameter_mmin": float(-off), "parameter_mmax": float(127 - off), "parameter_initial": [init(par) - off]}, s.g, **s.base("P"))
        send(i, f"p {P[par]} {off}"); s.bank.append(names_of[i, prefix]); s.next(s.dw)
    def knob(s, short, message, start, high=127):
        i = param("live.dial", (s.x, s.y + 17, s.dw, DH), "", f"{s.prefix} {s.title} {short}", short, {
            "parameter_type": 1, "parameter_unitstyle": 0, "parameter_mmin": 0.0, "parameter_mmax": float(high), "parameter_initial": [start]}, s.g, **s.base("P"))
        send(i, message); s.bank.append(names_of[i, prefix]); s.next(s.dw)
    def switch(s, name, label, message, start, row, hint):
        i = param("live.text", (s.x + 2, s.y + 17 + 19 * row, 50, 16), "", f"{s.prefix} {s.title} {name}", label, {
            "parameter_type": 2, "parameter_mmax": 1, "parameter_enum": ["Off", "On"], "parameter_initial": [start]}, s.g, mode=1, text=label + " Off", texton=label + " On", fontsize=9.0, annotation=hint, **s.base("P"))
        send(i, message); s.bank.append(names_of[i, prefix])
    def pair(s, voice, v, y):
        """mute and solo of a voice, side by side"""
        for k, (word, letter) in enumerate((("Mute", "M"), ("Solo", "S"))):
            i = param("live.text", (s.x + 2 + 26 * k, s.y + y, 24, 16), "", f"{voice} {word}", word, {"parameter_type": 2, "parameter_mmax": 1, "parameter_enum": ["Off", "On"], "parameter_initial": [0]}, s.g, mode=1, text=letter, texton=letter, fontsize=9.0,
                      annotation=f"{word}. Can be mapped to MIDI.", **s.base("P"))
            send(i, f"{word.lower()} {v}"); s.bank.append(names_of[i, prefix])
    def menus(s, *items, dice=False):
        """up to two menus with captions, one above the other: (caption, message, labels, initial)"""
        for r, (short, message, labels, start) in enumerate(items):
            y = s.y + 15 + r * 29
            add("live.comment", (s.x + 1, y, MW, 13), text=short, fontsize=9.0, textjustification=0, **s.base("L"))
            i = param("live.menu", (s.x + 2, y + 12, MW - 4, MH), "", f"{s.prefix} {s.title} {short}", short, {
                "parameter_type": 2, "parameter_mmax": len(labels) - 1, "parameter_enum": labels, "parameter_initial": [start]}, s.g, **s.base("P"))
            send(i, message); s.bank.append(names_of[i, prefix])
        if dice:
            add("live.comment", (s.x + 1, s.y + 44, MW, 13), text="Random", fontsize=9.0, textjustification=0, **s.base("L"))
            wire(jsui((s.x + 2, s.y + 57, 53, 16), f"TWX_Dice{s.v}", "dimorph_dice.js", 1, annotation="Random sound for this voice: subtle, medium, wild. Shift-click: back."), resend)
        s.next(MW)
    def pm(s, short, par, labels): return (short, f"p {P[par]} 0", labels, init(par))
    def note(s, voice, default, caption="Note", dy=0, name=None):
        add("live.comment", (s.x + 1, s.y + 15 + dy, 48, 13), text=caption, fontsize=9.0, textjustification=0, **s.base("L"))
        i = param("live.numbox", (s.x + 2, s.y + 27 + dy, 40, MH), "", f"{name or s.prefix} Note", "Note", {
            "parameter_type": 1, "parameter_unitstyle": 8, "parameter_mmax": 127.0, "parameter_initial": [default], "parameter_invisible": 1}, s.g, annotation="Note of this voice in Kit mode. C-2 means any: the voice plays every note at its pitch.", **s.base("P"))
        send(i, f"map {voice}")

SIDE = 190                    # width of the left column; its rows: icons 4, kits 36, fader 56, scope 80, notes and volume 150
LEFT, TOP, STEP = 0, 30, 200   # first page starts at y = TOP, the next one STEP lower
ROWS, CARD, GAP, PAD = [4, 87], 79, 4, 2   # the grid: two rows of cards, the same gap everywhere
def voice(group, prefix, v):  # v = 1..6
    s, k, drum, hats = Page(group, prefix, v), str(v), v <= 3, v == 6
    add("live.comment", (LEFT + 1, TOP + (v - 1) * STEP - 22, 300, 18), text="CYMBAL / CLAP" if v == 5 else prefix.upper(), fontface=1, fontsize=12.0, textjustification=0, **s.base("T"))
    s.at(0, LEFT)
    s.section("Osc")
    s.dial("Coarse", "PAR_COARSE" + k, 60); s.dial("Fine", "PAR_FINE" + k, 63)
    if v == 4: s.dial("Noise", "PAR_NOISE_FREQ1"); s.dial("Mix", "PAR_MIX1")
    s.dial("PWM", "PAR_PWM_" + k)
    s.menus(s.pm("Wave", {4: "PAR_OSC_WAVE_SNARE", 5: "PAR_WAVE1_CYM", 6: "PAR_WAVE1_HH"}.get(v, "PAR_OSC_WAVE_DRUM" + k), WAVES), dice=True)
    s.section("Amp EG")
    s.dial("Attack", "PAR_VELOA" + k)
    if hats:
        for name, par in (("Closed Hat", "PAR_VELOD6_CLOSED"), ("Open Hat", "PAR_VELOD6_OPEN")):
            s.prefix = name; s.dial("Dec " + name.split()[0].replace("Closed", "Cl"), par, long="Decay")
        s.prefix = prefix
    else: s.dial("Decay", "PAR_VELOD" + k)
    if v in (4, 5): s.dial("Repeat", "PAR_REPEAT" + k)
    s.dial("Slope", "PAR_VOL_SLOPE" + k)
    if v <= 4:
        s.section("Pitch EG"); s.dial("Decay", "PAR_MOD_EG" + k); s.dial("Slope", "PAR_PITCH_SLOPE" + k); s.dial("Amount", "PAR_MODAMNT" + k)
    if drum:
        s.section("FM"); s.dial("Amount", "PAR_FMAMNT" + k); s.dial("Freq", "PAR_FM_FREQ" + k, 60)
        s.menus(s.pm("Wave", "PAR_MOD_WAVE_DRUM" + k, WAVES), s.pm("Mode", "PAR_MIX_MOD_" + k, ["FM", "Mix"]))
    if v >= 5:
        e, w = ("_CYM", "CYM") if v == 5 else ("", "HH")
        s.section("FM"); s.dial("Freq 1", "PAR_MOD_OSC_F1" + e, 60); s.dial("Gain 1", "PAR_MOD_OSC_GAIN1" + e)
        s.dial("Freq 2", "PAR_MOD_OSC_F2" + e, 60); s.dial("Gain 2", "PAR_MOD_OSC_GAIN2" + e)
        s.menus(s.pm("Wave 1", "PAR_WAVE2_" + w, WAVES), s.pm("Wave 2", "PAR_WAVE3_" + w, WAVES))
    s.section("Transient"); s.dial("Volume", f"PAR_TRANS{k}_VOL"); s.dial("Freq", f"PAR_TRANS{k}_FREQ"); s.menus(s.pm("Wave", f"PAR_TRANS{k}_WAVE", TRANS))
    if v == 5:   # the two sounds this voice is made for
        s.section("Sound"); swap = stock("live.tab", (s.x + 2, s.y + 19, 50, 36), "TWX_Swap", "Cymbal or Clap", ["Cymbal", "Clap"], "Changes this voice to a cymbal or a clap", num_lines_patching=2, num_lines_presentation=2, multiline=0, spacing_x=2.0, spacing_y=3.0, rounded=0.0)
        word = obj("prepend sound"); wire(swap, word); wire(word, resend)
        news = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="shape"); later = obj("deferlow", 1, 1); wire(news, later); wire(later, resend)
        for n in ("Amp EG Repeat", "Transient Wave", "Transient Volume"): wire(next(i for (i, p), l in names_of.items() if l == f"{prefix} {n}"), news)
        s.next(54)
    s.section("Output"); s.switch("Send", "FX", f"p {P['PAR_AUDIO_OUT' + k]} 0", 0, 0, "Sends this voice through the effect chosen on the Effects page")
    s.switch("In Mix", "Mix", f"inmix {v - 1}", 1, 1, f"Off: this voice is only at its own output {2 * v + 1}/{2 * v + 2}, not in the stereo mix")
    if hats:   # two voices: the buttons get a column of their own
        s.next(54)
        for i, (nme, dy) in enumerate((("Closed Hat", 0), ("Open Hat", 29))):
            add("live.comment", (s.x + 1, s.y + 15 + dy, 48, 13), text=nme.split()[0], fontsize=9.0, textjustification=0, **s.base("L")); s.pair(nme, 5 + i, 27 + dy)
    else: s.pair(prefix, v - 1, 55)
    s.next(54)
    s.at(1, LEFT)
    s.section("Filter"); s.dial("Freq", "PAR_FILTER_FREQ_" + k); s.dial("Reso", "PAR_RESO_" + k); s.dial("Drive", "PAR_FILTER_DRIVE_" + k); s.menus(s.pm("Type", "PAR_FILTER_TYPE_" + k, FILT))
    s.section("LFO"); s.dial("Rate", "PAR_FREQ_LFO" + k); s.dial("Amount", "PAR_AMOUNT_LFO" + k); s.dial("Offset", "PAR_OFFSET_LFO" + k)
    s.menus(s.pm("Wave", "PAR_WAVE_LFO" + k, LFOW), s.pm("Sync", "PAR_SYNC_LFO" + k, SYNC))
    names = [t[0] for t in TARGETS]
    s.menus(("Voice", f"lfovoice {v - 1}", VOICES6, v - 1), ("Target", f"lfotarget {v - 1}", names, 0))
    s.menus(s.pm("Retrig", "PAR_RETRIGGER_LFO" + k, RETRIG))
    s.section("Velocity"); s.dial("Amount", "PAR_VELO_MOD_AMT_" + k)
    s.menus(("Target", f"velotarget {v - 1}", names, 0), s.pm("To Vol", "PAR_VOLUME_MOD_ON_OFF" + k, ["Off", "On"]))
    s.section("Mix"); s.dial("Volume", "PAR_VOL" + k); s.dial("Pan", "PAR_PAN" + k, 63); s.dial("S.Rate", "PAR_VOICE_DECIMATION" + k)
    s.dial("Drive", {4: "PAR_SNARE_DISTORTION", 5: "PAR_CYMBAL_DISTORTION", 6: "PAR_HAT_DISTORTION"}.get(v, "PAR_DRIVE" + k))
    if hats: s.note(5, 42, "Closed", name="Closed Hat"); s.note(6, 46, "Open", 29, name="Open Hat")
    else: s.note(v - 1, {1: 36, 2: 41, 3: 45, 4: 38, 5: 39}[v])
    s.next(44)
    for i in range(0, len(s.bank), 8): banks.append((f"{prefix} {i // 8 + 1}", s.bank[i:i + 8]))

def effects():
    """effects page below the voices: which effect, its values, and which voices go through it"""
    s = Page("FX", "FX", 7); q = lambda n: f"p {P[n]} 0"; rows = {}
    add("live.comment", (LEFT + 1, TOP + 6 * STEP - 22, 300, 18), text="EFFECTS", fontface=1, fontsize=12.0, textjustification=0, **s.base("T"))
    s.at(0, LEFT)
    s.section("Effect"); s.menus(("Type", q("PAR_FX_TYPE"), ["Off", "Distortion", "Ringmod", "Compressor", "Delay", "Reverb"], 0)); s.knob("Dry/Wet", q("PAR_FX_DRY_WET"), 50, 100)
    follow = param("live.text", (s.x + 2, s.y + 17, 50, 16), "", "FX Effect Morph", "Morph", {"parameter_type": 2, "parameter_mmax": 1, "parameter_enum": ["Off", "On"], "parameter_initial": [1]}, s.g, mode=1, text="Morph Off", texton="Morph On", fontsize=9.0,
                   annotation="On: the effect follows the Morph fader. Off: the effect stays as in sound A.", **s.base("P"))
    controls["FX Effect Morph"]["message"] = "fxmorph"; word = obj("prepend fxmorph"); wire(follow, word); wire(word, resend); s.bank.append("FX Effect Morph"); s.next(54)
    s.section("Distortion"); s.menus(("Type", q("PAR_FX_DIST_TYPE"), ["Tube", "Fold", "Clip"], 0))
    for i, (n, v) in enumerate((("Drive", 40), ("Color", 0), ("Tone", 90), ("Volume", 90))): s.knob(n, f"fx 1 {i}", v)
    s.section("Ringmod"); s.menus(("Wave", q("PAR_FX_WAVE"), WAVES, 0)); s.knob("Freq", "fx 2 0", 30)
    s.section("Compressor"); s.menus(("Ratio", q("PAR_FX_RATIO"), ["1:1", "2:1", "3:1", "4:1", "6:1", "8:1"], 3))
    for i, (n, v) in enumerate((("Attack", 10), ("Release", 40), ("Thresh", 100), ("Gain", 40))): s.knob(n, f"fx 3 {i}", v)
    s.at(1, LEFT)
    s.section("Delay"); s.menus(("Type", q("PAR_FX_DELAY_TYPE"), ["Mono", "Ping Pong"], 0))
    for i, (n, v) in enumerate((("Time", 80), ("Range", 110), ("Tone", 100), ("Feedback", 60))): s.knob(n, f"fx 4 {i}", v)
    s.section("Reverb")
    for i, (n, v) in enumerate((("PreDelay", 30), ("Decay", 90), ("Tone", 70), ("Reflect", 60))): s.knob(n, f"fx 5 {i}", v)
    s.section("Output"); s.switch("In Mix", "Mix", "inmix 6", 1, 0, "Off: the effect is only at its own output 15/16, and the voices stay dry in the stereo mix")
    add("live.comment", (s.x + 56, s.y + 20, 150, 14), text="Every voice page has an FX button.", fontsize=9.0, textjustification=0, **s.base("L")); s.next(210)
    for i in range(0, len(s.bank), 8): banks.append((f"FX {i // 8 + 1}", s.bank[i:i + 8]))

# ---- left column: presets, voices, note mode, volume
PRESETS = json.loads((ROOT / "presets/presets.json").read_text()) if (ROOT / "presets/presets.json").exists() else {"presets": [], "controls": [], "values": [], "kinds": []}
OWN = len(PRESETS["presets"])
if (ROOT / "presets/official.json").exists():   # kits of others, written by presets/add_official.py; not part of the source
    more = json.loads((ROOT / "presets/official.json").read_text()); assert more["controls"] == PRESETS["controls"]
    PRESETS["presets"] += more["presets"]; PRESETS["values"] += more["values"]; PRESETS["kinds"] += more["kinds"]
def jsui(rect, name, file, outs, **kw): return add("jsui", rect, numoutlets=outs, outlettype=[""] * outs, filename=file, jsarguments=[file], parameter_enable=0, border=0, varname=name, **kw)
def button(rect, name, hint): return jsui(rect, name, "dimorph_button.js", 1, annotation=hint)
name_a = jsui((4, 36, 80, 16), "TWX_NameA", "dimorph_name.js", 1, annotation="Sound A. Click: list of all presets for sound A"); name_b = jsui((86, 36, 80, 16), "TWX_NameB", "dimorph_name.js", 1, annotation="Sound B, the right end of the fader. Click: list of all presets for sound B")
book = button((169, 36, 17, 16), "TWX_Presets", "List of presets, opened at the sounds for the chosen voice")
icons = jsui((4, 4, SIDE - 8, 28), "TWX_Icons", "dimorph_icons.js", 4, annotation="Click: show this voice. Click the chosen voice again: play it. Shift-click: solo. Cmd- or Ctrl-click: mute. Alt-click: lock, the kit dice leave this voice alone.")
tab = param("live.menu", None, "TWP_Voice", "Voice", "Voice", {"parameter_type": 2, "parameter_mmax": 7, "parameter_invisible": 1, "parameter_initial": [0],
            "parameter_enum": ["Drum 1", "Drum 2", "Drum 3", "Snare", "Cymbal/Clap", "Closed Hat", "Open Hat", "Effects"]}, "")
send(tab, "voice"); show = lines[-1]["patchline"]["source"][0]; wire(show, icons); wire(icons, tab); wire(icons, engine, 1)
amount = param("live.slider", (30, 55, SIDE - 60, 21), "TWP_Morph", "Morph", "Morph", {"parameter_type": 0, "parameter_unitstyle": 5, "parameter_mmin": 0.0, "parameter_mmax": 100.0, "parameter_initial": [0.0]}, "", annotation="Morph: blends every sound setting from sound A to sound B", orientation=1, showname=0, shownumber=0)
send(amount, "morph")
second = param("live.menu", None, "TWP_MorphKit", "Morph Kit", "Morph Kit", {"parameter_type": 2, "parameter_mmax": (len(PRESETS["presets"]) or 1) + 1, "parameter_invisible": 1, "parameter_initial": [0],
               "parameter_enum": ["Init"] + (PRESETS["presets"] or ["-"]) + ["Custom B"]}, "", annotation="Sound B: the kit at the right end of the fader")
keep_a = button((4, 58, 22, 16), "TWX_StoreA", "Stores what you hear as sound A, the left end of the fader"); keep_b = button((SIDE - 26, 58, 22, 16), "TWX_StoreB", "Stores what you hear as sound B, the right end of the fader")
lamps = obj("route a b dial slider flip scope tab", 8, 8); wire(icons, lamps, 3); wire(lamps, keep_a); wire(lamps, keep_b, 1); wire(lamps, amount, 3)   # the buttons take the colors of the sounds
scope = add("live.scope~", (4, 80, SIDE - 8, 66), numinlets=2, numoutlets=1, outlettype=["bang"], ignoreclick=1, varname="TWX_Scope", samples=8192.0, interval=50.0, decay_time=60.0, line_width=1.1, rounded=3.0)
both = obj("+~", 2, 1, outlettype=["signal"]); less = obj("*~ 0.8", 2, 1, outlettype=["signal"]); wire(engine, both, 0); wire(engine, both, 1, 1); wire(both, less); wire(less, scope); wire(lamps, scope, 5)   # the line has the color of the morph, too
glass = jsui((4, 80, SIDE - 8, 66), "TWX_ScopeClick", "dimorph_scope.js", 1, annotation="Click to play the selected voice"); boxes.insert(0, boxes.pop())   # the first box lies on top
play = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="play"); wire(glass, play); wire(play, icons)
parse = obj("midiparse", 1, 8, outlettype=["", "", "", "int", "int", "", "int", ""]); note = obj("prepend note"); wire(midi, parse); wire(parse, note); wire(note, icons)   # the icons follow the notes
go = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="1"); rest = obj("delay 1500", 2, 1, outlettype=["bang"]); halt = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="0")   # redraws only while something moves
clock = obj("qmetro 33", 2, 1, outlettype=["bang"]); tick = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="tick"); wire(icons, go, 2); wire(icons, rest, 2); wire(rest, halt); wire(go, clock); wire(halt, clock); wire(clock, tick); wire(tick, icons)
colors = obj("themecolor @color live_surface_bg", 1, 2, outlettype=["", ""]); changed = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="themechanged"); wire(colors, changed, 1); wire(changed, icons); wire(changed, name_a); wire(changed, book); wire(changed, name_b)
keys = param("live.tab", (4, 150, 56, 16), "TWP_Keys", "Note Mode", "Notes", {"parameter_type": 2, "parameter_mmax": 1, "parameter_unitstyle": 9, "parameter_invisible": 1, "parameter_initial": [0], "parameter_enum": ["Kit", "Keys"]}, "",
             num_lines_patching=1, num_lines_presentation=1, multiline=0, spacing_x=2.0, rounded=0.0, annotation="Kit: every voice has its own note. Keys: the selected voice plays chromatically."); wire(lamps, keys, 6)
send(keys, "keys"); wire(lines[-1]["patchline"]["source"][0], icons)
vol = param("live.numbox", (63, 150, 48, 16), "TWP_Volume", "Volume", "Volume", {"parameter_type": 0, "parameter_unitstyle": 4, "parameter_mmin": -70.0, "parameter_mmax": 6.0, "parameter_initial": [-6.0]}, "", annotation="Volume of the stereo mix and all outputs")
f = obj("prepend gain"); wire(vol, f); wire(f, engine)

for i in (tab, keys, vol, amount, second): wire(wait, i)   # after loading, every control sends its value once more

# ---- the pages: one bpatcher; the voice buttons move its view up and down
inner = {"fileversion": 1, "appversion": {"major": 9, "minor": 0, "revision": 0, "architecture": "x64", "modernui": 1}, "classnamespace": "box", "rect": [100.0, 100.0, 960.0, 760.0], "openinpresentation": 1, "bglocked": 1, "default_fontsize": 10.0, "gridsize": [4.0, 4.0], "boxes": [], "lines": []}
pages = add("bpatcher", (SIDE, 0, 860, 169), varname="pages", embed=1, numinlets=2, numoutlets=2, outlettype=["", ""], bgmode=0, border=0, enablehscroll=0, enablevscroll=0, lockeddragscroll=0,
            offset=[0.0, float(-TOP)], viewvisibility=1, patcher=inner)
calc = obj(f"expr ($i1 - ($i1 > 5)) * -{STEP} - {TOP}", 1, 1)   # both hats share page 6
wire(tab, calc); wire(calc, pages); wire(wait, pages, 0, 1); wire(pages, engine)
about = obj("route map solo mute hit", 5, 5); wire(pages, about)
for o, word in enumerate(("map", "solo", "mute")): a = obj("prepend " + word); wire(about, a, o); wire(a, icons)
flash = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="flash $1 100"); wire(about, flash, 3); wire(flash, icons)
answer = obj("route weigh loudness homes", 4, 4); a_homes = obj("prepend homes"); wire(answer, a_homes, 2); wire(a_homes, pages, 0, 1); a_loud = obj("prepend loudness"); wire(answer, a_loud, 1); wire(a_loud, pages, 0, 1); a_weigh = obj("prepend weigh"); wire(engine, answer, 16); wire(answer, a_weigh); wire(a_weigh, pages, 0, 1)

for b, n in ((name_a, 1), (name_b, 2)): m = add("message", numinlets=2, numoutlets=1, outlettype=[""], text=f"browse {n}"); wire(b, m); wire(m, pages, 0, 1)
m = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="presets"); wire(book, m); wire(m, pages, 0, 1); dice = jsui((133, 150, 53, 16), "TWX_DiceKit", "dimorph_dice.js", 1, annotation="Random kit: subtle, medium, wild. Notes, mix, effects and voices locked with Alt-click on the icon stay. Shift-click: back."); wire(dice, pages, 0, 1); ask_help = button((114, 150, 16, 16), "TWX_Help", "Short manual and credits"); m = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="manual"); wire(ask_help, m); wire(m, pages, 0, 1)
ask = obj("opendialog fold", 1, 2, outlettype=["", "bang"]); folder = obj("prepend folder", 1, 1); wire(ask, folder); wire(folder, pages, 0, 1); fader = obj("route fader kitb tint clap open namea nameb hues guard", 10, 10); a_guard = obj("prepend guard"); wire(fader, a_guard, 8); wire(a_guard, icons); a_hues = obj("prepend hues"); wire(fader, a_hues, 7); wire(a_hues, icons); wire(a_hues, name_a); wire(a_hues, name_b); a_heard = obj("prepend heard"); wire(lamps, a_heard, 2); wire(a_heard, dice); wire(fader, name_a, 5); wire(fader, name_b, 6); wire(fader, ask, 4); wire(pages, fader, 1); wire(fader, amount); wire(fader, second, 1); a_tint = obj("prepend tint"); a_clap = obj("prepend clap"); wire(fader, a_tint, 2); wire(fader, a_clap, 3); wire(a_tint, icons); wire(a_clap, icons)   # kits from a folder
other = obj("prepend morphkit", 1, 1); wire(second, other); wire(other, pages, 0, 1)
moved = obj("prepend amount", 1, 1); wire(amount, moved); wire(moved, pages, 0, 1); 
for b, word in ((keep_a, "storea"), (keep_b, "storeb")): m = add("message", numinlets=2, numoutlets=1, outlettype=[""], text=word); wire(b, m); wire(m, pages, 0, 1)
flipped = obj("prepend flip"); wire(lamps, flipped, 4); wire(flipped, pages, 0, 1); paint = obj("prepend dialcolor", 1, 1); wire(lamps, paint, 2); wire(paint, pages, 0, 1)   # the dials take the color of the morph
main_boxes, main_lines = boxes, lines
boxes, lines, prefix = inner["boxes"], inner["lines"], pages + "::"
def port(cls, x, y, index, comment): return add(cls, numinlets=0 if cls == "inlet" else 1, numoutlets=1 if cls == "inlet" else 0, **({"outlettype": [""]} if cls == "inlet" else {}), index=index, comment=comment, patching_rect=[x, y, 30.0, 30.0])
move = port("inlet", 20.0, 20.0, 1, "offset"); again = port("inlet", 320.0, 20.0, 2, "bang: send all values, preset n: load kit"); to_engine = port("outlet", 620.0, 60.0, 1, "to dimorph2~"); to_menu = port("outlet", 700.0, 60.0, 2, "to the preset menu")   # Max numbers inlets and outlets from left to right
this = add("newobj", numoutlets=2, outlettype=["", ""], text="thispatcher", save=["#N", "thispatcher", ";", "#Q", "end", ";"], patching_rect=[20.0, 130.0, 90.0, 20.0])
shift = obj("prepend offset", 1, 1, patching_rect=[20.0, 95.0, 90.0, 20.0]); page = obj("prepend page", 1, 1, patching_rect=[120.0, 60.0, 90.0, 20.0]); wire(shift, this); wire(move, page)
resend = obj("js dimorph_presets.js", 1, 6, saved_object_attributes={"filename": "dimorph_presets.js", "parameter_enable": 0}, patching_rect=[320.0, 60.0, 130.0, 20.0]); wire(again, resend); wire(resend, to_menu); wire(resend, to_engine, 1); wire(resend, shift, 2); wire(page, resend)
memory = obj("pattr stored_b @parameter_enable 1", 1, 3, varname="stored_b", patching_rect=[320.0, 95.0, 200.0, 20.0], saved_object_attributes={"parameter_enable": 1, "parameter_mappable": 0},
             saved_attribute_attributes={"valueof": {"parameter_longname": "Stored B", "parameter_shortname": "Stored B", "parameter_type": 3, "parameter_invisible": 1, "parameter_modmode": 0}})   # sound B in the Live Set
params[prefix + memory] = ["Stored B", "Stored B", 0]; touched = obj("t b", 1, 1, outlettype=["bang"], patching_rect=[480.0, 60.0, 40.0, 20.0]); soon = obj("delay 300", 2, 1, outlettype=["bang"], patching_rect=[480.0, 95.0, 60.0, 20.0]); looks = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="check", patching_rect=[480.0, 130.0, 50.0, 20.0]); wire(touched, soon); wire(soon, looks); wire(looks, resend)   # when a control has come to rest, the names of A and B are compared with the kits
keep = obj("route customa customb userdir listen colors guards", 7, 7, patching_rect=[560.0, 60.0, 150.0, 20.0]); wire(resend, keep, 5)
for o, (word, long) in enumerate((("customa", "Custom A"), ("customb", "Custom B"), ("userdir", "Folder of Own Sounds"), ("listen", "Preview Sounds"), ("colors", "Colors of A and B"), ("guards", "Locked Voices"))):
    m = obj(f"pattr {word} @parameter_enable 1", 1, 3, varname=word, patching_rect=[560.0 + 210 * o, 95.0, 200.0, 20.0], saved_object_attributes={"parameter_enable": 1, "parameter_mappable": 0},
            saved_attribute_attributes={"valueof": {"parameter_longname": long, "parameter_shortname": long, "parameter_type": 3, "parameter_invisible": 1, "parameter_modmode": 0}})
    params[prefix + m] = [long, long, 0]; a = obj("prepend " + word, 1, 1, patching_rect=[560.0 + 210 * o, 130.0, 100.0, 20.0]); wire(keep, m, o); wire(m, a); wire(a, resend)
typed = obj("key", 0, 4, outlettype=["int", "int", "int", "int"], patching_rect=[1900.0, 60.0, 50.0, 20.0]); chord = obj("pack 0 0 0 0", 4, 1, outlettype=[""], patching_rect=[1900.0, 95.0, 80.0, 20.0]); keyed = obj("prepend pressed", 1, 1, patching_rect=[1900.0, 130.0, 100.0, 20.0])   # arrow keys for the list
for n in range(4): wire(typed, chord, n, n)
wire(chord, keyed); wire(keyed, resend)
recall = obj("prepend stored", 1, 1, patching_rect=[320.0, 130.0, 100.0, 20.0]); wire(resend, memory, 3); wire(memory, recall); wire(recall, resend)
for a in (("D1", "Drum 1", 1), ("D2", "Drum 2", 2), ("D3", "Drum 3", 3), ("SN", "Snare", 4), ("CY", "Cymbal", 5), ("HH", "Hats", 6)): voice(*a)
effects(); page_width = int(max(s.natural(row) for s in Page.all for row in s.rows) + .99)
for s in Page.all: s.layout(page_width)
# the morph view: a copy of all pages to the right of them. It is shown while Morph is up, so that the dials can move
# without touching the values that Live saves and automates. The script gives every copy the place of its original.
ASIDE = 1000; assert page_width < ASIDE; views = []
for b in [b["box"] for b in boxes if b["box"].get("presentation")]:
    n = b["varname"]; x, y, w, h = b["presentation_rect"]
    kw = {k: v for k, v in copy.deepcopy(b).items() if k not in ("id", "maxclass", "patching_rect", "presentation", "presentation_rect")}; kw["varname"] = "M_" + n
    if n.startswith("TWX_Dice"): wire(add(b["maxclass"], (x + ASIDE, y, w, h), **kw), resend)
    elif n == "TWX_Swap": stock(b["maxclass"], (x + ASIDE, y, w, h), kw.pop("varname"), "Morph View Cymbal or Clap", ["Cymbal", "Clap"], kw.pop("annotation"), ignoreclick=1, **{k: q for k, q in kw.items() if k not in ("numinlets", "numoutlets", "outlettype", "parameter_enable", "saved_attribute_attributes")})   # shows, does not switch
    elif b.get("parameter_enable"):
        v = kw["saved_attribute_attributes"]["valueof"]; long = v["parameter_longname"]; c = controls[long]; kind = c["message"].split()
        v.update(parameter_longname="Morph View " + long, parameter_invisible=2, parameter_initial_enable=0)   # hidden: not saved, no automation
        i = add(b["maxclass"], (x + ASIDE, y, w, h), **kw); params[prefix + i] = [v["parameter_longname"], v["parameter_shortname"], 0]
        g = obj(f"prepend g {len(views)}"); wire(i, g); wire(g, resend)
        views.append([n, int((y - TOP) // STEP), int(c["low"]), int(c["high"]), 0 if kind[0] not in ("p", "fx") else 2 if c["labels"] else 10 + int(kind[1]) if kind[0] == "fx" else 1])
    else: add(b["maxclass"], (x + ASIDE, y, w, h), **kw)
add("live.comment", (ASIDE + 200, TOP - 22, 500, 18), text="MORPH VIEW: follows the pages on the left when the device loads. Change the layout there.", fontsize=12.0, textjustification=0, varname="TWX_MorphNote")
# the list of kits and sounds: one more page below the others, and once more in a window of its own
def panel(x, y, w, h, dock, source, port, target):
    """head, name field and list; source sends what they show, target gets what is clicked"""
    head = jsui((x, y, w - 126, 17), "TWX_Panel" + dock, "dimorph_panel.js", 1, annotation="Which list, for which sound, and what to do with it. The two color fields open the color field for A and B. Shift-click: standard color. OK keeps what you try out, Cancel brings back what was before.")
    name = add("textedit", (x + w - 122, y, 122, 17), varname="TWX_Name" + ("Dock" if dock == "Dock" else "Window"), numinlets=1, numoutlets=4, outlettype=["", "int", "", ""], keymode=1, outputmode=1, lines=1, wordwrap=0, autoscroll=1, tabmode=0, rounded=0.0, fontsize=10.0, text="", parameter_enable=0,
               bgcolor=[0.13, 0.13, 0.13, 1.0], textcolor=[0.95, 0.95, 0.95, 1.0], bordercolor=[0.0, 0.0, 0.0, 1.0], annotation="Name for your own kit or sound. Return saves it, or gives the new name after Rename.")
    names = jsui((x, y + 19, w, h - 19), "TWX_Browser" + dock, "dimorph_browser.js", 1, annotation="Click: try out in the sound chosen above, also in a running pattern. Shift-click: in the other one. Then OK or Cancel. Double-click: choose and OK. Arrow keys up and down: to the next one, with Shift a whole column.")
    sort = obj("route state undock redock hues name unname", 7, 7); h2 = obj("prepend hues"); wire(sort, h2, 3); wire(h2, head); state = obj("prepend state"); wire(source, sort, port); wire(sort, state); wire(state, head); wire(h2, names); wire(sort, names, 6); put = obj("prepend set"); empty = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="clear"); wire(sort, put, 4); wire(put, name); wire(sort, empty, 5); wire(empty, name)
    press = obj("route save", 2, 2); b = obj("t b", 1, 1, outlettype=["bang"]); wire(head, press); wire(press, b); wire(b, name); wire(press, target, 1)
    text = obj("route text", 2, 2); word = obj("prepend save"); wire(name, text); wire(text, word); wire(word, target); wire(names, target)
    return sort
jsui((LEFT, TOP + 8 * STEP, page_width, 169), "TWX_Manual", "dimorph_help.js", 1, annotation="Short manual and credits"); assert f'VERSION="{VERSION}"' in (ROOT / "device/dimorph_help.js").read_text()
sort = panel(LEFT, TOP + 7 * STEP, page_width, 169, "Dock", resend, 4, resend)
view = {"fileversion": 1, "appversion": {"major": 9, "minor": 0, "revision": 0, "architecture": "x64", "modernui": 1}, "classnamespace": "box", "rect": [120.0, 120.0, 1000.0, 560.0], "openinpresentation": 1, "bglocked": 0, "default_fontsize": 10.0, "gridsize": [4.0, 4.0], "boxes": [], "lines": []}
opener = obj("pcontrol", 1, 1); show_it = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="open"); hide_it = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="close"); wire(sort, hide_it, 2); wire(hide_it, opener); window = obj("p Dimorph_Presets", 1, 1, patcher=view); wire(sort, show_it, 1); wire(show_it, opener); wire(opener, window); wire(resend, window, 4); wire(window, resend)
pages_boxes, pages_lines = boxes, lines; boxes, lines = view["boxes"], view["lines"]
into = port("inlet", 20.0, 600.0, 1, "what the list shows"); back = port("outlet", 20.0, 700.0, 1, "what is clicked"); panel(8, 8, 984, 544, "Window", into, 0, back)
self = add("newobj", numinlets=1, numoutlets=2, outlettype=["", ""], text="thispatcher", save=["#N", "thispatcher", ";", "#Q", "end", ";"]); ready = obj("loadbang", 1, 1, outlettype=["bang"]); flags = add("message", numinlets=2, numoutlets=1, outlettype=[""], text="window flags float, window flags nogrow, window exec, title Dimorph"); wire(ready, flags); wire(flags, self)   # stays above Live
boxes, lines = pages_boxes, pages_lines
boxes, lines, prefix = main_boxes, main_lines, ""
next(b["box"] for b in boxes if b["box"]["id"] == pages)["presentation_rect"][2] = float(page_width)
width = SIDE + page_width + 4

# ---- checks: no two controls overlap, neither in the device nor in the page patch; every page fits its window
for group in (boxes, inner["boxes"], view["boxes"]):
    vis = [b["box"] for b in group if b["box"].get("presentation")]
    for b in vis:
        x, y, w, h = b["presentation_rect"]; assert x >= 0 and y >= 0, b
        if group is boxes: assert y + h <= 169 and x + w <= width, b
        elif group is view["boxes"]: assert x + w <= 1000 and y + h <= 560, b
        elif b["fontsize" if b["maxclass"] == "live.comment" else "id"] != 12.0: assert (y - TOP) % STEP + h <= 169, b
    ctl = [b for b in vis if b["maxclass"] not in ("live.comment", "panel") and b["varname"] != "TWX_ScopeClick"]   # the invisible click area lies on the scope on purpose
    for i, a in enumerate(ctl):
        for b in ctl[i + 1:]:
            (x, y, w, h), (X, Y, W, H) = a["presentation_rect"], b["presentation_rect"]
            assert x + w <= X or X + W <= x or y + h <= Y or Y + H <= y, (a, b)

(ROOT / "presets/controls.json").write_text(json.dumps(controls, indent=0))
params["parameterbanks"] = {str(i): {"index": i, "name": nme, "parameters": (b + ["-"] * 8)[:8], "buttons": ["-"] * 8} for i, (nme, b) in enumerate(banks)}
params["inherited_shortname"] = 1
LIC = {"TW_GPL-3.0.txt": ROOT / "LICENSE", "TW_README.txt": ROOT / "README.md"} | {"TW_" + p.stem + ".txt": p for p in sorted((ROOT / "LICENSES").iterdir())}
patcher = {"fileversion": 1, "appversion": {"major": 9, "minor": 0, "revision": 0, "architecture": "x64", "modernui": 1}, "classnamespace": "box",
    "rect": [100.0, 100.0, 1200.0, 700.0], "openrect": [0.0, 0.0, float(width), 169.0], "openrectmode": 0, "openinpresentation": 1, "default_fontsize": 10.0, "gridsize": [8.0, 8.0],
    "devicewidth": float(width), "latency": 0, "is_mpe": 0, "platform_compatibility": 0, "boxes": boxes, "lines": lines, "parameters": params,
    "dependency_cache": [*({"name": n, "type": "TEXT", "implicit": 1} for n in ("dimorph_presets.js", "dimorph_icons.js", "dimorph_scope.js", "dimorph_button.js", "dimorph_browser.js", "dimorph_name.js", "dimorph_panel.js", "dimorph_dice.js", "dimorph_help.js")), {"name": "dimorph2~.mxo", "type": "iLaX"}],
    "project": {"version": 1, "creationdate": 3590052786, "modificationdate": 3590052786, "viewrect": [0.0, 0.0, 300.0, 500.0], "autoorganize": 1, "hideprojectwindow": 1, "showdependencies": 1,
        "autolocalize": 0, "contents": {"patchers": {}}, "layout": {}, "searchpath": {}, "detailsvisible": 0, "amxdtype": 1768515945, "readonly": 0, "devpathtype": 0, "devpath": ".",
        "sortmode": 0, "viewmode": 0, "includepackages": 0}, "autosave": 0, "oscreceiveudpport": 0}
by_long = {k: c["name"] for k, c in controls.items()}
code = (ROOT / "device/presets_template.js").read_text()
# import of LXR kit files: how each control gets its value from the parameters in the file
where = {p: (v, g) for g, (_n, ps) in reversed(list(enumerate(TARGETS))) for v, p in reversed(list(enumerate(ps))) if p}
fx_par = [P["PAR_FX_P1"] + i for i in range(4)]
targets = [[-1, where[P[n]][1]] if P[n] in fx_par else list(where.get(P[n], (-1, 0))) for n in (ROOT / "presets/mod_targets.txt").read_text().splitlines()[1:]]
rows = []
for long, c in controls.items():
    if not c["on_pages"] or long.endswith((" Note", " In Mix", "Effect Morph", " Mute", " Solo")): continue
    kind, *a = c["message"].split(); a = [int(x) for x in a]
    if kind == "p": row = ["out" if P["PAR_AUDIO_OUT1"] <= a[0] <= P["PAR_AUDIO_OUT6"] else "p", a[0], a[1]]
    elif kind == "fx": row = ["fx", a[0], P["PAR_FX_P1"] + a[1]]
    elif kind == "velotarget": row = ["vt", P["PAR_VEL_DEST_1"] + a[0], a[0]]
    elif kind in ("lfovoice", "lfotarget"): row = ["lv" if kind == "lfovoice" else "lt", P["PAR_TARGET_LFO1"] + a[0], a[0]]
    else: row = ["fix", 0, 0]
    rows.append([c["name"]] + row + [int(c["low"]), int(c["high"]), int(c["start"]), int(bool(c.get("labels")))])
slots = []   # morph: where each value of a kit goes in the engine, and what is added to it
for c in PRESETS["controls"]:
    kind, *a = controls[c]["message"].split(); a = [int(x) for x in a]
    slots.append([a[0], a[1]] if kind == "p" else [256 + 4 * a[0] + a[1], 0] if kind == "fx" else [-1, 0])   # the modulation targets do not morph
code = code.replace("/*EFFECT*/", json.dumps(by_long["FX Effect Type"])).replace("/*VIEWS*/", json.dumps(views, separators=(",", ":"))).replace("/*ASIDE*/", str(ASIDE)).replace("/*TOP*/", str(TOP)).replace("/*STEP*/", str(STEP))
start = lambda d: {by_long["Cymbal " + k]: int(v) for k, v in d.items() if k.split()[0] in ("Osc", "Amp", "FM", "Transient", "Filter") or k in ("Mix Drive", "Mix S.Rate")}
cy = {"repeat": by_long["Cymbal Amp EG Repeat"], "wave": by_long["Cymbal Transient Wave"], "volume": by_long["Cymbal Transient Volume"], "sample": TRANS.index("Clap"), "button": "TWX_Swap",
      "sounds": {"clap": start(sounds.CLAP(1200, 190)), "cymbal": start(sounds.C(6100, 900, 40, "rec", (4300, 100, "rec"), (7900, 80, "rec"), f=("hp", 6500)))}}
code = code.replace("/*CYMBAL*/", json.dumps(cy, separators=(",", ":")))
V6 = ["Drum 1", "Drum 2", "Drum 3", "Snare", "Cymbal", "Hats"]; V7 = V6[:5] + ["Closed Hat", "Open Hat"]
code = code.replace("/*FILTERS*/", json.dumps([[by_long[f"{v} {n}"] for n in ("Filter Type", "Filter Drive", "Mix Drive", "Mix Volume", "Output Send")] + [by_long["Snare Osc Mix"], by_long[v + " Transient Wave"], by_long[v + " Transient Volume"]] for v in V6], separators=(",", ":"))).replace("/*WET*/", json.dumps(by_long["FX Effect Dry/Wet"]))
code = code.replace("/*BUTTONS*/", json.dumps({w: [by_long[f"{v} {w.capitalize()}"] for v in V7] for w in ("solo", "mute")}, separators=(",", ":")))
names, group = [by_long[c] for c in PRESETS["controls"]], ("Drum_1_", "Snare_", "Cymbal_", "Hats_")
of = lambda v: [i for i, c in enumerate(PRESETS["controls"]) if c.startswith(v + " ") or (v == "Hats" and c.startswith(("Closed Hat ", "Open Hat ")))]
parts = [[i for i in of(v) if not PRESETS["controls"][i].endswith(" Output Send")] for v in V6]
part_names = [[re.sub("^" + g, "", names[i]) for i in parts[v]] for g, v in zip(group, (0, 3, 4, 5))]
assert not names or all([re.sub(r"^Drum_\d_", "", names[i]) for i in parts[v]] == part_names[0] for v in (0, 1, 2)) and all({"LFO_Voice", "LFO_Retrig", "LFO_Amount"} <= set(n) for n in part_names)
TYPES = ["Kicks", "Bass", "Toms", "Percussion", "Synths", "Pads", "Snares", "Claps", "Cymbals", "Hats"]   # as in presets/kinds.py
for key, value in (("PARTS", parts), ("PARTNAMES", part_names), ("KINDS", PRESETS.get("kinds", [])), ("TYPES", TYPES), ("OWN", OWN), ("START", [int(controls[c]["start"]) for c in PRESETS["controls"]])): code = code.replace(f"/*{key}*/", json.dumps(value, separators=(",", ":")))
code = code.replace("/*SLOTS*/", json.dumps(slots, separators=(",", ":")))
code = code.replace("/*MENU*/", json.dumps(PRESETS["presets"], separators=(",", ":"))).replace("/*ROWS*/", json.dumps(rows, separators=(",", ":"))).replace("/*TARGETS*/", json.dumps(targets, separators=(",", ":"))).replace("/*FXTYPE*/", str(P["PAR_FX_TYPE"])).replace("/*FXNAME*/", json.dumps(by_long["FX Effect Type"])).replace("/*INITKIT*/", json.dumps((kit[8:] + [0] * 247)[:247], separators=(",", ":")))
code = code.replace("/*CONTROLS*/", json.dumps([by_long[c] for c in PRESETS["controls"]], separators=(",", ":"))).replace("/*VALUES*/", ",\n".join(json.dumps(v, separators=(",", ":")) for v in PRESETS["values"]))
(ROOT / "device/source/dimorph_presets.js").write_text(code)
js = json.dumps({"patcher": patcher}, indent=1)
(ROOT / "device/source/Dimorph.json").write_text(js)

# ---- frozen .amxd
def bundle_zip(mxo):
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        for p in [mxo] + sorted(mxo.rglob("*")):
            name = f"{mxo.name}/{p.relative_to(mxo)}".rstrip("/.") if p != mxo else mxo.name
            i = zipfile.ZipInfo(name + ("/" if p.is_dir() else ""), (2026, 12, 27, 12, 0, 0)); i.create_system = 3
            i.external_attr = (0o40755 if p.is_dir() else 0o100755 if p.parent.name == "MacOS" else 0o100644) << 16
            i.compress_type = zipfile.ZIP_STORED if p.is_dir() else zipfile.ZIP_DEFLATED
            f.writestr(i, b"" if p.is_dir() else p.read_bytes())
    return z.getvalue()
E = ROOT / "engine/externals"; mxo = E / "dimorph2~.mxo"; none = b"\0\0\0\0"
files = [("Dimorph.amxd", b"JSON", 0x11, js.encode() + b"\0"), ("dimorph2~.mxo", b"iLaX", 0, none), ("dimorph2~/zipfile", none, 0, bundle_zip(mxo)),
         ("dimorph2~/executable", none, 0, (mxo / "Contents/MacOS/dimorph2~").read_bytes()), ("dimorph2~/plist", none, 0, (mxo / "Contents/Info.plist").read_bytes()),
         ("dimorph2~.mxe64", b"mx64", 0, (E / "dimorph2~.mxe64").read_bytes()), ("dimorph_presets.js", b"TEXT", 0, (ROOT / "device/source/dimorph_presets.js").read_bytes())]
HRTL = b',\n "Kits with [ES]","By Hrtl, for the LXR-02."' if (ROOT / "presets/official.json").exists() else b""   # only in a private build
files += [(n, b"TEXT", 0, (ROOT / "device" / n).read_bytes().replace(b"/*ES*/", HRTL)) for n in ("dimorph_icons.js", "dimorph_scope.js", "dimorph_button.js", "dimorph_browser.js", "dimorph_name.js", "dimorph_panel.js", "dimorph_dice.js", "dimorph_help.js")]
files += [(n, b"TEXT", 0, p.read_bytes()) for n, p in LIC.items()]
be = lambda v: struct.pack(">I", v)
contents, directory = b"", b""
for name, typ, flag, data in files:
    fn = name.encode() + b"\0"; fn += b"\0" * (-len(fn) % 4)
    rec = b"".join(k + be(len(v) + 8) + v for k, v in ((b"type", typ), (b"fnam", fn), (b"sz32", be(len(data))), (b"of32", be(16 + len(contents))), (b"vers", be(0)), (b"flag", be(flag)), (b"mdat", be(0xE755F232))))
    directory += b"dire" + be(len(rec) + 8) + rec; contents += data
body = b"mx@c" + be(16) + be(0) + be(16 + len(contents)) + contents + b"dlst" + be(len(directory) + 8) + directory
(ROOT / "device/Dimorph.amxd").write_bytes(b"ampf\x04\0\0\0iiiimeta\x04\0\0\0\x07\0\0\0ptch" + struct.pack("<I", len(body)) + body)
print(f"{len(params) - 2} controls, {len(boxes) + len(inner["boxes"])} objects, {len(banks)} banks, width {width}")
