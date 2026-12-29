/* Dimorph: factory kits and start values. SPDX-License-Identifier: GPL-3.0-only
   Written by device/make_device.py from presets/kits.py.
   bang: every control sends its value to the engine (once after loading)
   preset n: puts all controls to kit n (1 is the first; after the last one follow the kits from a folder)
   folder path: adds the LXR kit files (.SND) in a folder and its subfolders to the list of kits */
autowatch = 0; inlets = 1; outlets = 6;
var host = typeof patcher !== "undefined" ? patcher : this.patcher;
var controls = /*CONTROLS*/;
var kits = [
/*VALUES*/
];
function bang() {
	var i;
	outlet(1, "home");   /* the engine answers at once through homes() */
	readUser(); if (!inkOfSet) inkNow = twoColors(user.colors) || inkNow;
	paintAll(); showList();
	if (!second) morphkit(kitB);
	arrange(); wasClap = null; shape(); ready = true; markAll();
	host.apply(function (o) {
		if (/^M_/.test(o.varname)) return true;   /* the morph view has no values of its own */
		if (/^live\.(dial|menu|numbox|slider)$/.test(o.maxclass)) o.message("bang");
		else if (/^live\.(text|toggle|tab)$/.test(o.maxclass) && !/^TWX_/.test(o.varname)) o.message("outputvalue"); /* a bang would switch them */
		return true;
	});
}
var ready = false;   /* everything is loaded */
function preset(n) {   /* from outside: this choice counts at once */
	endTrial();
	if (kits[n - 1]) loadA(kits[n - 1], "k" + n);
	else if (files[n - kits.length - 1]) loadA(fromFile(n - kits.length), "f" + (n - kits.length));
}
function loadA(list, id) { together(function () { loadANow(list, id); }); }
function loadANow(list, id) {
	var i;
	if (!list) return;
	keepCustom(); kept = {}; idA = id;
	for (i = 0; i < controls.length; i++) set(controls[i], list[i]);
	shape(); markAll();
}
/* many values at once: the engine keeps the old sound until all of them are there, so nothing in between is heard */
var holding = 0;
function together(work) {
	if (!holding++) outlet(1, "hold", 1);
	try { return work(); } finally { if (!--holding) outlet(1, "hold", 0); }
}
function set(name, value) {
	var o = host.getnamed(name);
	if (o) o.message("int", value);
}

/* ---- morph: gives the engine the values of a second kit, in parts; 0: no second kit */
var slots = /*SLOTS*/;
function baseB(n) { return n === 0 ? initial : kits[n - 1]; }   /* a new device has Init on both sides */
function morphkit(n) {
	var kit = n === kits.length + 1 ? storedB : baseB(n), i;
	kitB = n; if (later) later.cancel();
	second = null;
	if (!kit) { outlet(1, "morphon", 0); show(); markAll(); return; }
	second = {}; for (i = 0; i < controls.length; i++) second[controls[i]] = kit[i];
	sendB();
	show();
	markAll();
}
function sendB() {
	var all = [], i;
	for (i = 0; i < 280; i++) all.push(-1);   /* -1: stays as in sound A */
	for (i = 0; i < slots.length; i++) if (slots[i][0] >= 0 && (fxMoves || !isFx[controls[i]])) all[slots[i][0]] = second[controls[i]] + slots[i][1];
	for (i = 0; i < all.length; i += 56) outlet(1, ["morphkit", i].concat(all.slice(i, i + 56)));
	outlet(1, "morphon", 1);
}
/* the Morph button on the Effects page. Off: the effect stays as in sound A */
var fxMoves = true;
function fxmorph(on) {
	if (fxMoves === (on !== 0)) return;
	fxMoves = on !== 0;
	if (second) sendB();
	if (visible) draw();
}

/* ---- the morph view: copies of the controls (M_ + name) that move while Morph is up. The real controls keep your own kit. */
var views = /*VIEWS*/;   /* control, page, lowest, highest, 0 = stays, 1 = moves, 2 = shows the other choice half way, 11-15 = knob of effect 1-5 */
var effect = /*EFFECT*/, isFx = {};   /* isFx: everything on the Effects page */
(function () { for (var i = 0; i < views.length; i++) if (views[i][1] === 6) isFx[views[i][0]] = 1; })();

var kitB = 0, storedB = null;   /* choice in the menu of sound B; the sound kept with the B button */
var second = null, step = 0, onPage = 0, visible = false, shown = {}, found = {}, clock = null;
function ctl(name) { return found[name] || (found[name] = host.getnamed(name)); }
function own(name) {
	var v = ctl(name).getvalueof();
	if (v !== null && typeof v === "object") v = v[0];
	return Math.round(Number(v));
}
function blend(w, a) {   /* the same sum as in the engine */
	var b = second && second[w[0]], d;
	if (stays(w) || b === undefined || b === null) return a;
	if (w[4] === 2) return step >= 128 ? b : a;
	if (alone(w)) return step === 255 || (step > 0 && second[effect] === w[4] - 10) ? b : a;
	d = (b - a) * step / 255;
	return a + (d < 0 ? -Math.floor(-d + 0.5) : Math.floor(d + 0.5));
}
function stays(w) { return !w[4] || (!fxMoves && isFx[w[0]] === 1); }
function alone(w) { return w[4] > 10 && second[effect] !== own(effect); }   /* two different effects: each keeps its own knobs, and the fader blends the two */
function draw() {
	var i, w, v;
	paint();
	for (i = 0; i < views.length; i++) {
		w = views[i];
		if (w[1] !== onPage) continue;
		v = blend(w, own(w[0]));
		if (shown[w[0]] !== v) { shown[w[0]] = v; ctl("M_" + w[0]).message("set", v); }
	}
}
/* ---- the cymbal voice is a clap when its envelope repeats or it plays the clap sample */
var cymbal = /*CYMBAL*/;   /* controls: repeat, transient wave, transient volume; the number of the clap sample; the button; start sounds */
var kept = {}, wasClap = null;
function heardAt(name) {
	var i;
	for (i = 0; i < views.length; i++) if (views[i][0] === name) return blend(views[i], own(name));
	return 0;
}
function shape() {
	var now = heardAt(cymbal.repeat) >= 2 || (heardAt(cymbal.wave) === cymbal.sample && heardAt(cymbal.volume) >= 20), b;
	if (now === wasClap) return;
	wasClap = now;
	outlet(0, "clap", now ? 1 : 0);
	b = host.getnamed(cymbal.button); if (b) b.message("set", now ? 1 : 0);
	b = host.getnamed("M_" + cymbal.button); if (b) b.message("set", now ? 1 : 0);
}
function sound(n) {   /* the switch on the cymbal page: clap or cymbal, each keeps its last sound until another kit is loaded */
	var from, to, name, now = {};
	if (!ready) return;
	shape(); if (n === (wasClap ? 1 : 0)) return;
	from = wasClap ? "clap" : "cymbal"; to = wasClap ? "cymbal" : "clap";
	for (name in cymbal.sounds.clap) now[name] = own(name);
	kept[from] = now; now = kept[to] || cymbal.sounds[to];
	for (name in now) set(name, now[name]);
	shape();
}
/* the dials and the lit buttons have the color of the sound you hear, between those of A and B. The icons work it out. */
var dialColor = null, painted = {}, lit = { "live.dial": "activedialcolor", "live.text": "activebgoncolor" };
function dialcolor(r, g, b) {
	var i, o, h = ["heard", r, g, b];
	for (i = 1; i < 7; i++) { o = host.getnamed("TWX_Dice" + i); if (o) o.message(h); o = host.getnamed("M_TWX_Dice" + i); if (o) o.message(h); }
	dialColor = [r, g, b, 1]; if (!visible) paint(); }
var rest = null;
function paintRest() { paint(true); }
function paint(all) {   /* the page you see at once, your own dials on the other pages when the fader rests */
	var i, w, name, key;
	if (!dialColor) return;
	key = dialColor.join();
	for (i = 0; i < 2; i++) { w = host.getnamed((i ? "M_" : "") + cymbal.button); if (w) w.message("activebgoncolor", dialColor); }
	for (i = 0; i < views.length; i++) {
		w = views[i];
		if (w[1] !== onPage && (visible || all !== true)) continue;
		name = visible ? "M_" + w[0] : w[0];
		if (painted[name] === key || !lit[ctl(name).maxclass]) continue;
		painted[name] = key; ctl(name).message(lit[ctl(name).maxclass], dialColor);
	}
	if (all === true || visible) return;
	if (!rest) rest = new Task(paintRest, this);
	rest.cancel(); rest.schedule(150);
}
function show() {
	var now = second !== null && step > 0;
	if (now) draw();
	if (now === visible) { outlet(0, "tint", step / 255); return; }
	visible = now;
	outlet(0, "tint", step / 255);
	paint();
	place();
	if (!clock) { clock = new Task(draw, this); clock.interval = 40; }
	if (now) clock.repeat(); else clock.cancel();
	shape();
}
function heard() {   /* the values you hear now, in the order of the kits */
	var i, all = {}, list = [];
	for (i = 0; i < views.length; i++) all[views[i][0]] = blend(views[i], own(views[i][0]));
	for (i = 0; i < controls.length; i++) list.push(all[controls[i]]);
	return list;
}
/* Between the ends two engines can sound together, a stored sound is one of them. So the engine compares how loud each voice is,
   and the volumes and the effect are set so that the stored sound is as loud as what you heard. */
var ratios = null;
function weigh() { ratios = arrayfromargs(arguments); }
function evened() {
	var now = heard(), i, at = {}, p = step / 255, a, b, w, q, late = step >= 128, both = 1;
	ratios = null; outlet(1, "weigh");   /* the answer comes at once through weigh() */
	if (!ratios || ratios.length !== 6) return now;
	for (i = 0; i < controls.length; i++) at[controls[i]] = i;
	a = own(effect); b = fxMoves ? second[effect] : a;
	if (a !== b && at[wetName] !== undefined) {   /* two effects side by side, only one stays */
		q = (late ? a : b) === 0 ? (late ? p : 1 - p) : Math.sqrt(p * p + (1 - p) * (1 - p));
		w = now[at[wetName]] / 100;
		if ((late ? b : a) !== 0) {
			if ((late ? a : b) === 0) now[at[wetName]] = Math.round(100 * w * q);
			else { both = 1 - w + q * w; now[at[wetName]] = Math.round(100 * q * w / both); }
		}
	}
	for (i = 0; i < 6; i++) {
		q = Number(ratios[i]) * (now[at[filters[i][4]]] ? both : 1);
		if (Math.abs(q - 1) > 0.02) now[at[filters[i][3]]] = Math.max(0, Math.min(127, Math.round(now[at[filters[i][3]]] * q)));
	}
	return now;
}
/* ---- trying out: the first click in the list keeps everything as it is, then each click is heard at once, also in a running pattern.
   OK keeps what you hear. Cancel, or closing the list without OK, brings back all that was before the first click. */
var trial = null;
function begin() {
	if (trial || !ready) return;
	if (later) { later.cancel(); if (second && kitB <= kits.length && !same(allB(), baseB(kitB))) keepB(); }
	keepCustom();
	trial = { a: ownAll(), now: ownAll(), idA: idA, kitB: kitB, storedB: storedB, idB: idB, customA: customA, customB: customB, soundA: soundA, soundB: soundB, kept: kept, rolled: rolled.slice() };
}
function endTrial() { if (trial) { trial = null; markAll(); } }
var closedAt = 0, loadedAt = 0;
function accept() { if (!trial) return; trial = null; if (browsing) closedAt = new Date().getTime(); browsing = 0; markAll(); place(); }
function dismiss() { if (!trial) return; restore(); browsing = 0; markAll(); place(); }
function restore() { together(function () { restoreNow(); }); }
function restoreNow() {
	var t = trial, i;
	if (!t) return;
	trial = null; if (later) later.cancel();
	for (i = 0; i < controls.length; i++) if (own(controls[i]) !== t.a[i]) set(controls[i], t.a[i]);
	kept = t.kept; idA = t.idA; soundA = t.soundA; soundB = t.soundB; rolled = t.rolled;
	if (t.storedB && t.storedB !== storedB) { storedB = t.storedB; outlet(3, storedB); }
	storedB = t.storedB;
	morphkit(t.kitB); outlet(0, "kitb", t.kitB);
	idB = t.idB; customA = t.customA; customB = t.customB; keepCustoms();
	if (!customB) outlet(5, ["customb", 0]);
	shape(); showList();
}
function storea() { together(function () { storeaNow(); }); }
function storeaNow() {   /* what you hear becomes sound A; at the left end it already is */
	endTrial();
	var i, now;
	if (!visible) { customA = ownAll(); keepCustoms(); markAll(); return; }
	now = evened();
	for (i = 0; i < controls.length; i++) if (now[i] !== own(controls[i])) set(controls[i], now[i]);
	outlet(0, "fader", 0);
	idA = ""; customA = now; keepCustoms(); markAll();
}
function storeb() {   /* what you hear becomes sound B; the fader goes there, unless it is at A */
	var up = visible;
	endTrial();
	storedB = visible && step < 255 ? evened() : heard(); idB = ""; customB = storedB; keepCustoms();
	outlet(3, storedB);
	morphkit(kits.length + 1);
	outlet(0, "kitb", kits.length + 1);
	if (up) outlet(0, "fader", 100);
}
function stored() {   /* from the Live Set, and the echo of storeb */
	var list = arrayfromargs(arguments);
	if (list.length !== controls.length || (storedB && list.join() === storedB.join())) return;
	storedB = list;
	if (kitB === kits.length + 1) morphkit(kitB);
}
function amount(percent) { step = Math.round(Math.max(0, Math.min(100, percent)) * 2.55); if (!visible || step === 0) show(); else { outlet(0, "tint", step / 255); shape(); } }
function page(y) { helping = false; onPage = Math.round((-y - /*TOP*/) / /*STEP*/); if (onPage >= 0 && onPage < 3) toDrum = onPage; if (browsing) { restore(); browsing = 0; markAll(); } place(); if (visible) draw(); paint(); if (floating && tabNow === 2 && onPage < 6) suit(false); }
/* what the window of the pages shows: a page, its morph view, or the list of all kits below the pages */
var browsing = 0;   /* 1: the list is open in the device */
var helping = false;   /* the short manual lies on top of the page or the list */
function manual() { helping = !helping; place(); }
function place() { if (!browsing && !floating) picker(0); outlet(2, helping || browsing || !visible ? 0 : -/*ASIDE*/, -/*TOP*/ - (helping ? 8 : browsing ? 7 : onPage) * /*STEP*/); }
/* ---- the list: kits, own kits, single sounds by type, own sounds. The same list is in the device and in a window of its own. */
var parts = /*PARTS*/;       /* of each voice: its places in a kit; the three drums have the same order */
var partNames = /*PARTNAMES*/;   /* names of these values in the file, for drum, snare, cymbal and hats */
var kinds = /*KINDS*/;       /* of each kit: type of each voice, a digit */
var typeNames = /*TYPES*/, groupNames = ["All", "Drums", "Snare", "Cym/Clap", "Hats"], voiceNames = ["Drum 1", "Drum 2", "Drum 3", "Snare", "Cymbal", "Hats"];
var initial = /*START*/;     /* the sound of a new device */
var added = [];              /* names of the kits from a folder */
var idA = "init", idB = "";  /* which entry sound A and sound B come from */
var customA = null, customB = null;   /* changed sounds: the last ones, also in the Live Set */
var tabNow = 0, sideNow = 1, typeNow = 0, groupNow = 0, toDrum = 0, soundA = "", soundB = "", armed = "", last = "";
function same(a, b) { var i; if (!a || !b) return false; for (i = 0; i < controls.length; i++) if (a[i] !== b[i]) return false; return true; }
function ownAll() { var i, l = []; for (i = 0; i < controls.length; i++) l.push(own(controls[i])); return l; }
function allB() { var i, l = []; if (!second) return null; for (i = 0; i < controls.length; i++) l.push(second[controls[i]]); return l; }
function fromFile(n) {
	var v = values(files[n - 1]), i, l = [];
	if (!v) return null;
	for (i = 0; i < controls.length; i++) l.push(v[controls[i]] === undefined ? initial[i] : v[controls[i]]);
	return l;
}
function listOf(id) {
	var n = Number(String(id).slice(1)), k = String(id).charAt(0);
	return id === "init" ? initial : id === "ca" ? customA : id === "cb" ? customB : k === "k" ? kits[n - 1] : k === "u" ? (user.kits[n] || {}).v : null;   /* kits from a folder are compared when they are loaded */
}
function nameOf(id) {
	var n = Number(String(id).slice(1)), k = String(id).charAt(0);
	return id === "init" ? "Init" : k === "k" ? menu[n - 1] : k === "f" ? added[n - 1] : k === "u" && user.kits[n] ? user.kits[n].n : "";
}
/* the entry that has exactly these values; "" for a changed sound */
var fromFolder = {};
function match(list, first) {
	var i;
	if (first && (same(list, listOf(first)) || same(list, fromFolder[first]))) return first;
	for (i = 0; i < user.kits.length; i++) if (same(list, user.kits[i].v)) return "u" + i;
	for (i = 0; i < kits.length; i++) if (same(list, kits[i])) return "k" + (i + 1);
	return same(list, initial) ? "init" : "";
}
function keepCustom() {   /* before a kit replaces sound A: a changed sound stays in the list as Custom A */
	var l;
	if (!ready) return;
	l = ownAll(); if (trial && same(l, trial.now)) return;   /* what is only tried out does not become Custom A, what was turned by hand does */
	if (match(l, idA) === "" && !same(l, customA)) { customA = l; keepCustoms(); }
}
function keepCustoms() {
	if (customA) outlet(5, ["customa"].concat(customA));
	if (customB) outlet(5, ["customb"].concat(customB));
}
function customa() { var l = arrayfromargs(arguments); if (l.length === controls.length) { customA = l; if (!ready) return; if (tabNow === 0) showList(); } }   /* from the Live Set, and the echo of keepCustoms */
function customb() { var l = arrayfromargs(arguments); if (l.length === controls.length) { customB = l; if (!ready) return; if (tabNow === 0) showList(); } }
function check() { if (ready) markAll(); }   /* a control has moved */
function markAll() {
	var a, b, x, y, t;
	if (!ready) return;
	a = ownAll(); x = idA = match(a, idA);
	t = allB(); y = !second ? "" : kitB === 0 ? "init" : kitB <= kits.length ? "k" + kitB : (idB = match(t, idB));
	if (kitB <= kits.length && second && !same(t, baseB(kitB))) y = "";
	a = x ? nameOf(x) : "Custom A"; b = !second ? "Init" : y ? nameOf(y) : "Custom B";
	if (!x) x = same(ownAll(), customA) ? "ca" : ""; if (second && !y) y = same(t, customB) ? "cb" : "";
	outlet(0, "namea", "caption", a); outlet(0, "nameb", "caption", b);
	outlet(0, "namea", "lit", browsing && sideNow === 1 ? 1 : 0); outlet(0, "nameb", "lit", browsing && sideNow === 2 ? 1 : 0);
	if (tabNow > 1) { x = soundA; y = soundB; }
	outlet(4, "marks", x || "none", y || "none"); outlet(4, "side", sideNow);
	outlet(4, "state", tabNow, sideNow, toDrum, tabNow > 1 && forDrums() ? 1 : 0, listening ? 1 : 0, trial ? 1 : 0);
}
function forDrums() { return tabNow === 2 ? typeNow < 6 : groupNow < 2; }
function groupOf(v) { return v < 3 ? 0 : v - 2; }
function showList() {
	var l = [], i, v, n, k, u;
	if (tabNow === 0) {
		l.push("init", "Init");
		if (customA) l.push("ca", "Custom A");
		if (customB) l.push("cb", "Custom B");
		for (i = 0; i < menu.length; i++) l.push("k" + (i + 1), menu[i]);
		for (i = 0; i < added.length; i++) l.push("f" + (i + 1), added[i]);
		l.push("add", "+ LXR kits ...");
	} else if (tabNow === 1) { for (i = 0; i < user.kits.length; i++) l.push("u" + i, user.kits[i].n); if (l.length) l.push("lxr", "LXR export ..."); }
	else if (tabNow === 2) {
		for (i = 0; i < kits.length + added.length; i++) {
			k = i < kits.length ? kinds[i] : "033689";
			for (v = 0; v < 6; v++) if (Number(k.charAt(v)) === typeNow) {
				n = i < kits.length ? menu[i] : added[i - kits.length];
				l.push("s" + i + "_" + v, ((v === 1 || v === 2) && k.charAt(2) === k.charAt(1)) ? n.replace(/( \[[^\]]*\])?$/, " " + v + "$1") : n);
			}
		}
	} else for (i = 0; i < user.sounds.length; i++) { u = user.sounds[i]; if (!groupNow || u.g === groupNow - 1) l.push("v" + i, u.n); }
	outlet(4, ["types", tabNow === 2 ? typeNow : groupNow].concat(tabNow === 2 ? typeNames : tabNow === 3 ? groupNames : []));
	outlet(4, ["items", 0].concat(l.slice(0, 120)));
	for (i = 120; i < l.length; i += 120) outlet(4, ["items", i / 2].concat(l.slice(i, i + 120)));
	if (!l.length) say(tabNow === 1 ? "No own kits yet: type a name and click Save as" : "No own sounds yet: open a voice, come back, type a name and click Save as");
	markAll();
}
function say(text) { outlet(4, "say", text); }
/* from the names in the left column and from the head of the list */
var floating = false, listening = true;   /* floating: the list is in its own window */
function browse(n) {
	claim();
	if (helping) { helping = false; if (browsing) { place(); return; } }   /* a click on the name of a kit: the kits, or the own kits if it is one of them */
	var own = String(n === 2 ? idB : idA).charAt(0) === "u" ? 1 : 0;
	if (floating) { sideNow = n; tabNow = own; suit(false); outlet(4, "undock"); return; }
	if (browsing && sideNow === n && tabNow < 2) { restore(); browsing = 0; } else { browsing = 1; sideNow = n; tabNow = own; suit(false); }
	markAll(); place();
}
function presets() {
	claim();
	if (helping) { helping = false; if (browsing) { place(); return; } }   /* the button beside the names: the sounds that fit the chosen voice */
	if (floating) { nearSide(); suit(true); outlet(4, "undock"); return; }
	if (browsing) restore();
	browsing = browsing ? 0 : 1; if (browsing) { nearSide(); suit(true); }
	markAll(); place();
}
function nearSide() { sideNow = step >= 128 ? 2 : 1; }   /* the list opens for the sound that is nearer to the fader */
function suit(go) {
	if (onPage < 6) typeNow = typeOf(onPage);
	if (go) tabNow = onPage < 6 ? 2 : 0;
	noRename(); armed = last = ""; showList();
}
function dock() {   /* into its own window and back into the device */
	helping = false; floating = !floating; browsing = floating ? 0 : 1;
	outlet(4, floating ? "undock" : "redock"); markAll(); place();
}
function listen(on) { listening = on !== 0; markAll(); }   /* the headphones: play a sound when it is chosen; from the Live Set */
/* the colors of A and B: kept in the Live Set, and in the file of the user as the start for new devices */
var standard = [[1, 0.388, 0.498], [0.235, 0.69, 1]], inkNow = [standard[0], standard[1]], inkOfSet = false;
/* version 0.26 kept numbers of these colors */
var palette = [[1, 0.64, 0.2], [1, 0.84, 0.25], [0.74, 0.9, 0.3], [0.38, 0.86, 0.46], [0.3, 0.88, 0.74], [0.34, 0.8, 1], [0.44, 0.63, 1], [0.58, 0.45, 1], [0.8, 0.5, 1], [1, 0.5, 0.78], [1, 0.44, 0.4], [0.92, 0.92, 0.92]];
function twoColors(l) {
	var i;
	if (!l) return null;
	if (l.length === 2) return palette[l[0]] && palette[l[1]] ? [palette[l[0]], palette[l[1]]] : null;
	if (l.length !== 6) return null;
	for (i = 0; i < 6; i++) if (!(l[i] >= 0 && l[i] <= 1)) return null;
	return [l.slice(0, 3), l.slice(3)];
}
/* the buttons have black letters: a dark color gets lighter until they can be read */
function bright(c) {
	var l = c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722, t = l < 0.47 ? (0.47 - l) / (1 - l) : 0, i, o = [];
	for (i = 0; i < 3; i++) o.push(Math.round((c[i] + (1 - c[i]) * t) * 1000) / 1000);
	return o;
}
var picking = 0;   /* 1 or 2: the color field for A or B is open in the list */
function picker(n) { if (n === picking) return; picking = n; outlet(4, "picker", n); }
function ink(at, back) {   /* opens and closes the color field; with Shift back to the standard color */
	if (at !== 1 && at !== 2) return;
	if (back) chosen(at, standard[at - 1][0], standard[at - 1][1], standard[at - 1][2]);
	else picker(picking === at ? 0 : at);
}
function shade(at, r, g, b) {   /* while the mouse moves: seen at once, not stored yet */
	if (!(r >= 0 && r <= 1 && g >= 0 && g <= 1 && b >= 0 && b <= 1)) return;
	inkNow[at - 1] = bright([r, g, b]); inkOfSet = true; paintAll(); return true;
}
function chosen(at, r, g, b) {
	if (!shade(at, r, g, b)) return;
	var both = inkNow[0].concat(inkNow[1]);
	outlet(5, ["colors"].concat(both));
	readUser(); if (!broken) { user.colors = both; writeUser(); }
}
function colors() { var l = twoColors(arrayfromargs(arguments)); if (!l) return; inkNow = l; inkOfSet = true; if (ready) paintAll(); }   /* from the Live Set */
function paintAll() {
	var h = ["hues"].concat(inkNow[0], inkNow[1]);
	outlet(0, h); outlet(4, h);
}
function hear() { listening = !listening; outlet(5, "listen", listening ? 1 : 0); markAll(); }
function tab(n) { claim(); picker(0); tabNow = n; noRename(); armed = last = ""; if (n === 2) aim(); showList(); }
function side(n) { sideNow = n; markAll(); }
function drum(n) { toDrum = n; markAll(); }
function type(n) { claim(); if (tabNow === 2) { typeNow = n; aim(); } else groupNow = n; showList(); }
function aim() { if (typeNow === 0) toDrum = 0; else if (typeNow < 6 && toDrum === 0) toDrum = 1; }   /* a kick goes to drum 1, everything else not */
/* arrow keys: they belong to the list that was clicked last, also when several devices are open. The list knows its rows and columns. */
var hands = new Global("dimorph_hands"), me = String(Math.random()), moved_at = 0;
function claim() { hands.owner = me; }
function pressed(sign, place, mods, code) {
	var way = { 28: [-1, 0], 29: [1, 0], 30: [0, -1], 31: [0, 1], 63234: [-1, 0], 63235: [1, 0], 63232: [0, -1], 63233: [0, 1] }[sign] || { "-9": [0, -1], "-10": [0, 1], "-11": [-1, 0], "-12": [1, 0] }[code], now;
	if (!way || hands.owner !== me || !(browsing || floating) || helping || picking || renaming) return;
	now = new Date().getTime();
	if (now - moved_at < 50) return;   /* a key that is held down */
	if (way[1] && mods & 512) way = [way[1], 0];   /* Shift: a whole column */
	else if (way[0] && !floating) return;   /* in the device Live takes left and right for itself and goes to the next device */
	moved_at = now; outlet(4, "step", way[0], way[1], floating ? 1 : 0);
}
function pick(id) { claim(); choose(sideNow, String(id)); if (trial) trial.now = ownAll(); }
function pickother(id) { claim(); choose(3 - sideNow, String(id)); if (trial) trial.now = ownAll(); }
function choose(at, id) {
	var k = id.charAt(0), n = Number(id.slice(1)), l;
	noRename(); armed = ""; last = id;
	if (id === "add" || id === "lxr") { asksUser = false; asksExport = id === "lxr"; if (asksExport) say("Choose a folder for the LXR files, best an empty one"); outlet(0, "open"); return; }
	if (k === "s" || k === "v") { single(at, id); return; }
	if (k === "f") { l = fromFile(n); fromFolder[id] = l; } else l = listOf(id);
	if (!l) return;
	l = l.slice(); begin(); loadedAt = new Date().getTime();
	if (at === 1) loadA(l, id === "ca" || id === "cb" ? "" : id);
	else if (k === "k") { idB = ""; outlet(0, "kitb", n); morphkit(n); }
	else toB(l, id === "ca" || id === "cb" ? "" : id);
}
function toB(list, id) { together(function () { toBNow(list, id); }); }
function toBNow(list, id) {   /* everything but the built-in kits is sound B by its values, and stays in the Live Set */
	storedB = list; idB = id; outlet(3, storedB); morphkit(kits.length + 1); outlet(0, "kitb", kits.length + 1); markAll();
}
function single(at, id) {
	var dst = together(function () { return singleNow(at, id); });
	if (listening && dst !== undefined) outlet(1, "hit", dst);
}
function singleNow(at, id) {   /* one sound: into the voice it was made for, or into the chosen drum */
	var q, src, dst, v, i, l, m, p, u;
	if (id.charAt(0) === "s") {
		q = id.slice(1).split("_"); i = Number(q[0]); src = Number(q[1]); l = i < kits.length ? kits[i] : fromFile(i - kits.length + 1); if (!l) return;
		v = []; for (i = 0; i < parts[src].length; i++) v.push(l[parts[src][i]]);
	} else {
		u = user.sounds[Number(id.slice(1))]; if (!u) return;
		src = u.src; m = partNames[u.g]; v = []; for (i = 0; i < m.length; i++) v.push(u.v[m[i]] === undefined ? initial[parts[u.g ? u.g + 2 : 0][i]] : u.v[m[i]]);
	}
	dst = src < 3 ? toDrum : src; m = partNames[groupOf(src)]; p = parts[dst];
	v[m.indexOf("LFO_Voice")] = moved(v[m.indexOf("LFO_Voice")], src, dst, v, m); i = m.indexOf("LFO_Retrig"); if (v[i] === src + 1) v[i] = dst + 1;
	begin();
	if (at === 1) { keepCustom(); for (i = 0; i < p.length; i++) set(controls[p[i]], v[i]); soundA = id; if (dst === 4) kept = {}; shape(); }
	else { l = allB() || ownAll(); for (i = 0; i < p.length; i++) l[p[i]] = v[i]; soundB = id; customB = l; keepCustoms(); toB(l, ""); }
	markAll();
	return dst;
}
function moved(voice, src, dst, v, m) { if (voice === src) return dst; if (src !== dst || voice !== dst) v[m.indexOf("LFO_Amount")] = 0; return dst; }   /* an LFO for another voice of its kit has nothing to do here */

/* ---- dice: 1 changes a little, 2 clearly, 3 takes another sound of the same type and changes that. For one voice or for all; notes, mix and effects stay.
   The sound that is nearer to the fader changes. Every new sound is as loud as the one before. */
var ownKits = /*OWN*/, rolled = [], loudNow = null;
function loudness() { loudNow = arrayfromargs(arguments); }
function measure(at) { loudNow = null; outlet(1, "loud", at === 2 ? 1 : 0); return loudNow && loudNow.length === 6 ? loudNow : null; }   /* the answer comes at once */
function typeOf(v) {
	var id = v < 1 || v > 2 ? "" : idA, t;
	if (v === 0) return 0;
	if (v === 3) return 6;
	if (v === 4) return wasClap ? 7 : 8;
	if (v === 5) return 9;
	t = id.charAt(0) === "k" ? Number(kinds[Number(id.slice(1)) - 1].charAt(v)) : 0;
	return t > 0 && t < 6 ? t : typeNow > 0 && typeNow < 6 ? typeNow : 1;
}
function chance(p) { return Math.random() < p; }
function around(x, width, lo, hi) { var n = Math.round(x + (Math.random() + Math.random() - 1) * width); return Math.max(Math.min(lo, x), Math.min(Math.max(hi, x), n)); }   /* a value that is already outside its bounds may stay */
/* how far each value may go: [part of the strength, lowest, highest]; what is not here stays */
var ways = { Osc_PWM: [1, 10, 118], Osc_Noise: [0.8, 40, 127], Osc_Mix: [0.7, 20, 118], Amp_EG_Attack: [0.12, 0, 14], Amp_EG_Decay: [0.6, 6, 100], Closed_Hat_Amp_EG_Decay: [0.3, 1, 14], Open_Hat_Amp_EG_Decay: [0.6, 8, 60], Amp_EG_Slope: [1, 0, 90],
	Pitch_EG_Decay: [0.7, 2, 80], Pitch_EG_Slope: [0.8, 4, 80], Pitch_EG_Amount: [0.6, 0, 70], FM_Amount: [0.9, 0, 120], FM_Gain_1: [0.9, 0, 127], FM_Gain_2: [0.9, 0, 127],
	Transient_Volume: [1, 0, 110], Transient_Freq: [1, 8, 110], Filter_Freq: [0.6, 22, 122], Filter_Reso: [0.8, 0, 106], Filter_Drive: [0.6, 0, 90], LFO_Amount: [0.7, 0, 64], LFO_Offset: [0.8, 0, 127], Mix_Drive: [0.7, 0, 100], Mix_S_Rate: [0.2, 60, 127], Mix_Pan: [0.3, -34, 34] };
var kickWays = { Osc_Fine: [1, -63, 63], Amp_EG_Decay: [0.22, 11, 60], Amp_EG_Slope: [0.4, 14, 112], Pitch_EG_Decay: [0.4, 0, 60], Pitch_EG_Slope: [0.3, 12, 50], Pitch_EG_Amount: [0.3, 8, 127], Transient_Volume: [0.9, 0, 127], Transient_Freq: [0.7, 0, 90], Mix_Drive: [0.5, 14, 104] };
function vary(l, v, strength, tune) {   /* changes the values of voice v in the list */
	var m = partNames[groupOf(v)], p = parts[v], w = v === 0 ? kickWays : ways, width = strength === 1 ? 26 : 44, often = strength === 1 ? 0.8 : 0.9, i, n, x, flat = l[p[m.indexOf("Filter_Type")]] === 7;
	for (i = 0; i < m.length; i++) {
		n = m[i]; x = l[p[i]];
		if (w[n] && chance(often) && !(flat && /^Filter/.test(n)) && !(n === "LFO_Amount" && x === 0)) l[p[i]] = around(x, width * w[n][0], w[n][1], w[n][2]);
		if (strength === 1 || v === 0) continue;
		if (n === "Osc_Coarse") l[p[i]] = Math.max(-60, Math.min(67, x + tune));
		else if (/^FM_Freq/.test(n) && (v > 3 || v === 0)) l[p[i]] = around(x, 7, -60, 67);
		else if (n === "FM_Freq") l[p[i]] = Math.max(-60, Math.min(67, x + tune));
		else if (n === "Transient_Wave" && x !== 9 && chance(0.3)) l[p[i]] = 1 + Math.floor(Math.random() * 13);
		else if (n === "LFO_Sync" && x > 0 && chance(0.4)) l[p[i]] = 2 + Math.floor(Math.random() * 6);
		else if (n === "LFO_Wave" && chance(0.3)) l[p[i]] = Math.floor(Math.random() * 6);
	}
	if (v === 5 && l[p[m.indexOf("Open_Hat_Amp_EG_Decay")]] < l[p[m.indexOf("Closed_Hat_Amp_EG_Decay")]] + 6) l[p[m.indexOf("Open_Hat_Amp_EG_Decay")]] = l[p[m.indexOf("Closed_Hat_Amp_EG_Decay")]] + 6;
}
function another(l, v, from) {   /* puts a sound of the same type into the list; from: this kit, or -1 */
	var t = typeOf(v), all = [], i, u, k, src, m = partNames[groupOf(v)], w, r;
	if (from >= 0) { k = from; src = v; }
	else {
		for (i = 0; i < kits.length; i++) for (u = 0; u < 6; u++) if (Number(kinds[i].charAt(u)) === t && (v > 0 || i < ownKits)) all.push([i, u]);
		if (!all.length) return;
		r = all[Math.floor(Math.random() * all.length)]; k = r[0]; src = r[1];
	}
	w = []; for (i = 0; i < parts[src].length; i++) w.push(kits[k][parts[src][i]]);
	i = m.indexOf("LFO_Voice"); w[i] = moved(w[i], src, v, w, m); i = m.indexOf("LFO_Retrig"); if (w[i] === src + 1) w[i] = v + 1;
	for (i = 0; i < w.length; i++) l[parts[v][i]] = w[i];
}
function put(at, l) { together(function () { putNow(at, l); }); }
function putNow(at, l) {   /* a list becomes sound A or B; only what is new is sent */
	var i;
	if (at === 1) { for (i = 0; i < controls.length; i++) if (own(controls[i]) !== l[i]) set(controls[i], l[i]); shape(); }
	else { customB = l; keepCustoms(); toB(l, ""); }
}
function roll(v, strength) {   /* the tries are not heard, only the result */
	if (together(function () { return rollNow(v, strength); }) && v < 6 && listening) outlet(1, "hit", v);
}
function rollNow(v, strength) {
	var at = second && step >= 128 ? 2 : 1, old = at === 2 ? allB() : ownAll(), l, from, was = measure(at), now, todo = [], i, tries, vol, q, tune = [0, 0, 3, -3, 5, -5, 7, 12, -12], a, pair;
	for (i = 0; i < 6; i++) if (v === i || (v === 6 && !(guarded >> i & 1))) todo.push(i);   /* its own dice still turn a locked voice */
	if (!todo.length) return;
	if (at === 1) keepCustom();
	rolled.push([at, old]); if (rolled.length > 30) rolled.shift();
	l = old.slice();
	for (tries = 0; tries < 5 && todo.length; tries++) {   /* a voice that came out silent is rolled again */
		a = tune[Math.floor(Math.random() * tune.length)]; pair = -1;
		if (strength === 3 && v === 6) { from = []; for (i = 0; i < kits.length; i++) if (kinds[i].charAt(1) !== "0" && Number(kinds[i].charAt(1)) === typeOf(1)) from.push(i); if (from.length) pair = from[Math.floor(Math.random() * from.length)]; }
		for (i = 0; i < todo.length; i++) {
			from = todo[i]; for (q = 0; q < parts[from].length; q++) l[parts[from][q]] = old[parts[from][q]];
			if (strength === 3) { another(l, from, from === 1 || from === 2 ? pair : -1); vary(l, from, from === 0 ? 1 : 2, 0); }   /* drum 2 and drum 3 come from one kit, so that they fit */
			else vary(l, from, strength, v === 6 || from === 3 ? (from === 3 ? 0 : a) : a);
		}
		put(at, l); now = measure(at); if (!was || !now) break;
		for (i = todo.length - 1; i >= 0; i--) {
			from = todo[i]; if (was[from] < 0.0005) { todo.splice(i, 1); continue; }
			if (now[from] < 0.0005) continue;
			vol = parts[from][partNames[groupOf(from)].indexOf("Mix_Volume")]; q = l[vol] * was[from] / now[from];
			if (q > 200) continue;   /* far too quiet */
			l[vol] = Math.max(1, Math.min(127, Math.round(q))); todo.splice(i, 1);
		}
	}
	for (i = 0; i < todo.length && was; i++) for (q = 0; q < parts[todo[i]].length; q++) l[parts[todo[i]][q]] = old[parts[todo[i]][q]];
	put(at, l); if (tabNow === 0) showList(); else markAll();
	return true;
}
function unroll() { var r = rolled.pop(); if (!r) return; put(r[0], r[1]); markAll(); }

/* ---- own kits and sounds: one file for all Live Sets */
var user = { kits: [], sounds: [] }, userDir = "", userFrom = "", broken = false, asksUser = false, waiting = "", FILE = "Dimorph User.json", BEFORE = ["Changeling User.json", "Trommelwerk User.json"];   /* earlier names of the device: 0.46, up to 0.45 */
var homesNow = [], byHand = false;   /* folders of the engine: the User Library of Live comes first */
function homes() { homesNow = arrayfromargs(arguments).map(String); }
function userdir(path) { userDir = String(path); readUser(); showList(); }   /* from the Live Set, if it had to be chosen by hand */
function places() {   /* the User Library of Live, else the documents of this user */
	var out = userDir && (byHand || !homesNow.length) ? [userDir].concat(homesNow) : homesNow.slice(0), from = [], p = host, i, m, home = "";
	while (p) { if (p.filepath) from.push(String(p.filepath)); p = p.parentpatcher; }
	for (i = 0; i < from.length; i++) {
		m = /^(.*\/User Library)\//.exec(from[i]); if (m) out.push(m[1]);
		m = /^(.*?\/Users\/[^\/]+)\//.exec(from[i]); if (m && !home && !/\/Shared$/.test(m[1])) home = m[1];
	}
	if (home) out.push(home + "/Music/Ableton/User Library", home + "/Documents/Ableton/User Library", home + "/Documents");
	if (userDir && out.indexOf(userDir) < 0) out.push(userDir);
	return out;
}
function readText(path) {
	var f = new File(path, "read"), t = "", x;
	if (!f.isopen) return null;
	while (f.position < f.eof && (x = f.readstring(2000)) && x.length) t += x;
	f.close(); return t;
}
function writeText(path, text) {
	var f = new File(path, "write", "TEXT"), i;
	if (!f.isopen) return false;
	f.eof = 0; f.position = 0;
	for (i = 0; i < text.length; i += 2000) f.writestring(text.substr(i, 2000));
	f.close(); return readText(path) === text;
}
function readUser() {
	var p = places(), names = [FILE].concat(BEFORE), q, i, t, d, k, j, map, l;
	for (q = 0; q < names.length * p.length; q++) {   /* first the file of this name in all places, then the old ones; they are only read */
		i = q % p.length; t = readText(p[i] + "/" + names[Math.floor(q / p.length)]); if (!t) continue;
		userFrom = p[i];
		try { d = JSON.parse(t); if (!d.kits || !d.sounds) throw 0; } catch (e) { broken = true; post("Dimorph: cannot understand " + p[i] + "/" + names[Math.floor(q / p.length)] + "\n"); return; }
		broken = false; map = {}; for (j = 0; j < d.controls.length; j++) map[d.controls[j]] = j;
		user = { kits: [], sounds: d.sounds, colors: d.colors };
		for (k = 0; k < d.kits.length; k++) {   /* a file of another version: missing values are those of a new device */
			l = []; for (j = 0; j < controls.length; j++) l.push(map[controls[j]] === undefined ? initial[j] : d.kits[k].v[map[controls[j]]]);
			user.kits.push({ n: d.kits[k].n, v: l });
		}
		return;
	}
}
function writeUser() {
	var t = JSON.stringify({ format: 1, controls: controls, kits: user.kits, sounds: user.sounds, colors: user.colors }).replace(/[^ -~]/g, function (c) { return "\\u" + ("000" + c.charCodeAt(0).toString(16)).slice(-4); }), p = userFrom && !homesNow.length ? [userFrom] : places(), i, old;
	for (i = 0; i < p.length; i++) {
		old = readText(p[i] + "/" + FILE); if (old) writeText(p[i] + "/Dimorph User Backup.json", old);
		if (writeText(p[i] + "/" + FILE, t)) { userFrom = p[i]; return true; }
	}
	post("Dimorph: cannot write in " + (p.join(", ") || "any folder") + "\n");
	return false;
}
/* another name for the entry clicked last: its name goes into the field, return stores what stands there then */
var renaming = "";
function noRename() { if (renaming) { renaming = ""; outlet(4, "unname"); } }
function rename() {
	var k = last.charAt(0), n = Number(last.slice(1)), all = k === "u" ? user.kits : k === "v" ? user.sounds : null;
	if (renaming) { noRename(); say("Name unchanged"); return; }
	if (!all || !all[n] || tabNow !== (k === "u" ? 1 : 3)) { say("Click one of your own entries first"); return; }
	renaming = last; armed = ""; outlet(4, ["name"].concat(all[n].n.split(" "))); say("Change the name at the top right and press return");
}
function renamed(name) {
	var k = renaming.charAt(0), n = Number(renaming.slice(1)), one = (k === "u" ? user.kits : user.sounds)[n], old, g, i, all, at = -1;
	noRename(); if (!one || !name || name === one.n) { say("Name unchanged"); return; }
	old = one.n; g = one.g; readUser(); if (broken) { say("Not saved: " + FILE + " is damaged"); return; }
	all = k === "u" ? user.kits : user.sounds;
	for (i = 0; i < all.length; i++) if (all[i].g === g) { if (all[i].n === name) { say("There is already one called " + name); return; } if (all[i].n === old) at = i; }
	if (at < 0) { showList(); say(old + " is no longer there"); return; }
	all[at].n = name; if (!writeUser()) { all[at].n = old; say("Could not write " + FILE); return; }
	last = k + at; showList(); say("New name: " + name);
}
function save() {
	var name = arrayfromargs(arguments).join(" ").replace(/\\/g, "").replace(/\s+/g, " ").replace(/^ | $/g, ""), single = tabNow > 1, all, v, g, i, o, m, list, kind = single ? "sounds" : "kits", at = -1;
	if (name === "bang") name = "";   /* an empty name field */
	if (renaming) { renamed(name); return; }
	readUser();   /* another Dimorph may have saved in the meantime */
	if (broken) { say("Not saved: " + FILE + " is damaged"); return; }
	list = sideNow === 2 ? allB() : ownAll(); if (!list) { say("There is no sound B yet"); return; }
	if (single) {
		v = onPage; if (v > 5) { say("Choose a voice first"); return; }
		g = groupOf(v); m = partNames[g]; o = {}; for (i = 0; i < m.length; i++) o[m[i]] = list[parts[v][i]];
	}
	all = user[kind];
	if (!name) for (i = all.length + 1; !name; i++) { name = (single ? voiceNames[v] : "Kit") + " " + i; for (m = 0; m < all.length; m++) if (all[m].n === name) name = ""; }
	for (i = 0; i < all.length; i++) if (all[i].n === name && (!single || all[i].g === g)) at = i;
	o = single ? { n: name, g: g, src: v, v: o } : { n: name, v: list };
	if (at < 0) { at = all.length; all.push(o); m = "Saved: "; } else { all[at] = o; m = "Replaced: "; }
	if (!writeUser()) {
		readUser(); if (at === all.length - 1 && m === "Saved: ") all.pop();
		waiting = name; asksUser = true; asksExport = false; say("Please choose a folder for your sounds"); outlet(0, "open"); return;
	}
	if (single) { tabNow = 3; groupNow = 0; if (sideNow === 1) soundA = "v" + at; else soundB = "v" + at; } else { tabNow = 1; if (sideNow === 1) idA = "u" + at; else idB = "u" + at; }
	showList(); last = (single ? "v" : "u") + at; say(m + name);
}
function erase() {   /* the entry clicked last, after a second click */
	var k = last.charAt(0), n = Number(last.slice(1)), all = k === "u" ? user.kits : k === "v" ? user.sounds : null, name, g;
	if (!all || !all[n] || tabNow !== (k === "u" ? 1 : 3)) { say("Click one of your own entries first"); return; }
	name = all[n].n; g = all[n].g;
	if (armed !== last) { armed = last; say("Click Delete again to remove " + name); return; }
	readUser(); all = k === "u" ? user.kits : user.sounds; armed = last = "";
	for (n = 0; n < all.length; n++) if (all[n].n === name && all[n].g === g) { all.splice(n, 1); break; }
	soundA = soundB = ""; if (writeUser()) { showList(); say("Removed: " + name); } else say("Could not write " + FILE);
}
/* ---- solo and mute: the buttons on the pages, by the icons or by MIDI mapping */
var buttons = /*BUTTONS*/;
var guarded = 0;   /* a bit for each voice that the kit dice leave alone */
function guards(mask) { guarded = Number(mask) & 63; outlet(0, "guard", guarded); }   /* from the Live Set */
function flip(kind, v) { if (kind === "guard") { guards(guarded ^ (1 << Math.min(5, v))); outlet(5, "guards", guarded); return; } var n = buttons[kind] && buttons[kind][v]; if (n) set(n, own(n) ? 0 : 1); }
function limit(w, x) { return Math.max(w[2], Math.min(w[3], Math.round(x))); }
function g(i, wanted) {   /* turned by hand in the morph view: both sounds move so that the dial has its whole way */
	var w = views[i], name, a, b, t, d, n, now;
	if (!visible || !w) return;
	if (wanted === shown[w[0]]) return;   /* the dial only repeats what it shows */
	now = new Date().getTime();
	/* not turned by hand: the list or the manual lies over the dials, the list was just closed, or a kit has just come */
	if ((browsing && !floating) || helping || now - closedAt < 300 || now - loadedAt < 300) { shown[w[0]] = undefined; draw(); return; }
	name = w[0]; a = own(name); b = second[name]; t = step / 255;
	if (stays(w) || b === undefined) a = wanted;
	else if (w[4] === 2) { if (step < 128) a = wanted; else b = wanted; }
	else if (alone(w)) { if (step === 255 || second[effect] === w[4] - 10) b = wanted; else a = wanted; }
	else {
		d = wanted - blend(w, a); n = (1 - t) * (1 - t) + t * t;   /* the nearer sound moves more */
		if (t < 0.5) {
			b = limit(w, b + d * t / n); a = limit(w, (wanted - b * t) / (1 - t));
			if (t > 0) b = nearest(w, b, function (x) { return a * (1 - t) + x * t; }, wanted, t);
		} else {
			a = limit(w, a + d * (1 - t) / n); b = limit(w, (wanted - a * (1 - t)) / t);
			if (t < 1) a = nearest(w, a, function (x) { return x * (1 - t) + b * t; }, wanted, 1 - t);
		}
	}
	if (b !== second[name] && b !== undefined) changeB(name, b);
	if (a !== own(name)) set(name, a);
	shown[name] = wanted; draw();
}
function nearest(w, x, sum, wanted, weight) {   /* the other sound helps only where the first one is at its end */
	var miss = wanted - sum(x);
	return Math.abs(miss) < 0.5 ? x : limit(w, x + miss / weight);
}
var later = null, slotOf = null;
function changeB(name, value) {
	var i;
	if (!slotOf) { slotOf = {}; for (i = 0; i < controls.length; i++) slotOf[controls[i]] = slots[i]; }
	second[name] = value;
	if (slotOf[name] && slotOf[name][0] >= 0 && (fxMoves || !isFx[name])) { outlet(1, ["morphkit", slotOf[name][0], value + slotOf[name][1]]); outlet(1, "morphon", 1); }
	if (!later) later = new Task(keepB, this);
	later.cancel(); later.schedule(400);
}
function keepB() {   /* a changed B is a sound of its own: it goes into the Live Set */
	var i, list = [];
	if (!second) return;
	for (i = 0; i < controls.length; i++) list.push(second[controls[i]]);
	storedB = list; idB = ""; customB = list; keepCustoms(); outlet(3, storedB);
	if (kitB !== kits.length + 1) { kitB = kits.length + 1; outlet(0, "kitb", kitB); }
	markAll();
}
function arrange() {   /* every copy goes where its original is, so only the original pages need to be edited */
	host.apply(function (o) {
		var m = o.varname && !/^M_/.test(o.varname) ? host.getnamed("M_" + o.varname) : null, r, q;
		if (!m) return true;
		try {
			r = o.getboxattr("presentation_rect"); q = m.getboxattr("presentation_rect");
			if (r[0] + /*ASIDE*/ !== q[0] || r[1] !== q[1] || r[2] !== q[2] || r[3] !== q[3]) m.setboxattr("presentation_rect", r[0] + /*ASIDE*/, r[1], r[2], r[3]);
		} catch (e) {}
		return true;
	});
}

/* ---- kit files of the LXR: 8 characters for the name, then one byte for each parameter */
var menu = /*MENU*/;
var filters = /*FILTERS*/;   /* of each voice: filter type, filter drive, drive, volume, send to the effect, mix of the snare, transient wave, transient volume */
var wetName = /*WET*/;
var rows = /*ROWS*/;      /* control, kind, parameter, offset, lowest, highest, start value, is a list */
var targets = /*TARGETS*/; /* target number in the file: voice (-1 = own), target number here */
var files = [];
function readKit(path) {
	var f = new File(path, "read"), b, part;
	if (!f.isopen) return null;
	b = [];
	while (b.length < 263 && (part = f.readbytes(Math.min(64, 263 - b.length))) && part.length) b = b.concat(Array.prototype.slice.call(part));
	f.close();
	return b.length > 100 ? b : null;
}
function values(path) {
	var b = readKit(path), i, r, raw, v, t, all = {}, f, m, k, d, q;
	if (!b) { post("Dimorph: cannot read " + path + "\n"); return null; }
	raw = function (p) { return b[8 + p] || 0; };   /* files of old firmware are shorter: missing values are 0 */
	for (i = 0; i < rows.length; i++) {
		r = rows[i]; v = r[6];
		if (r[1] === "p") { v = raw(r[2]) - r[3]; if (r[7] && v > r[5]) v = 0; }   /* a list entry we do not have (own samples): first entry, like the LXR */
		else if (r[1] === "out") v = raw(r[2]) === 6 ? 1 : 0;
		else if (r[1] === "fx") { if (raw(/*FXTYPE*/) === r[2]) v = raw(r[3]); }
		else if (r[1] !== "fix") {
			t = targets[raw(r[2])] || [-1, 0];
			v = r[1] === "lv" ? (t[0] < 0 ? r[3] : t[0]) : r[1] === "vt" && t[0] >= 0 && t[0] !== r[3] ? 0 : t[1];
		}
		all[r[0]] = Math.max(r[4], Math.min(r[5], v));
	}
	/* The LXR gets quieter with a filter whose drive is low, Dimorph does not. Less drive and volume after it give the original sound. */
	for (i = 0; i < filters.length; i++) {
		f = filters[i]; d = all[f[1]] / 127; m = 1 / (0.4 + 6 * d * d);
		if (all[f[0]] === 7 || m <= 1) continue;
		if (i > 2) {   /* the transient, and the tone of the snare, do not go through the filter; the drive comes after the volume */
			q = 1 / m;
			if (i === 3) { k = all[f[5]] / 127; d = k >= 1 ? 1 : k / (1 - k) / m; d = d >= 1 && k >= 1 ? 1 : d / (1 + d); q = k >= 1 ? 1 / m : (1 - k) / (1 - d); all[f[5]] = Math.round(127 * d); }
			if (all[f[6]] > 0 && all[f[7]] / q > 127) q *= Math.sqrt(all[f[7]] / q / 127);   /* no more room for the transient: meet half way */
			all[f[3]] = Math.min(127, Math.round(all[f[3]] * q));
			if (all[f[6]] > 0) all[f[7]] = Math.min(127, Math.round(all[f[7]] / q));   /* wave 0 is no sound but a bend of the pitch */
			continue;
		}
		k = shapeOf(all[f[2]]); q = k / m; q = 127 * (q / (2 + q) + 0.0078125); all[f[2]] = Math.max(0, Math.min(127, Math.round(q)));
		all[f[3]] = Math.round(all[f[3]] * (1 + k) / (m * (1 + shapeOf(all[f[2]]))));
	}
	return all;
}
/* ---- own kits as files for the LXR-02: 8 letters and the values of all parameters, the other way round than values() */
var START = /*INITKIT*/, asksExport = false;
function toFile(list, name) {
	var all = {}, b = [], raw = START.slice(0), i, j, r, v, f, m, d, k, q, own, voiceOf = {};
	for (i = 0; i < controls.length; i++) all[controls[i]] = list[i];
	/* the LXR gets quieter with a filter whose drive is low: more drive and volume after it. If there is no room for that, more drive in the filter */
	for (i = 0; i < filters.length; i++) {
		f = filters[i]; if (all[f[0]] === 7) continue;
		for (;; all[f[1]]++) {
			d = all[f[1]] / 127; m = 1 / (0.4 + 6 * d * d); if (m <= 1) break;
			if (i > 2) {
				q = m; k = all[f[5]];
				if (i === 3 && k < 127) { d = k / 127; k = d / (1 - d) * m; k = k / (1 + k); q = (1 - d) / (1 - k); k = Math.round(127 * k); }
				if (Math.round(all[f[3]] * q) > 127) continue;
				if (i === 3) all[f[5]] = k;
				all[f[3]] = Math.round(all[f[3]] * q); if (all[f[6]] > 0) all[f[7]] = Math.round(all[f[7]] / q);
			} else {
				d = shapeOf(all[f[2]]); k = Math.min(shapeOf(127), Math.max(0, d * m)); k = 127 * (k / (2 + k) + 0.0078125);
				k = Math.max(all[f[2]], Math.min(127, Math.round(k))); q = m * (1 + d) / (1 + shapeOf(k));
				if (Math.round(all[f[3]] * q) > 127) continue;
				all[f[3]] = Math.round(all[f[3]] * q); all[f[2]] = k;
			}
			break;
		}
	}
	for (i = 0; i < rows.length; i++) {
		r = rows[i]; v = all[r[0]]; if (v === undefined) v = r[6];
		if (r[1] === "p") raw[r[2]] = Math.max(0, Math.min(127, v + r[3]));
		else if (r[1] === "out") raw[r[2]] = v ? 6 : 0;
		else if (r[1] === "fx") { if (all[/*FXNAME*/] === r[2]) raw[r[3]] = v; }
		else if (r[1] === "lv") voiceOf[r[2]] = v;
	}
	for (i = 0; i < rows.length; i++) {
		r = rows[i]; if (r[1] !== "lt" && r[1] !== "vt") continue;
		v = all[r[0]]; own = r[1] === "lt" ? voiceOf[r[2]] : r[3]; k = 0;
		for (j = 1; j < targets.length && v > 0 && !k; j++) if (targets[j][1] === v && (targets[j][0] === own || targets[j][0] < 0)) k = j;
		raw[r[2]] = k; if (r[1] === "lt") raw[r[2] - 6] = own + 1;   /* the voice that the LFO goes to, 1 to 6 */
	}
	name = (name.replace(/[^ -~]/g, "") + "        ").slice(0, 8); if (/^ *$/.test(name)) name = "Dimorph ";
	for (i = 0; i < 8; i++) b.push(name.charCodeAt(i));
	return b.concat(raw);
}
function writeBytes(path, b) {
	var f = new File(path, "write", "TEXT"), i, c;
	if (!f.isopen) return false;
	f.eof = 0; f.position = 0;
	for (i = 0; i < b.length; i += 64) f.writebytes(b.slice(i, i + 64));
	f.close(); c = readKit(path); return !!c && c.join() === b.join();
}
/* the LXR finds a kit by the number at the start of the file, 00 to 63. Files that are there stay; a kit that is already there is not written again */
function exportKits(path) {
	var f = new Folder(path), names = [], used = {}, there = {}, i, b, n = 0, at, m, count = 0, left = 0;
	while (!f.end && n++ < 5000) { if (/^\d\d-.*\.snd$/i.test(f.filename)) names.push(f.filename); f.next(); }
	f.close();
	for (i = 0; i < names.length; i++) { used[Number(names[i].slice(0, 2))] = 1; b = readKit(path + "/" + names[i]); if (b) there[b.join()] = 1; }
	readUser(); at = 0; n = 0;
	for (i = 0; i < user.kits.length; i++) {
		b = toFile(user.kits[i].v, user.kits[i].n); if (there[b.join()]) { n++; continue; }
		while (used[at]) at++;
		if (at > 63) { left++; continue; }
		m = String.fromCharCode.apply(null, b.slice(0, 5)).toUpperCase().replace(/[^A-Z0-9!#$%&()@^_`{}~-]/g, "_");
		if (!writeBytes(path + "/" + (at < 10 ? "0" : "") + at + "-" + m + ".SND", b)) { say("Could not write in this folder"); return; }
		used[at] = 1; there[b.join()] = 1; count++;
	}
	say(count + (count === 1 ? " kit" : " kits") + " written for the LXR-02" + (n ? ", " + n + " already there" : "") + (left ? ", no free number for " + left : ""));
}
function shapeOf(drive) { var s = drive / 127 - 0.0078125; return 2 * s / (1 - s); }
function scan(path, depth) {
	var f = new Folder(path), sub = [], n = 0, i;
	while (!f.end && n++ < 5000) {
		if (f.filetype === "fold") sub.push(f.filename);
		else if (/\.snd$/i.test(f.filename) && f.filename.charAt(0) !== ".") files.push(path + "/" + f.filename);
		f.next();
	}
	f.close();
	if (depth > 0) for (i = 0; i < sub.length; i++) if (sub[i] && sub[i].charAt(0) !== ".") scan(path + "/" + sub[i], depth - 1);
}
/* own kits and sounds that were stored in another folder; answers how many are new: kits, negative if only sounds, 0 if there is no such file */
function takeIn(path) {
	var names = [FILE].concat(BEFORE), i, j, k, t, d, l, map = {}, more = { kits: [], sounds: [] }, kind, all, one, n, same;
	for (i = 0; i < names.length && !t; i++) t = readText(path + "/" + names[i]);
	if (!t) return 0;
	try { d = JSON.parse(t); if (!d.kits || !d.sounds) return 0; } catch (e) { return 0; }
	readUser(); if (broken || path === userFrom) return 0;
	for (j = 0; j < d.controls.length; j++) map[d.controls[j]] = j;
	for (k = 0; k < d.kits.length; k++) { l = []; for (j = 0; j < controls.length; j++) l.push(map[controls[j]] === undefined ? initial[j] : d.kits[k].v[map[controls[j]]]); more.kits.push({ n: d.kits[k].n, v: l }); }
	more.sounds = d.sounds; n = { kits: 0, sounds: 0 };
	for (kind in more) for (k = 0; k < more[kind].length; k++) {
		one = more[kind][k]; all = user[kind]; same = false; t = one.n; j = 2;
		for (i = 0; i < all.length; i++) if (all[i].n === t && all[i].g === one.g) {
			if (JSON.stringify(all[i].v) === JSON.stringify(one.v)) { same = true; break; }
			t = one.n + " " + j++; i = -1;   /* another sound of this name: look again with a number */
		}
		if (!same) { one.n = t; all.push(one); n[kind]++; }
	}
	if ((n.kits || n.sounds) && !writeUser()) { readUser(); return 0; }
	return n.kits ? n.kits + n.sounds : -n.sounds;
}
function folder(path) {
	if (asksExport) { asksExport = false; exportKits(String(path).replace(/\/+$/, "")); return; }
	if (asksUser) { asksUser = false; byHand = true; userDir = String(path).replace(/\/+$/, ""); outlet(5, "userdir", userDir); save(waiting); return; }
	var found, i, b, name, key, seen = {}, taken = {}, mine = takeIn(String(path).replace(/\/+$/, ""));
	files = [];
	scan(String(path).replace(/\/+$/, ""), 4);
	files.sort(); found = files; files = []; added = [];
	for (i = 0; i < found.length && files.length < 1000; i++) {
		b = readKit(found[i]);
		if (!b) continue;
		name = String.fromCharCode.apply(null, b.slice(0, 8)).replace(/[^ -~]/g, "").replace(/ +$/, "");
		if (name === "" || name === "Initkit" || name === "Empty") continue;
		key = "k" + b.join(); if (seen[key]) continue; seen[key] = 1;   /* the same kit in two folders */
		key = "n" + name; taken[key] = (taken[key] || 0) + 1; if (taken[key] > 1) name += " " + taken[key];
		files.push(found[i]); added.push(name + " [imported]");
	}
	if (mine && !files.length) { tabNow = mine > 0 ? 1 : 3; showList(); say("Your own: " + Math.abs(mine) + " added"); return; }
	tabNow = 0; showList(); say(files.length + " kits found");
	post("Dimorph: " + files.length + " kits found\n");
}
