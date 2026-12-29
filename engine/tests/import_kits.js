// Runs the kit import of the device on a real folder of .SND files with stand-ins for Max's File and Folder; prints JSON:
// the menu and, for every kit, all control values. With --export instead of a folder: every factory kit as bytes for the LXR-02.  node import_kits.js <folder>     SPDX-License-Identifier: GPL-3.0-only
const fs = require("fs"), vm = require("vm"), path = require("path"), root = path.join(__dirname, "../../");
const pages = JSON.parse(fs.readFileSync(root + "device/source/Dimorph.json")).patcher.boxes.map(b => b.box).find(b => b.maxclass === "bpatcher").patcher.boxes.map(b => b.box);
let now = {}, menu = []; const objs = {};
pages.forEach(b => { if (!b.parameter_enable || /TWX_/.test(b.varname)) return; const v = b.saved_attribute_attributes.valueof; objs[b.varname] = { getvalueof: () => (now[v.parameter_longname] !== undefined ? now[v.parameter_longname] : v.parameter_initial[0]), message: (m, x) => { if (!Number.isInteger(x) || x < (v.parameter_mmin || 0) || x > v.parameter_mmax) throw v.parameter_longname + " " + x; now[v.parameter_longname] = x; } }; });
class File { constructor(p) { this.isopen = fs.existsSync(p); if (this.isopen) this.d = [...fs.readFileSync(p)]; } readbytes(n) { return this.d.splice(0, n); } close() {} }
class Folder { constructor(p) { this.p = p; this.l = fs.readdirSync(p); this.i = 0; } get end() { return this.i >= this.l.length; } get filename() { return this.l[this.i]; } get filetype() { return fs.statSync(this.p + "/" + this.filename).isDirectory() ? "fold" : "????"; } next() { this.i++; } close() {} }
const ctx = { patcher: { apply() {}, getnamed: n => objs[n] || null }, post() {}, outlet() {}, Global: function () {}, arrayfromargs: x => Array.from(x), File, Folder };
vm.createContext(ctx); vm.runInContext(fs.readFileSync(root + "device/source/dimorph_presets.js", "utf8"), ctx);
const kits = vm.runInContext("kits.length", ctx);
if (process.argv[2] === "--export") { console.log(JSON.stringify(vm.runInContext("kits.map(function (k, i) { return toFile(k, menu[i]); })", ctx))); } else {
ctx.folder(process.argv[2] + "/"); const files = vm.runInContext("files", ctx);
console.log(JSON.stringify({ menu: vm.runInContext("added", ctx), kits: files.map((f, i) => { now = {}; ctx.preset(kits + 1 + i); return { file: f, values: now }; }) }));
}
