# sherpa-onnx for QNX 8.0

**Offline speech AI on QNX 8.0: keyword spotting, voice activity detection, streaming speech recognition and text to speech, from [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), running on the target with no network.**

sherpa-onnx (k2-fsa, Apache-2.0) is a widely used toolkit for on-device speech. It runs on Linux, Android, iOS, Windows and many embedded boards, but not on QNX. This repository ports it to QNX 8.0 x86_64, on top of onnxruntime from the [QNX community ports](https://github.com/qnx-ports). On the way we hit a silent wrong-results bug in onnxruntime's x86_64 kernels on QNX; with the fix below, **all 27,931 of onnxruntime's kernel tests pass on QNX 8.0** and speech runs well under real time.

Video (under 3 minutes): https://youtu.be/po-Iihfy2LA

Step-by-step tutorial: [docs/codelab.md](docs/codelab.md). **Upstream: both fixes are merged.** The one source change sherpa-onnx needed, [k2-fsa/sherpa-onnx#4473](https://github.com/k2-fsa/sherpa-onnx/pull/4473), was merged on 11 December 2026. The onnxruntime assembler fix was merged into the QNX community ports the same day ([qnx-ports/build-files#372](https://github.com/qnx-ports/build-files/pull/372), by the developer who reported [#355](https://github.com/qnx-ports/build-files/issues/355)); our full-suite results are in that issue, and the maintainer who merged the fix thanked us for the broader analysis.

## Results on QNX 8.0 (QEMU/KVM, 4 vCPU, x86_64)

| Capability | Model (sherpa-onnx release) | Result on QNX |
|---|---|---|
| Keyword spotting | zipformer KWS 3.3M, int8 | 3 of 3 test keywords found ("LIGHT UP", "LOVELY CHILD", "FOREVER") |
| Voice activity detection | Silero VAD | speech found at 0.33 to 16.70 s of the test file, speech-only WAV written |
| Streaming speech recognition | zipformer en 20M, int8 | 2 of 2 test files word for word the same as the official Linux build; real-time factor 0.04 to 0.06 (17 s of audio in 0.65 s) |
| Text to speech | Kokoro multi-lang v1.0 (full precision), voice bm_george | 5.1 s of speech in 1.96 s (real-time factor 0.38); transcribed back word for word |

Log: [`evidence/test_on_qnx.log`](evidence/test_on_qnx.log), checked by `tests/test_qnx_log.py` (9 of 9; the unfixed build scores 4 of 9). Audio, "Speech synthesis is running on Q N X eight, on the target itself.": [rendered on QNX](evidence/kokoro_bm_george_on_qnx.wav) and [by the official Linux build](evidence/kokoro_bm_george_linux_reference.wav) for comparison.

## The onnxruntime bug on QNX x86_64, and its fix

With onnxruntime 1.23.2 as built by qnx-ports (branch `qnx-v1.23.2`), speech recognition returned empty text and Kokoro produced a full-scale square wave, while the official Linux build of the same sherpa-onnx version gave correct output for the same models. onnxruntime's own kernel tests, run on the QNX target, showed where:

| onnxruntime build | `onnxruntime_mlas_test` on QNX 8.0 x86_64 (`-cpu host`, AMD Zen 5) |
|---|---|
| qnx-ports default | **3,507 of 27,931 fail**: SGEMM, DGEMM, quantized and 4-bit GEMM, NCHWc convolution, even at 9x9x9 |
| `onnxruntime_FORCE_GENERIC_ALGORITHMS=ON` (portable C++ kernels, our first workaround) | 8,412 of 8,412 pass (fewer tests: the x86 kernels are not built), but 4 to 10 times slower |
| qnx-ports default **plus `-Wa,--divide`** | **27,931 of 27,931 pass**, full speed |

**Cause** (first reported by another developer in [qnx-ports/build-files#355](https://github.com/qnx-ports/build-files/issues/355), on Intel): QNX's x86_64 GNU assembler treats `/` as a comment character unless it is given `--divide`. MLAS computes its block sizes as `.equ .LFgemmYmmElementCount, 32 / .LFgemmElementSize`, which silently assembles as 32 instead of 8. A three-line check with our SDP (`tests/test_asm_divide.py`):

```
ntox86_64-as            div.s   ->  mov eax,0x20   (32: wrong)
ntox86_64-as --divide   div.s   ->  mov eax,0x8
as (Linux binutils)     div.s   ->  mov eax,0x8
```

**Fix:** `scripts/build_onnxruntime.sh` adds `-DCMAKE_ASM_FLAGS="-Wa,--divide"` to the qnx-ports onnxruntime build. We confirmed it on AMD Zen 5 with onnxruntime's full kernel test suite (SGEMM, DGEMM, quantized GEMM, 4-bit GEMM, NCHWc convolution, AVX2 and AVX-512 paths), and end to end with sherpa-onnx. Summary: [`evidence/mlas_test_summary.txt`](evidence/mlas_test_summary.txt).

## What the port needed

| Problem | Fix |
|---|---|
| onnxruntime's MLAS x86_64 kernels return wrong numbers on QNX (assembler `/` quirk) | `-Wa,--divide` in the onnxruntime build (`scripts/build_onnxruntime.sh`); the portable-kernel build (`scripts/build_onnxruntime_generic.sh`) stays as a cross-check |
| CMake's QNX platform has no `WHOLE_ARCHIVE` link feature (used by sherpa-onnx's Kaldi dependencies) | define it in `scripts/qnx-x86_64.toolchain.cmake` (QNX links with GNU ld, as on Linux) |
| `setlinebuf()` is BSD-only and missing on QNX | `patches/0001-parse-options-use-setvbuf.patch`: standard C `setvbuf(stderr, nullptr, _IOLBF, 0)`; merged upstream as [k2-fsa/sherpa-onnx#4473](https://github.com/k2-fsa/sherpa-onnx/pull/4473) (11 Dec 2026) |
| QNX has no `libpthread` (threads are in libc), but simple-sentencepiece links `pthread` | an empty `libpthread.a` on the link path (`scripts/build_sherpa.sh`) |
| The SDP's make 4.4 passes a `fifo:` jobserver that Ubuntu 24.04's gmake 4.3 cannot read (host tools inside the onnxruntime dependencies) | a `gmake` wrapper that drops it (`scripts/build_onnxruntime.sh`) |
| onnxruntime's dependency build needs a host C++ compiler, git and patch in the SDP container | `apt install g++ git patch` |
| The qnx-ports builds install into the SDP (`$QNX_TARGET/.../usr/local`) even when a staging folder is set | noted; `docs/sdp_installed_files.txt` lists every file installed, for clean removal |

## Speed

Same QNX VM, 4 vCPUs, same models and inputs:

| | Portable kernels | Fixed assembly kernels (`--divide`) |
|---|---|---|
| Streaming recognition, 17 s file | 2.3 s (real-time factor 0.14) | 0.65 s (0.039) |
| Kokoro full precision, 5.1 s of speech | 18.6 s (3.6) | 1.96 s (0.38) |

Kokoro is now fast enough for live replies on the target; with the portable kernels it was not.

## Gallery

Made from the real logs by `docs/images/make_images.py`.

**1.** How it fits together: cross-built on a Linux host with the QNX SDP, run on the QNX 8.0 target with no network.
![How it fits together: cross-built on a Linux host with the QNX SDP, run on the QNX 8.0 target with no network.](docs/images/01_architecture.png)

**2.** The symptom: with onnxruntime as the port ships it, transcripts come back empty and Kokoro writes 26.8 s of noise. No error.
![The symptom: with onnxruntime as the port ships it, transcripts come back empty and Kokoro writes 26.8 s of noise. No error.](docs/images/02_symptom.png)

**3.** onnxruntime's own kernel tests on the target: 3,507 of 27,931 fail; a 32x32x32 matrix product returns -0.5 instead of 55,967.
![onnxruntime's own kernel tests on the target: 3,507 of 27,931 fail; a 32x32x32 matrix product returns -0.5 instead of 55,967.](docs/images/03_kernel_tests_fail.png)

**4.** The failures by kernel family: the x86_64 math kernels.
![The failures by kernel family: the x86_64 math kernels.](docs/images/04_failures_by_kernel.png)

**5.** Narrowing it down: the portable C++ kernels pass 8,412 of 8,412, so suspect the assembly.
![Narrowing it down: the portable C++ kernels pass 8,412 of 8,412, so suspect the assembly.](docs/images/05_portable_kernels_pass.png)

**6.** The cause: QNX's x86_64 assembler reads '/' as a comment unless given --divide (first reported in qnx-ports/build-files#355).
![The cause: QNX's x86_64 assembler reads '/' as a comment unless given --divide (first reported in qnx-ports/build-files#355).](docs/images/06_assembler_quirk.png)

**7.** The fix: one assembler flag in the onnxruntime build; only the 32 assembly files rebuild.
![The fix: one assembler flag in the onnxruntime build; only the 32 assembly files rebuild.](docs/images/07_fix_in_build.png)

**8.** With --divide: 27,931 of 27,931 kernel tests pass on QNX.
![With --divide: 27,931 of 27,931 kernel tests pass on QNX.](docs/images/08_kernel_tests_pass.png)

**9.** All four speech capabilities on QNX 8.0, transcripts word for word as on Linux.
![All four speech capabilities on QNX 8.0, transcripts word for word as on Linux.](docs/images/09_speech_on_qnx.png)

**10.** Checked against the official Linux build: 9 of 9 with the fix, 4 of 9 without.
![Checked against the official Linux build: 9 of 9 with the fix, 4 of 9 without.](docs/images/10_checks_before_after.png)

**11.** Correct and fast: recognition 0.65 s for 17 s of audio, Kokoro 1.96 s for 5.1 s of speech.
![Correct and fast: recognition 0.65 s for 17 s of audio, Kokoro 1.96 s for 5.1 s of speech.](docs/images/11_speed.png)

**12.** Back upstream: the one source change sherpa-onnx needs (PR #4473).
![Back upstream: the one source change sherpa-onnx needs (PR #4473).](docs/images/12_upstream_pr.png)

## For judges

| What to check | Where |
|---|---|
| It runs on QNX 8.0 | `evidence/test_on_qnx.log` (`uname`: QNX 8.0.0 x86_64), reproduced with the commands below |
| Every number and the command behind it | [CLAIMS.md](CLAIMS.md) |
| The bug, its cause and the fix, tested | the section above, `tests/test_asm_divide.py`, `evidence/mlas_test_summary.txt` |
| Contribution back | [k2-fsa/sherpa-onnx#4473](https://github.com/k2-fsa/sherpa-onnx/pull/4473) merged 11 Dec 2026; full-suite results in [qnx-ports/build-files#355](https://github.com/qnx-ports/build-files/issues/355), whose fix [#372](https://github.com/qnx-ports/build-files/pull/372) was merged the same day |
| Learn to do it yourself | [docs/codelab.md](docs/codelab.md) |

**What is real and what is simulated:** everything runs on QNX 8.0 itself, in QEMU with KVM on an x86_64 PC; there is no physical QNX board. The models and test audio are the official sherpa-onnx releases, unchanged. Nothing is simulated or mocked; the only host-side steps are building, copying files and listening to the WAV files.

## Reproduce

Host: Ubuntu 24.04 with KVM; the QNX SDP 8.0 in a distrobox (`qnx2404`) with `g++ git patch cmake ninja`; a QNX 8.0 x86_64 image from `mkqnximage --type=qemu` with SSH.

```
source ~/qnx800/qnxsdp-env.sh
scripts/build_onnxruntime.sh             # qnx-ports onnxruntime 1.23.2 and its dependencies, with -Wa,--divide
scripts/build_onnxruntime_generic.sh     # optional: portable-kernel build, as a cross-check
scripts/build_sherpa.sh                  # sherpa-onnx, patched, against that onnxruntime
scripts/fetch_models.sh                  # official sherpa-onnx models
scripts/deploy.sh                        # to the target, /data/sherpa
python3 tests/test_asm_divide.py         # the assembler quirk and its fix (2 checks)
# on the target:
/data/sherpa/test_on_qnx.sh > run.log                            # the four capabilities
/data/sherpa/test_on_qnx.sh /data/sherpa/lib-generic > slow.log  # the same with portable kernels
# on the host:
python3 tests/test_qnx_log.py run.log --max-tts-rtf 1.0          # 9 of 9
```

## Related

[CoDriver RT](https://github.com/codewarriorGeek/codriver-rt), an offline voice co-pilot for trucks on QNX 8.0, runs its speech on whisper.cpp (Parakeet) and Phonon. This port came from the same work: it gives QNX developers a broader, maintained speech toolkit (wake words, VAD, many recognition and voice models) behind one C/C++ API.

## Licence

This repository's scripts, patch and documents: Apache-2.0 ([LICENSE](LICENSE)). sherpa-onnx: Apache-2.0. onnxruntime: MIT. Models: see each model's licence in its sherpa-onnx release (Kokoro: Apache-2.0; Silero VAD: MIT; the zipformer models: Apache-2.0). The Kokoro package also contains espeak-ng data (GPL-3.0), which `scripts/deploy.sh` copies to the target unchanged. The test audio in the zipformer packages comes from LibriSpeech (CC BY 4.0); the keyword-spotting model was trained on GigaSpeech, which has its own terms. None of these models or recordings are stored in this repository; `scripts/fetch_models.sh` downloads them from sherpa-onnx's releases.
