# Claims and how to reproduce them

Every number this repository states, with the command that reproduces it. A claim that is not here is not made.
Target: QNX 8.0 (SDP 8.0, Build 141) x86_64 in QEMU/KVM (`-cpu host`, AMD Zen 5 host, 4 vCPU, 6 GB), built with the SDP's `qcc`/`q++` and the qnx-ports onnxruntime 1.23.2 (`qnx-v1.23.2`). sherpa-onnx 2.0.3.

## Measured

| Claim | Result | Reproduce | Evidence |
|---|---|---|---|
| onnxruntime's kernel tests fail on QNX x86_64 as qnx-ports builds it | 3,507 of 27,931 fail (SGEMM, DGEMM, quantized and 4-bit GEMM, NCHWc convolution) | `ORT_ASM_DIVIDE=0 scripts/build_onnxruntime.sh`, then `onnxruntime_mlas_test` on the target | `evidence/mlas_test_summary.txt` |
| The cause is the QNX assembler reading `/` as a comment | `32 / 4` assembles as 32 without `--divide`, 8 with it (Linux `as`: 8) | `python3 tests/test_asm_divide.py` (2 of 2) | console output |
| With `-Wa,--divide` the kernels are correct | 27,931 of 27,931 pass | `scripts/build_onnxruntime.sh`, then `onnxruntime_mlas_test` on the target | `evidence/mlas_test_summary.txt` |
| Portable C++ kernels are also correct | 8,412 of 8,412 pass | `scripts/build_onnxruntime_generic.sh`, then `onnxruntime_mlas_test` | same file |
| The four sherpa-onnx capabilities work on QNX | 9 of 9 checks against the official Linux build's output: 3 of 3 keywords, VAD segment 0.326 to 16.704 s, 2 of 2 transcripts word for word, Kokoro speech of plausible length at real-time factor 0.38 | `/data/sherpa/test_on_qnx.sh > run.log` on the target, `python3 tests/test_qnx_log.py run.log --max-tts-rtf 1.0` | `evidence/test_on_qnx.log` |
| Without the fix, applications are silently wrong | 4 of 9 checks: both transcripts empty, no speech found by VAD, 1 keyword missed, Kokoro writes 26.8 s of noise | same, with the unfixed library | `evidence/test_on_qnx_without_divide.log` |
| Kokoro output is the intended sentence | transcribed back by a separate recogniser (Whisper) on the host: "Speech synthesis is running on QNX8, on the target itself." | copy `/tmp/kokoro_qnx.wav` to the host and transcribe | `evidence/kokoro_bm_george_on_qnx.wav` |
| Speed with the fix vs portable kernels (same VM) | recognition, 17 s file: 0.65 s vs 2.3 s; Kokoro full precision, 5.1 s of speech: 1.96 s vs 18.6 s | the two target runs above | `evidence/test_on_qnx.log`, `evidence/test_on_qnx_portable_kernels.log` (int8 Kokoro) and the README |
| The source change builds where upstream does not | upstream `parse-options.h` fails on QNX (`'setlinebuf' was not declared`); with the patch it compiles on QNX and Linux | `q++ -Vgcc_ntox86_64_cxx -std=c++17 -c -I. sherpa-onnx/csrc/parse-options.cc` in a sherpa-onnx checkout | [k2-fsa/sherpa-onnx#4473](https://github.com/k2-fsa/sherpa-onnx/pull/4473) |
| Recognition is repeatable on QNX | 20 of 20 runs of streaming recognition gave identical text on the target; real-time factor 0.043 to 0.054 | `/data/sherpa/determinism_on_qnx.sh 20` on the target (script: `scripts/determinism_on_qnx.sh`) | `evidence/determinism_on_qnx.log` |

Single runs unless stated; speeds vary by a few percent between runs.

## What is real and what is simulated

- **Real:** QNX 8.0 itself, running in QEMU with KVM on an x86_64 PC; the official sherpa-onnx models and test audio, unchanged; onnxruntime's own test suite.
- **Not done:** no physical QNX board (no Raspberry Pi or automotive SoC run); aarch64 not built here (another developer reports aarch64 is not affected by the assembler issue, see qnx-ports/build-files#355).
