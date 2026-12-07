# sherpa-onnx for QNX 8.0

**Offline speech AI on QNX 8.0: keyword spotting, voice activity detection, streaming speech recognition and text to speech, from [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), running on the target with no network.**

sherpa-onnx (k2-fsa, Apache-2.0) is a widely used toolkit for on-device speech. It runs on Linux, Android, iOS, Windows and many embedded boards, but not on QNX. This repository ports it to QNX 8.0 x86_64, on top of onnxruntime from the [QNX community ports](https://github.com/qnx-ports), and documents a bug we found on the way: **onnxruntime's x86_64 assembly kernels give wrong results on QNX 8.0**.

## Results on QNX 8.0 (QEMU/KVM, 4 vCPU, x86_64)

| Capability | Model (sherpa-onnx release) | Result on QNX |
|---|---|---|
| Keyword spotting | zipformer KWS 3.3M, int8 | 3 of 3 test keywords found ("LIGHT UP", "LOVELY CHILD", "FOREVER") |
| Voice activity detection | Silero VAD | speech found at 0.33 to 16.70 s of the test file, speech-only WAV written |
| Streaming speech recognition | zipformer en 20M, int8 | test file 0: "AFTER EARLY NIGHTFALL THE YELLOW LAMPS WOULD LIGHT UP HERE AND THERE THE SQUALID QUARTER OF THE BROFFALS", identical to the official Linux build; 0.14 to 0.18 real-time factor |
| Text to speech | Kokoro multi-lang v1.0, voice bm_george | natural speech (int8 model: 3.2 s of speech in 7.0 s, real-time factor 2.2; see "Speed" below) |

Log: [`evidence/test_on_qnx_generic.log`](evidence/test_on_qnx_generic.log).
Audio, "Speech synthesis is running on Q N X eight, on the target itself.", Kokoro v1.0 full precision, voice bm_george: [rendered on QNX](evidence/kokoro_bm_george_on_qnx.wav) (5.1 s of speech in 18.6 s) and [by the official Linux build](evidence/kokoro_bm_george_linux_reference.wav) for comparison; a listener could not tell them apart.

## The onnxruntime bug on QNX x86_64

With onnxruntime 1.23.2 as built by qnx-ports (branch `qnx-v1.23.2`), speech recognition returned empty text and Kokoro produced a full-scale square wave, while the official Linux build of the same sherpa-onnx version gave correct output for the same models. onnxruntime's own kernel tests, run on the QNX target, show why:

| onnxruntime build | `onnxruntime_mlas_test` on QNX 8.0 x86_64 |
|---|---|
| qnx-ports default (MLAS x86_64 assembly kernels) | **2,381 of 24,064 fail**: SGEMM, DGEMM, quantized GEMM (QGemm, SQNBitGemm) and NCHWc convolution, even at 9x9x9 |
| `onnxruntime_FORCE_GENERIC_ALGORITHMS=ON` (portable C++ kernels) | **8,412 of 8,412 pass** |

Summary: [`evidence/mlas_test_summary.txt`](evidence/mlas_test_summary.txt), symptoms: [`evidence/broken_kernels_symptoms.txt`](evidence/broken_kernels_symptoms.txt). It is not AVX-512: the same failures occur with AVX-512 hidden from the VM. The assembly is the same as on Linux (its macros only special-case Apple), so the cause lies elsewhere; the qnx-ports build was tested on aarch64 (Raspberry Pi 4). Until it is fixed, `scripts/build_onnxruntime_generic.sh` builds onnxruntime with the generic kernels, which is what the results above use.

## What the port needed

| Problem | Fix |
|---|---|
| onnxruntime MLAS x86_64 kernels wrong on QNX | build with `onnxruntime_FORCE_GENERIC_ALGORITHMS=ON` (`scripts/build_onnxruntime_generic.sh`) |
| CMake's QNX platform has no `WHOLE_ARCHIVE` link feature (used by sherpa-onnx's Kaldi dependencies) | define it in `scripts/qnx-x86_64.toolchain.cmake` (QNX links with GNU ld, as on Linux) |
| `setlinebuf()` is BSD-only and missing on QNX | `patches/0001-parse-options-use-setvbuf.patch`: standard C `setvbuf(stderr, nullptr, _IOLBF, 0)` |
| QNX has no `libpthread` (threads are in libc), but simple-sentencepiece links `pthread` | an empty `libpthread.a` on the link path (`scripts/build_sherpa.sh`) |
| The SDP's make 4.4 passes a `fifo:` jobserver that Ubuntu 24.04's gmake 4.3 cannot read (host tools inside the onnxruntime dependencies) | a `gmake` wrapper that drops it (`scripts/build_onnxruntime.sh`) |
| onnxruntime's dependency build needs a host C++ compiler, git and patch in the SDP container | `apt install g++ git patch` |
| The qnx-ports builds install into the SDP (`$QNX_TARGET/.../usr/local`) even when a staging folder is set | noted; `docs/sdp_installed_files.txt` lists every file installed, for clean removal |

## Speed

The generic kernels are correct but slower: Kokoro runs at about 2.2x real time on 4 vCPUs (0.6 with the faulty assembly kernels, whose output is wrong). Recognition and keyword spotting stay well under real time. Fixing the assembly kernels on QNX would restore the speed; that is the next step, and the reason we are reporting the bug.

## Reproduce

Host: Ubuntu 24.04 with KVM; the QNX SDP 8.0 in a distrobox (`qnx2404`) with `g++ git patch cmake ninja`; a QNX 8.0 x86_64 image from `mkqnximage --type=qemu` with SSH.

```
source ~/qnx800/qnxsdp-env.sh
scripts/build_onnxruntime.sh             # qnx-ports onnxruntime 1.23.2 and its dependencies
scripts/build_onnxruntime_generic.sh     # the same with generic kernels (the one that works)
scripts/build_sherpa.sh                  # sherpa-onnx, patched, against that onnxruntime
scripts/fetch_models.sh                  # official sherpa-onnx models
scripts/deploy.sh                        # to the target, /data/sherpa
# on the target:
/data/sherpa/test_on_qnx.sh              # the four capabilities, with the generic onnxruntime
/data/sherpa/test_on_qnx.sh /data/sherpa/lib    # the same with the assembly-kernel build: wrong results
```

A step-by-step tutorial: [docs/codelab.md](docs/codelab.md).

## Related

[CoDriver RT](https://github.com/codewarriorGeek/codriver-rt), an offline voice co-pilot for trucks on QNX 8.0, runs its speech on whisper.cpp (Parakeet) and Phonon. This port came from the same work: it gives QNX developers a broader, maintained speech toolkit (wake words, VAD, many recognition and voice models) behind one C/C++ API.

## Licence

This repository's scripts, patch and documents: Apache-2.0 ([LICENSE](LICENSE)). sherpa-onnx: Apache-2.0. onnxruntime: MIT. Models: see each model's licence in its sherpa-onnx release (Kokoro: Apache-2.0; Silero VAD: MIT; the zipformer models: Apache-2.0).
