// Rolls the dice of the device many times and prints the kits before and after as JSON, for presets/check_dice.py.   SPDX-License-Identifier: GPL-3.0-only
const fs = require("fs"), vm = require("vm"), path = require("path"), root = path.join(__dirname, "../../"), o = {};
JSON.parse(fs.readFileSync(root + "device/source/Dimorph.json")).patcher.boxes.map(b => b.box).find(b => b.maxclass === "bpatcher").patcher.boxes.map(b => b.box).forEach(b => { if (b.varname) { const v = b.parameter_enable && b.saved_attribute_attributes.valueof; o[b.varname] = { varname: b.varname, maxclass: b.maxclass, v: v ? v.parameter_initial[0] : 0, getvalueof() { return this.v; }, message(m, x) { if (m === "int") this.v = x; } }; } });
let seed = 5; const M = Object.create(Math); M.random = () => (seed = (seed * 16807) % 2147483647) / 2147483647; for (const k of Object.getOwnPropertyNames(Math)) M[k] = M[k] || Math[k];
const ctx = { Math: M, Task: class { cancel() {} schedule() {} repeat() {} }, File: class { constructor() { this.isopen = false; } }, post() {}, patcher: { apply() {}, getnamed: n => o[n] || null }, outlet() {}, Global: function () {}, arrayfromargs: x => Array.from(x) }; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(root + "device/source/dimorph_presets.js", "utf8"), ctx); ctx.bang(); const out = [];
for (let n = 0; n < 150; n += 3) for (const s of [1, 2, 3]) { ctx.preset(n + 1); const a = ctx.ownAll(); ctx.roll(6, s); out.push([n, s, a, ctx.ownAll()]); }
console.log(JSON.stringify(out));
