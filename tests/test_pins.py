#!/usr/bin/env python3
"""Checks that every download the scripts make is pinned: the upstream revisions are full
40-character commit IDs, and every model in scripts/fetch_models.sh has a SHA-256 line.
No network needed. Run: python3 tests/test_pins.py"""
import pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
fails = 0


def check(ok, what):
    global fails
    print(("PASS" if ok else "FAIL") + ": " + what)
    fails += not ok


build_sherpa = (root / "scripts/build_sherpa.sh").read_text()
build_ort = (root / "scripts/build_onnxruntime.sh").read_text()
fetch = (root / "scripts/fetch_models.sh").read_text()
sums = (root / "scripts/SHA256SUMS").read_text().splitlines()

for name, text in [("sherpa-onnx", build_sherpa), ("qnx-ports build-files", build_ort), ("onnxruntime", build_ort)]:
    pass
check(bool(re.search(r"^REV=[0-9a-f]{40}\b", build_sherpa, re.M)), "sherpa-onnx is pinned to a full commit ID")
check(bool(re.search(r"^BF_REV=[0-9a-f]{40}\b", build_ort, re.M)), "qnx-ports build-files is pinned to a full commit ID")
check(bool(re.search(r"^ORT_REV=[0-9a-f]{40}\b", build_ort, re.M)), "onnxruntime is pinned to a full commit ID")

models = re.findall(r"\$R/[\w/-]+/([\w.-]+)", fetch)
check(len(models) >= 4, f"fetch_models.sh lists its downloads ({len(models)} found)")
for m in models:
    check(any(line.split()[-1] == m for line in sums if len(line.split()) == 2), f"checksum pinned for {m}")
check(all(re.fullmatch(r"[0-9a-f]{64}\s+\S+", line) for line in sums if line.strip()), "every SHA256SUMS line is a 64-hex digest")

print(f"{'all' if not fails else 'not all'} pin checks passed")
sys.exit(1 if fails else 0)
