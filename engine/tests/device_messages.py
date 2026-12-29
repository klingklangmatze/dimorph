"""Follows every control of the packed device, also inside the bpatcher, to the engine and prints the messages.
usage: device_messages.py <Dimorph.amxd>    SPDX-License-Identifier: GPL-3.0-only"""
import json, struct, sys
d = open(sys.argv[1], "rb").read()[32:]
patch = json.loads(d[16:d.index(b"\n}\0", 16) + 2])["patcher"]
def ports(p, cls):  # the way Max numbers them: from left to right, whatever "index" says
    return [b["id"] for b in sorted((b["box"] for b in p["boxes"] if b["box"]["maxclass"] == cls), key=lambda b: b["patching_rect"][0])]
def walk(p, prefix, sinks):
    box = {b["box"]["id"]: b["box"] for b in p["boxes"]}; nxt = {}
    for l in p["lines"]:
        a, b = l["patchline"]["source"][0], l["patchline"]["destination"][0]
        assert a in box and b in box; nxt.setdefault(a, []).append(b)
    ends = [i for i, b in box.items() if b.get("text") in sinks or i in sinks]
    for i, b in box.items():
        if b["maxclass"] == "bpatcher":
            goes = lambda n: {box[l["patchline"]["destination"][0]].get("text") for l in p["lines"] if l["patchline"]["source"] == [i, n]}
            comes = lambda n: {box[l["patchline"]["source"][0]].get("text") for l in p["lines"] if l["patchline"]["destination"] == [i, n]}
            out, inn = ports(b["patcher"], "outlet"), ports(b["patcher"], "inlet"); inner = {x["box"]["id"]: x["box"] for x in b["patcher"]["boxes"]}
            into = lambda q: {inner[l["patchline"]["source"][0]].get("text", "").split()[0] for l in b["patcher"]["lines"] if l["patchline"]["destination"][0] == q}
            outof = lambda q: {inner[l["patchline"]["destination"][0]].get("text", "").split()[0] for l in b["patcher"]["lines"] if l["patchline"]["source"][0] == q}
            assert goes(0) == {"dimorph2~", "route map solo mute hit"} and into(out[0]) == {"prepend", "js"}, ("outlet 1 must carry the controls to the engine", goes(0), into(out[0]))
            assert goes(1) == {"route fader kitb tint clap open namea nameb hues guard"} and into(out[1]) == {"js"}, ("outlet 2 must go from the script to the menu", goes(1), into(out[1]))
            assert len(comes(0)) == 1 and next(iter(comes(0))).startswith("expr") and outof(inn[0]) == {"prepend"} and "prepend amount" in comes(1) and outof(inn[1]) == {"js"}, "inlets"
            walk(b["patcher"], i + "::", [out[0]])
        if not b.get("parameter_enable") or "TWX_" in b.get("varname", ""): continue
        v = b["saved_attribute_attributes"]["valueof"]; assert patch["parameters"][prefix + i][0] == v["parameter_longname"]
        for q in nxt[i]:
            t = box[q].get("text", "")
            if t.startswith("prepend ") and set(ends) & set(nxt.get(q, [])):
                print(t[8:], v["parameter_initial"][0], "#", v["parameter_longname"], v.get("parameter_mmin", 0), v.get("parameter_mmax"))
walk(patch, "", ["dimorph2~"])
