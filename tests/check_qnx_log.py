#!/usr/bin/env python3
"""Checks a log from the target script against results written down before
the run (the official Linux build's output for the same models and files).

    /data/sherpa/test_on_qnx.sh > run.log        (on the QNX target)
    python3 tests/check_qnx_log.py run.log [--max-tts-rtf 1.0]

Exits 0 when every check passes. A wrong-kernel onnxruntime fails it: the
recogniser returns empty text, which is how the bug in the README showed up.
"""
import argparse, re, sys

KEYWORDS = ["LIGHT UP", "LOVELY CHILD", "FOREVER"]
ASR = [
    "AFTER EARLY NIGHTFALL THE YELLOW LAMPS WOULD LIGHT UP HERE AND THERE THE SQUALID QUARTER OF THE BROFFALS",
    "AS A DIRECT CONSEQUENCE OF THE SIN WHICH MAN THUS PUNISHED HAD GIVEN HER A LOVELY CHILD WHOSE PLACE WAS ON "
    "THAT SAME DISHONORED BOSOM TO CONNECT HER PARENT FOR EVER WITH THE RACE AND DESCENT OF MORTALS AND TO BE "
    "FINALLY A BLESSED SOUL IN HEAVEN",
]
VAD = (0.326, 16.704)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--max-tts-rtf", type=float, default=None,
                    help="also require Kokoro to run at or below this real-time factor")
    a = ap.parse_args()
    log = open(a.log, encoding="utf-8", errors="replace").read()

    checks = []
    found = re.findall(r'"keyword": "([^"]+)"', log)
    for k in KEYWORDS:
        checks.append((f"keyword spotted: {k}", k in found))
    m = re.search(r"^([\d.]+) -- ([\d.]+)$", log, re.M)
    checks.append((f"VAD speech segment {VAD[0]} -- {VAD[1]} s",
                   bool(m) and abs(float(m.group(1)) - VAD[0]) < 0.05 and abs(float(m.group(2)) - VAD[1]) < 0.05))
    texts = re.findall(r'\{ "text": "([^"]*)"', log)
    for i, want in enumerate(ASR):
        checks.append((f"ASR test_wavs/{i}.wav word for word", i < len(texts) and texts[i] == want))
    tts = re.search(r"Real-time factor \(RTF\): ([\d.]+)/([\d.]+) = ([\d.]+)", log)
    checks.append(("Kokoro wrote speech", bool(tts) and "successfully" in log))
    # the 11-word test sentence is about 5 s; broken kernels produced 27 s of noise
    checks.append(("Kokoro speech length plausible (2 to 10 s)", bool(tts) and 2.0 <= float(tts.group(2)) <= 10.0))
    if a.max_tts_rtf is not None:
        checks.append((f"Kokoro real-time factor <= {a.max_tts_rtf}",
                       bool(tts) and float(tts.group(3)) <= a.max_tts_rtf))

    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}: {name}")
    n = sum(ok for _, ok in checks)
    print(f"{n} of {len(checks)} checks passed")
    return 0 if n == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
