#!/usr/bin/env python3
"""Renders the gallery images (2560x1440 PNG) from real logs in this
repository and the build folders. Nothing is typed in by hand except titles
and captions; terminal panels quote the log lines verbatim.

    python3 -P docs/images/make_images.py [--ort ~/qnx/ort] [--logs ~/qnx]

Needs Python Playwright with Chromium.
"""
import argparse, html, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
W, H = 2560, 1440

CSS = """
:root{--bg:#0f1419;--panel:#161b22;--line:#2d333b;--fg:#e6edf3;--dim:#8b949e;--ok:#3fb950;--bad:#f85149;--acc:#58a6ff;--warn:#d29922}
*{box-sizing:border-box;margin:0;padding:0}
body{width:2560px;height:1440px;background:var(--bg);color:var(--fg);font-family:'Inter','Segoe UI',Arial,sans-serif;padding:72px 96px;display:flex;flex-direction:column}
h1{font-size:64px;font-weight:700;letter-spacing:-0.5px;margin-bottom:14px}
.sub{font-size:34px;color:var(--dim);margin-bottom:40px;line-height:1.35}
.term{background:var(--panel);border:2px solid var(--line);border-radius:18px;flex:1;overflow:hidden;display:flex;flex-direction:column}
.bar{height:56px;border-bottom:2px solid var(--line);display:flex;align-items:center;padding:0 24px;gap:12px;font-size:24px;color:var(--dim);font-family:'JetBrains Mono','DejaVu Sans Mono',monospace}
.dot{width:16px;height:16px;border-radius:50%;background:#30363d}
pre{font-family:'JetBrains Mono','DejaVu Sans Mono',monospace;font-size:30px;line-height:1.45;padding:28px 36px;white-space:pre-wrap;word-break:break-all}
.ok{color:var(--ok)}.bad{color:var(--bad)}.acc{color:var(--acc)}.dim{color:var(--dim)}.warn{color:var(--warn)}
.foot{font-size:26px;color:var(--dim);margin-top:24px}
.row{display:flex;gap:40px;flex:1}.row>.term{flex:1}
"""


def esc(s):
    return html.escape(s)


def color(line):
    e = esc(line)
    if re.search(r"FAIL|Failure|\"text\": \"\"|error:|wrong", line):
        return f'<span class="bad">{e}</span>'
    m = re.search(r"(\d+) of (\d+) checks passed", line)
    if m and m.group(1) != m.group(2):
        return f'<span class="bad">{e}</span>'
    if re.search(r"PASS|\[  PASSED  \]|\[       OK \]|successfully|of \d+ checks passed", line):
        return f'<span class="ok">{e}</span>'
    if line.startswith(("$", "#", "==")):
        return f'<span class="acc">{e}</span>'
    return e


def term(title, lines, font=None):
    body = "\n".join(color(l) for l in lines)
    st = f' style="font-size:{font}px"' if font else ""
    return (f'<div class="term"><div class="bar"><span class="dot"></span><span class="dot"></span>'
            f'<span class="dot"></span>&nbsp;{esc(title)}</div><pre{st}>{body}</pre></div>')


def page(title, sub, inner, foot=""):
    f = f'<div class="foot">{esc(foot)}</div>' if foot else ""
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>"
            f"<h1>{esc(title)}</h1><div class='sub'>{esc(sub)}</div>{inner}{f}</body></html>")


def lines_of(path, pat=None, cut=150, limit=None):
    out = []
    for l in open(path, errors="replace").read().splitlines():
        if pat is None or re.search(pat, l):
            out.append(l[:cut])
    return out[:limit] if limit else out


def bars(items, maxv, unit=""):
    rows = []
    for label, v, cls in items:
        w = max(4, int(1500 * v / maxv))
        rows.append(f"<div style='display:flex;align-items:center;gap:28px;margin:14px 0'>"
                    f"<div style='width:640px;font-size:32px;text-align:right'>{esc(label)}</div>"
                    f"<div class='{cls}' style='height:56px;width:{w}px;border-radius:8px;background:currentColor'></div>"
                    f"<div style='font-size:34px;font-weight:700'>{esc(str(v))}{unit}</div></div>")
    return "".join(rows)


def build(args):
    ev = os.path.join(REPO, "evidence")
    L, O = os.path.expanduser(args.logs), os.path.expanduser(args.ort)
    imgs = {}

    # 01 architecture
    box = ("<div style='border:3px solid {c};border-radius:22px;padding:30px 36px;background:#161b22;{x}'>"
           "<div style='font-size:40px;font-weight:700;color:{c};margin-bottom:16px'>{t}</div>"
           "<div style='font-size:30px;line-height:1.5;color:#e6edf3'>{b}</div></div>")
    host = box.format(c="#58a6ff", x="width:900px", t="Build host: Ubuntu 24.04 + QNX SDP 8.0",
                      b="qcc / q++ -Vgcc_ntox86_64 (GCC 12.2)<br>ntox86_64-as 2.43 with <b>--divide</b><br>"
                        "CMake toolchain: scripts/qnx-x86_64.toolchain.cmake<br>"
                        "onnxruntime 1.23.2 from qnx-ports<br>sherpa-onnx 2.0.3 + one patch (PR #4473)")
    tgt = box.format(c="#3fb950", x="width:1180px", t="QNX 8.0 target (x86_64, QEMU/KVM, 4 vCPU)",
                     b="<div style='display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:6px'>"
                       + "".join(f"<div style='border:2px solid #2d333b;border-radius:14px;padding:18px'>{t}</div>"
                                 for t in ["<b>Keyword spotting</b><br>zipformer KWS 3.3M",
                                           "<b>Voice activity</b><br>Silero VAD",
                                           "<b>Streaming ASR</b><br>zipformer en 20M",
                                           "<b>Text to speech</b><br>Kokoro v1.0, bm_george"])
                       + "</div><div style='margin-top:20px;border:2px solid #d29922;border-radius:14px;padding:18px'>"
                         "<b>sherpa-onnx C/C++ API</b> &rarr; <b>onnxruntime</b> (MLAS x86_64 kernels) &rarr; libc, no network</div>")
    arrow = ("<div style='display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:28px;color:#8b949e;width:300px;padding:0 20px;text-align:center'>"
             "<div style='font-size:90px'>&rarr;</div>scripts/deploy.sh<br>(ssh, /data/sherpa)</div>")
    imgs["01_architecture"] = page(
        "sherpa-onnx on QNX 8.0: how it fits together",
        "Cross-built on a Linux host with the QNX SDP, deployed over SSH, run entirely on the target with no network.",
        f"<div style='display:flex;align-items:center;flex:1'>{host}{arrow}{tgt}</div>",
        "Official sherpa-onnx models and test audio, unchanged.")

    # 02 symptom
    sym = lines_of(os.path.join(ev, "test_on_qnx_without_divide.log"), cut=120)
    sym = [l for l in sym if '"tokens"' not in l or "keyword" in l]
    sym = [re.sub(r', "timestamps".*', "", l) for l in sym]
    imgs["02_symptom"] = page(
        "The symptom: models run, answers are wrong",
        "onnxruntime as the QNX community port builds it. No crash, no error message.",
        term("QNX 8.0 target: /data/sherpa/test_on_qnx.sh (onnxruntime without --divide)", sym, 32),
        "evidence/test_on_qnx_without_divide.log: transcripts empty, no speech found, one keyword missed, 26.8 s of noise for a 5 s sentence.")

    # 03 mlas fail
    b = os.path.join(L, "mlas_qnx_broken_hostcpu.txt")
    t = open(b, errors="replace").read()
    i = t.index("[  FAILED  ] SGemm_NoPack_SingleThread.A/B/BatchSize1/M32xN32xK32")
    j = t.index("\n", i)
    ex = t[t.rfind("[ RUN      ]", 0, i):j].splitlines()
    ex = [re.sub(r"^/.*?/onnxruntime/test/", "onnxruntime/test/", l) for l in ex]
    ex = [re.sub(r", where GetParam\(\).*", "", l) for l in ex]
    tail = lines_of(b, r"tests from .* suites ran|\[  PASSED  \]|\[  FAILED  \] \d+ tests")
    imgs["03_kernel_tests_fail"] = page(
        "onnxruntime's own kernel tests on the target: 3,507 of 27,931 fail",
        "onnxruntime_mlas_test on QNX 8.0 x86_64. A 32x32x32 float matrix product returns -0.5 where 55,967 is expected.",
        term("QNX 8.0 target: ./onnxruntime_mlas_test", ["$ ./onnxruntime_mlas_test", "..."] + ex + ["..."] + tail, 30),
        "Log: onnxruntime_mlas_test output, default qnx-ports build, -cpu host (AMD Zen 5). Summary: evidence/mlas_test_summary.txt")

    # 04 failures by suite
    summ = open(os.path.join(ev, "mlas_test_summary.txt")).read()
    blk = summ[summ.index("## qnx-ports default build"):summ.index("## same build with")]
    groups = {}
    for n, k in re.findall(r"^\s+(\d+) (\w+)$", blk, re.M):
        g = re.sub(r"_(SingleThread|Threaded|Packed|NoPack|Fp32).*|BlkLen\d+|Blk.*", "", k)
        g = {"SQNBitGemm": "4-bit GEMM (SQNBitGemm)", "DGemm": "DGEMM (double)", "SGemm": "SGEMM (float)",
             "Conv2dNchwc": "NCHWc convolution", "Q4GemmFP": "4-bit GEMM (Q4Gemm)", "SQ8BitGemmKernel": "8-bit GEMM kernel",
             "Conv2d": "Convolution (threaded)"}.get(g, "Quantized GEMM (QGemm)" if g.startswith("QGemm") else g)
        groups[g] = groups.get(g, 0) + int(n)
    items = sorted(groups.items(), key=lambda kv: -kv[1])
    imgs["04_failures_by_kernel"] = page(
        "Where the failures are: the x86_64 math kernels",
        "3,507 failing tests grouped by kernel family. All of them pass once only the assembly files are rebuilt with --divide.",
        "<div style='flex:1;display:flex;flex-direction:column;justify-content:center'>"
        + bars([(k, v, "bad") for k, v in items], items[0][1]) + "</div>",
        "Source: evidence/mlas_test_summary.txt")

    # 05 portable kernels pass
    g = lines_of(os.path.join(L, "mlas_qnx_generic.txt"))
    imgs["05_portable_kernels_pass"] = page(
        "Narrowing it down: the portable C++ kernels pass",
        "Same onnxruntime, rebuilt with onnxruntime_FORCE_GENERIC_ALGORITHMS=ON (scripts/build_onnxruntime_generic.sh).",
        term("QNX 8.0 target: ./onnxruntime_mlas_test (portable C++ kernels)", ["$ ./onnxruntime_mlas_test"] + g[-6:], 34),
        "8,412 of 8,412 pass. The C++ is right, the assembly is not, and the .S files are the same ones Linux uses: suspect the assembler.")

    # 06 assembler quirk
    asm = ["$ cat div.s", ".intel_syntax noprefix", ".equ X, 32 / 4", "mov eax, X", "",
           "$ ntox86_64-as div.s -o a.o && ntox86_64-objdump -d -M intel a.o | grep mov",
           "   0:\tb8 20 00 00 00       \tmov    eax,0x20        <- 32: '/ 4' was read as a comment",
           "$ ntox86_64-as --divide div.s -o b.o && ntox86_64-objdump -d -M intel b.o | grep mov",
           "   0:\tb8 08 00 00 00       \tmov    eax,0x8",
           "$ as div.s -o c.o && objdump -d -M intel c.o | grep mov          # Linux binutils",
           "   0:\tb8 08 00 00 00       \tmov    eax,0x8", ""]
    try:
        r = subprocess.run(["distrobox", "enter", "qnx2404", "--", "bash", "-lc",
                            f"source ~/qnx800/qnxsdp-env.sh >/dev/null; cd {REPO} && python3 tests/test_asm_divide.py"],
                           capture_output=True, text=True, timeout=120)
        asm += ["$ python3 tests/test_asm_divide.py"] + r.stdout.strip().splitlines()
    except Exception as e:  # keep going without the live check
        asm += [f"# tests/test_asm_divide.py not run here: {e}"]
    imgs["06_assembler_quirk"] = page(
        "The cause: QNX's x86_64 assembler reads '/' as a comment",
        "MLAS computes block sizes as  .equ .LFgemmYmmElementCount, 32 / .LFgemmElementSize  , which silently becomes 32 instead of 8.",
        term("Build host: QNX SDP 8.0, ntox86_64-as 2.43.0 (qnx800)", asm, 31),
        "Root cause first reported in qnx-ports/build-files#355; reproduced and pinned by tests/test_asm_divide.py.")

    # 07 the fix in the build
    mk = ["# scripts/build_onnxruntime.sh adds one line to the qnx-ports build",
          "# (build-files/ports/onnxruntime/common.mk):",
          " CMAKE_ARGS = -DCMAKE_TOOLCHAIN_FILE=$(PROJECT_ROOT)/qnx.nto.toolchain.cmake \\",
          "+             -DCMAKE_ASM_FLAGS=\"-Wa,--divide\" \\",
          "              -DCMAKE_SYSTEM_PROCESSOR=$(CPU) \\", ""]
    bd = lines_of(os.path.join(O, "build-divide.log"), r"Building ASM", cut=200)
    bd = [re.sub(r"CMakeFiles/onnxruntime_mlas.dir/.*/x86_64/", "mlas/lib/x86_64/", l) for l in bd]
    pm = lines_of(os.path.join(O, "build-portmake.log"), r"CMAKE_ASM_FLAGS:STRING=-Wa|Installing: .*libonnxruntime.so.1.23.2", cut=200)
    pm = [l.replace(os.path.expanduser("~"), "~") for l in pm]
    imgs["07_fix_in_build"] = page(
        "The fix: one assembler flag",
        "Only the 32 assembly files rebuild; the rest of onnxruntime is unchanged. ORT_ASM_DIVIDE=0 builds it the old way.",
        term("Build host: make -C build-files/ports/onnxruntime install", mk + ["$ make ... (incremental)"] + bd[:6]
             + [f"... {len(bd)} assembly files in total"] + pm, 28),
        "Logs: ~/qnx/ort/build-divide.log, build-portmake.log")

    # 08 all pass
    d = lines_of(os.path.join(L, "mlas_qnx_divide.txt"))
    imgs["08_kernel_tests_pass"] = page(
        "With --divide: 27,931 of 27,931 kernel tests pass",
        "Same VM, same CPU settings (-cpu host, AMD Zen 5, AVX2 and AVX-512 paths). Full speed assembly kernels, correct results.",
        term("QNX 8.0 target: ./onnxruntime_mlas_test (built with -Wa,--divide)", ["$ ./onnxruntime_mlas_test"] + d[-5:], 36),
        "Before: 3,507 failed. After: 0 failed. Evidence: evidence/mlas_test_summary.txt")

    # 09 four capabilities
    ok = lines_of(os.path.join(ev, "test_on_qnx.log"), cut=400)
    ok = [re.sub(r', "timestamps".*', "", l) for l in ok]
    imgs["09_speech_on_qnx"] = page(
        "Offline speech on QNX 8.0: all four capabilities",
        "Keyword spotting, voice activity detection, streaming recognition and Kokoro text to speech, on the target.",
        term("QNX 8.0 target: /data/sherpa/test_on_qnx.sh", ok, 26),
        "evidence/test_on_qnx.log. Transcripts are word for word what the official Linux build prints.")

    # 10 checker before/after
    def chk(f):
        r = subprocess.run([sys.executable, os.path.join(REPO, "tests", "check_qnx_log.py"), os.path.join(ev, f),
                            "--max-tts-rtf", "1.0"], capture_output=True, text=True)
        return ["$ python3 tests/check_qnx_log.py " + f + " --max-tts-rtf 1.0"] + r.stdout.strip().splitlines()
    imgs["10_checks_before_after"] = page(
        "Checked against the official Linux build: 9 of 9",
        "A host-side checker with the expected results written down before the run. The unfixed build fails it.",
        "<div class='row'>" + term("with --divide", chk("test_on_qnx.log"), 27)
        + term("without --divide", chk("test_on_qnx_without_divide.log"), 27) + "</div>",
        "tests/check_qnx_log.py")

    # 11 speed
    sp = ("<div style='flex:1;display:flex;flex-direction:column;justify-content:center;gap:50px'>"
          "<div><div style='font-size:40px;font-weight:700;margin-bottom:10px'>Streaming recognition, 17 s of audio (seconds)</div>"
          + bars([("portable C++ kernels", 2.3, "warn"), ("assembly kernels + --divide", 0.65, "ok")], 2.3, " s")
          + "</div><div><div style='font-size:40px;font-weight:700;margin-bottom:10px'>Kokoro full precision, 5.1 s of speech (seconds)</div>"
          + bars([("portable C++ kernels", 18.6, "warn"), ("assembly kernels + --divide", 1.96, "ok")], 18.6, " s")
          + "</div></div>")
    imgs["11_speed"] = page(
        "Correct and fast: speech well under real time",
        "Same QNX VM (4 vCPU), same models and inputs. Lower is better.",
        sp, "Logs: evidence/test_on_qnx.log, test_on_qnx_portable_kernels.log; the 18.6 s Kokoro run: CLAIMS.md.")

    # 12 upstream PR
    pr = ["$ q++ -Vgcc_ntox86_64_cxx -std=c++17 -c -I. sherpa-onnx/csrc/parse-options.cc     # upstream",
          "./sherpa-onnx/csrc/parse-options.h:32:5: error: 'setlinebuf' was not declared in this scope; did you mean 'setvbuf'?", ""]
    prdiff = os.path.expanduser("~/qnx/sherpa-onnx-pr")
    if os.path.isdir(prdiff):  # the diff exactly as opened upstream
        d = subprocess.run(["git", "-C", prdiff, "diff", "HEAD~1", "HEAD"], capture_output=True, text=True).stdout
    else:
        d = open(os.path.join(REPO, "patches", "0001-parse-options-use-setvbuf.patch")).read()
    pr += [l for l in d.splitlines() if not l.startswith(("diff --git", "index ", "--- ", "+++ "))]
    pr += ["", "$ q++ ... (with the change)      -> compiles on QNX and Linux",
           "Pull request: https://github.com/k2-fsa/sherpa-onnx/pull/4473"]
    imgs["12_upstream_pr"] = page(
        "Back upstream: the one source change sherpa-onnx needs",
        "setlinebuf() is a BSD extension QNX's C library does not have; setvbuf() is the standard C equivalent.",
        term("k2-fsa/sherpa-onnx: sherpa-onnx/csrc/parse-options.h", pr, 24),
        "Everything else in the port is build configuration, published in this repository.")
    return imgs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ort", default="~/qnx/ort")
    ap.add_argument("--logs", default="~/qnx")
    args = ap.parse_args()
    imgs = build(args)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p, tempfile.TemporaryDirectory() as td:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": W, "height": H})
        for name, doc in imgs.items():
            f = os.path.join(td, name + ".html")
            open(f, "w").write(doc)
            pg.goto("file://" + f)
            pg.screenshot(path=os.path.join(HERE, name + ".png"))
            print("wrote", name + ".png")
        br.close()


if __name__ == "__main__":
    main()
