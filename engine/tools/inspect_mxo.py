#!/usr/bin/env python3
"""Static checks of a cross-built Max external (no Mac needed): Mach-O type/arch/platform, linked dylibs,
exported symbols, and that every imported symbol is provided by libSystem (Zig's libSystem.tbd), the
MaxAudioAPI framework of the Max SDK, or the Max kernel (-U list of the SDK, resolved by Max at load).
Usage: tools/inspect_mxo.py <x~.mxo> <max-sdk-base>   (needs llvm-objdump-18 / llvm-nm-18)"""
import glob, json, os, re, subprocess, sys
mxo, sdk = sys.argv[1], sys.argv[2]; ARCH = "--arch=" + (sys.argv[3:] or ["arm64"])[0]
name = os.path.basename(mxo.rstrip("/"))[:-4]
exe = os.path.join(mxo, "Contents/MacOS", name)
run = lambda *a: subprocess.run(a, capture_output=True, text=True, check=True).stdout
hdr = run("llvm-objdump-18", "--macho", ARCH, "--private-headers", exe)
filetype = "MH_BUNDLE" if re.search(r"\bBUNDLE\b", hdr) else "?"
plat = re.search(r"cmd LC_BUILD_VERSION.*?platform (\S+).*?minos (\S+)", hdr, re.S)
dylibs = [l.strip().split(" (")[0] for l in run("llvm-objdump-18", "--macho", ARCH, "--dylibs-used", exe).splitlines()[1:]]
exports = [l.split()[-1] for l in run("llvm-nm-18", "-g", "--defined-only", ARCH, exe).splitlines() if l.strip()]
imports = sorted({l.split()[-1] for l in run("llvm-nm-18", "-u", ARCH, exe).splitlines() if l.strip()})
zig = json.loads(run(sys.executable, "-m", "ziglang", "env"))["lib_dir"]
sysyms = set(re.findall(r"(_[A-Za-z0-9_$.]+|dyld_stub_binder)", open(f"{zig}/libc/darwin/libSystem.tbd").read()))
maxsyms = set(re.findall(r"-Wl,-U,(_[A-Za-z0-9_]+)", open(f"{sdk}/script/max-linker-flags.txt").read()))
fw = f"{sdk}/c74support/msp-includes/MaxAudioAPI.framework/Versions/A/MaxAudioAPI"
mas = {l.split()[-1] for l in run("llvm-nm-18", "-g", "--defined-only", ARCH, fw).splitlines() if l.strip()}
groups = {"libSystem": [], "MaxAudioAPI": [], "Max kernel (-U)": [], "UNRESOLVED": []}
for s in imports:
    g = "libSystem" if s in sysyms else "MaxAudioAPI" if s in mas else "Max kernel (-U)" if s in maxsyms else "UNRESOLVED"
    groups[g].append(s)
allowed = {"/usr/lib/libSystem.B.dylib", "@executable_path/../Frameworks/MaxAudioAPI.framework/Versions/A/MaxAudioAPI"}
linux = [d for d in dylibs if re.search(r"\.so(\.|$)|linux|ld-linux", d)]
ok = filetype == "MH_BUNDLE" and exports == ["_ext_main"] and not groups["UNRESOLVED"] and set(dylibs) <= allowed and not linux
print(f"file type      {filetype}, {ARCH[7:]}, platform {plat.group(1) if plat else '?'} {plat.group(2) if plat else ''}")
print("dylibs         " + "\n               ".join(dylibs))
print(f"exports        {' '.join(exports)}")
for g, v in groups.items():
    print(f"imports {g:<17} {len(v):>4}  {' '.join(v) if g != 'libSystem' else ''}")
print(f"JIT-related    {' '.join(s for s in imports if s in ('_mmap', '_mprotect', '_pthread_jit_write_protect_np', '_sys_icache_invalidate'))}")
print("RESULT:", "OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
