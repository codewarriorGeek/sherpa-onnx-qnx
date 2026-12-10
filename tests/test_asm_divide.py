#!/usr/bin/env python3
"""Checks the QNX 8.0 x86_64 assembler behaviour behind the onnxruntime bug.

QNX's GNU as treats '/' as a comment character unless it is given --divide,
so "32 / 4" assembles as 32. MLAS computes its kernel block sizes that way
(".equ .LFgemmYmmElementCount, 32 / .LFgemmElementSize"), which is why its
x86_64 kernels returned wrong numbers. Root cause first reported in
https://github.com/qnx-ports/build-files/issues/355.

Run inside the SDP environment (source qnxsdp-env.sh):
    python3 tests/test_asm_divide.py
Passes when the toolchain still has the quirk AND --divide fixes it. If a
future SDP drops the quirk, the first check fails and says so: the
-Wa,--divide flag in scripts/build_onnxruntime.sh is then harmless but no
longer needed.
"""
import os, re, shutil, subprocess, sys, tempfile

AS, OBJDUMP = "ntox86_64-as", "ntox86_64-objdump"
SRC = ".intel_syntax noprefix\n.equ X, 32 / 4\nmov eax, X\n"


def immediate(extra):
    with tempfile.TemporaryDirectory() as d:
        s, o = os.path.join(d, "div.s"), os.path.join(d, "div.o")
        open(s, "w").write(SRC)
        subprocess.run([AS, *extra, s, "-o", o], check=True, capture_output=True)
        dis = subprocess.run([OBJDUMP, "-d", "-M", "intel", o], check=True,
                             capture_output=True, text=True).stdout
    m = re.search(r"mov\s+eax,(0x[0-9a-f]+)", dis)
    return int(m.group(1), 16) if m else None


def main():
    if not shutil.which(AS):
        print(f"SKIP: {AS} not on PATH (source qnxsdp-env.sh first)")
        return 0
    fails = 0
    for name, extra, want in [("QNX as without --divide reads '32 / 4' as 32", [], 32),
                              ("QNX as with --divide computes 32 / 4 = 8", ["--divide"], 8)]:
        got = immediate(extra)
        ok = got == want
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}: {name} (got {got})")
    print(f"{2 - fails} of 2 checks passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
