#!/usr/bin/env python3
"""Independent check of an (ad-hoc) Mach-O code signature: recomputes every code-page hash and the
special-slot hashes (Info.plist, CodeResources) and compares them with the CodeDirectory.
Usage: tools/check_codesig.py path/to/<name>~.mxo"""
import hashlib, plistlib, struct, sys, os
mxo = sys.argv[1]
exe = os.path.join(mxo, "Contents/MacOS", os.path.basename(mxo.rstrip("/"))[:-4])
d = open(exe, "rb").read(); cpu = 0x01000007 if sys.argv[2:] == ["x86_64"] else 0x0100000C   # second argument: arm64 (default) or x86_64
if d[:4] == b"\xca\xfe\xba\xbe":   # universal file: take the part for this processor
    parts = [struct.unpack_from(">IIIII", d, 8 + 20 * i) for i in range(struct.unpack_from(">I", d, 4)[0])]
    o, n = next((p[2], p[3]) for p in parts if p[0] == cpu); d = d[o:o + n]
magic, cputype, _, filetype, ncmds, _, _, _ = struct.unpack_from("<IiiIIIII", d, 0)
assert magic == 0xFEEDFACF and cputype == cpu, "wrong processor"
print("filetype", {6: "MH_DYLIB", 8: "MH_BUNDLE"}.get(filetype, filetype))
off = 32; sig = None
for _ in range(ncmds):
    cmd, size = struct.unpack_from("<II", d, off)
    if cmd == 0x1D: sig = struct.unpack_from("<II", d, off + 8)
    off += size
assert sig, "no LC_CODE_SIGNATURE"
so, ss = sig; blob = d[so:so + ss]
m, ln, cnt = struct.unpack_from(">III", blob, 0); assert m == 0xFADE0CC0
ok = True
for i in range(cnt):
    typ, bo = struct.unpack_from(">II", blob, 12 + 8 * i)
    if struct.unpack_from(">I", blob, bo)[0] != 0xFADE0C02: continue
    cd = blob[bo:]
    (_, _, ver, flags, hashOff, identOff, nSpecial, nCode, codeLimit, hashSize, hashType, _, pageSize) = struct.unpack_from(">IIIIIIIIIBBBB", cd, 0)
    ident = cd[identOff:cd.index(b"\0", identOff)].decode()
    print(f"CodeDirectory slot {typ}: id={ident} flags=0x{flags:x} (adhoc={bool(flags & 2)}) pages={nCode} hash={hashType} limit={codeLimit}")
    H = hashlib.sha256 if hashType == 2 else hashlib.sha1
    ps = 1 << pageSize; bad = 0
    for p in range(nCode):
        page = d[p * ps:min((p + 1) * ps, codeLimit)]
        if H(page).digest()[:hashSize] != cd[hashOff + p * hashSize:hashOff + (p + 1) * hashSize]: bad += 1
    print(f"  code pages: {nCode - bad}/{nCode} hashes correct"); ok &= bad == 0
    for slot, path in ((1, "Contents/Info.plist"), (3, "Contents/_CodeSignature/CodeResources")):
        if slot <= nSpecial:
            want = cd[hashOff - slot * hashSize:hashOff - (slot - 1) * hashSize]
            got = H(open(os.path.join(mxo, path), "rb").read()).digest()[:hashSize]
            print(f"  special slot {slot} ({path}): {'OK' if want == got else 'MISMATCH'}"); ok &= want == got
# sealed resources: every file under Contents/ (except the executable and the signature itself)
# must be listed in CodeResources (files2) with a matching SHA-256
cr = os.path.join(mxo, "Contents/_CodeSignature/CodeResources")
if os.path.exists(cr):
    files2 = plistlib.load(open(cr, "rb")).get("files2", {})
    contents = os.path.join(mxo, "Contents")
    seen = bad = missing = 0
    for root, _, names in os.walk(contents):
        for n in names:
            full = os.path.join(root, n)
            rel = os.path.relpath(full, contents)
            if rel.startswith("_CodeSignature") or rel.startswith("MacOS/") or rel in ("Info.plist", "PkgInfo"):  # Apple rules2: PkgInfo omitted
                continue
            e = files2.get(rel)
            if e is None:
                missing += 1; print("  not sealed:", rel); continue
            if isinstance(e, dict) and "symlink" in e:
                continue
            want = e.get("hash2") if isinstance(e, dict) else None
            got = hashlib.sha256(open(full, "rb").read()).digest()
            seen += 1
            if want != got:
                bad += 1; print("  hash mismatch:", rel)
    print(f"  sealed resources: {seen - bad}/{seen} SHA-256 correct, {missing} unsealed, {len(files2)} entries in CodeResources")
    ok &= bad == 0 and missing == 0
print("RESULT:", "OK" if ok else "FAILED"); sys.exit(0 if ok else 1)
