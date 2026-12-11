author: sherpa-onnx-qnx contributors
summary: Build sherpa-onnx and onnxruntime for QNX 8.0, test them on the target, and run offline keyword spotting, voice activity detection, speech recognition and text to speech.
id: sherpa-onnx-qnx8
categories: qnx, ai, speech, porting
environments: Web
status: Published
feedback link: https://github.com/codewarriorGeek/sherpa-onnx-qnx/issues

# Offline speech AI on QNX 8.0 with sherpa-onnx

## Overview
Duration: 3:00

In this codelab you put a complete, offline speech stack on a QNX 8.0 target: a wake-word detector, a voice activity detector, a streaming speech recogniser and a natural-sounding voice. Nothing leaves the device.

You will use [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), an open-source speech toolkit, on top of [onnxruntime](https://onnxruntime.ai) from the QNX community ports.

### What you will learn

- How to cross-build a large CMake project for QNX 8.0 with a toolchain file
- How to fix the usual porting gaps: a missing CMake link feature, a BSD-only C function, a library QNX does not have
- How to find and ship the shared libraries a program needs on the target
- **Why you run a library's own tests on the target**: here they reveal that onnxruntime's x86_64 math kernels give wrong results on QNX, and lead you to a one-flag assembler fix
- How to run keyword spotting, VAD, speech recognition and text to speech on QNX

### What you need

- A Linux PC (Ubuntu 24.04) with KVM
- The QNX SDP 8.0 (free non-commercial licence from QNX Software Center)
- A QNX 8.0 x86_64 target: a QEMU image made with `mkqnximage`, with SSH, 4 vCPU, 6 GB RAM and about 2 GB free on `/data`
- About 2 hours, most of it compiling

## Set up the build host
Duration: 10:00

The SDP runs on Linux. We keep it in an Ubuntu 24.04 container (distrobox) so the build tools stay out of the host system. Note that distrobox shares your home folder with the container by default, so the build can read and write it (including `~/.ssh`); create the box with `--home ~/qnx-box` if you want it kept apart.

```bash
distrobox create -n qnx2404 -i ubuntu:24.04
distrobox enter qnx2404
sudo apt-get update
sudo apt-get install -y g++ git patch cmake ninja-build python3
source ~/qnx800/qnxsdp-env.sh
qcc -V            # lists the available targets, including gcc_ntox86_64
```

`g++` is needed even though we build for QNX: some dependencies first build a small **host** tool (for example protobuf's `protoc`) to generate code.

Get the scripts from this codelab's repository:

```bash
git clone https://github.com/codewarriorGeek/sherpa-onnx-qnx.git
cd sherpa-onnx-qnx
```

## Build onnxruntime from the QNX community ports
Duration: 45:00

sherpa-onnx runs its neural networks on onnxruntime. The [qnx-ports](https://github.com/qnx-ports/build-files) project already ports onnxruntime 1.23.2 and its eight dependencies (abseil, protobuf, re2, flatbuffers, eigen and others).

```bash
JOBS=6 scripts/build_onnxruntime.sh
```

The script clones `build-files` and the `qnx-v1.23.2` branch of onnxruntime, skips the aarch64 variants, and builds everything for x86_64.

Positive
: **Pitfall: two versions of make.** The SDP's `make` (4.4) shares its job slots with sub-builds through a `fifo:` jobserver. When a dependency builds a host tool, CMake calls Ubuntu's `gmake` (4.3), which cannot read that and stops with `invalid --jobserver-auth string`. The script puts a small `gmake` wrapper first on `PATH` that removes the fifo note. Have a look at it in `scripts/build_onnxruntime.sh`.

Negative
: **Pitfall: where things are installed.** The qnx-ports builds install into the SDP itself, under `$QNX_TARGET/x86_64/usr/local`, even if you set a staging folder. Nothing existing is overwritten, but keep a list: `docs/sdp_installed_files.txt` shows every file, so you can remove them later.

## Test onnxruntime on the target
Duration: 15:00

Before building anything on top of a ported library, run its own tests **on the target**. onnxruntime builds `onnxruntime_mlas_test`, the tests for MLAS, its math kernels.

```bash
B=~/qnx/ort/build-files/ports/onnxruntime/nto-x86_64-o/build
scp -P 2222 $B/onnxruntime_mlas_test root@127.0.0.1:/data/
# on the target, with onnxruntime's libraries on LD_LIBRARY_PATH:
/data/onnxruntime_mlas_test --gtest_brief=1
```

`scripts/build_onnxruntime.sh` already includes the fix explained below, so your run should end with `27931 tests` passed. To see why the fix is there, here is what the qnx-ports build prints as it comes (`ORT_ASM_DIVIDE=0 scripts/build_onnxruntime.sh`):

```
[==========] 27931 tests from 110 test suites ran.
[  PASSED  ] 24424 tests.
[  FAILED  ] 3507 tests, listed below:
```

3,507 tests fail, all in the **x86_64 math kernels that use hand-written assembly**: SGEMM, DGEMM, quantized GEMM and NCHWc convolution, even for a 9x9x9 matrix product. Models that rely on them produce garbage: a speech recogniser returns empty text, a voice turns into noise.

**Narrow it down.** MLAS can use portable C++ kernels instead of the assembly ones. `scripts/build_onnxruntime_generic.sh` rebuilds onnxruntime in a separate folder with `-Donnxruntime_FORCE_GENERIC_ALGORITHMS=ON`; with it every test passes (8,412 of 8,412). So the C++ is fine and the assembly is not. The `.S` files are the same ones Linux uses, so suspect the tool that turns them into machine code: the assembler.

**Find the cause.** MLAS computes its block sizes in assembler expressions such as `.equ .LFgemmYmmElementCount, 32 / .LFgemmElementSize`. Try a one-line version with the QNX assembler and with the Linux one:

```bash
printf '.intel_syntax noprefix\n.equ X, 32 / 4\nmov eax, X\n' > div.s
ntox86_64-as div.s -o a.o && ntox86_64-objdump -d -M intel a.o | grep mov    # mov eax,0x20
ntox86_64-as --divide div.s -o b.o && ntox86_64-objdump -d -M intel b.o | grep mov    # mov eax,0x8
```

QNX's x86_64 assembler treats `/` as the start of a comment unless it is given `--divide`, so `32 / 4` becomes 32. Every kernel then works on blocks of the wrong size. (This root cause was first reported in [qnx-ports/build-files#355](https://github.com/qnx-ports/build-files/issues/355); `tests/test_asm_divide.py` checks it.)

**Fix it.** `scripts/build_onnxruntime.sh` adds `-DCMAKE_ASM_FLAGS="-Wa,--divide"` to the qnx-ports onnxruntime build (when you switch it on in an existing build, only the assembly files are rebuilt). The tests then print:

```
[==========] 27931 tests from 110 test suites ran.
[  PASSED  ] 27931 tests.
```

Positive
: Run a ported library's own tests on the target before you build on it. Here they turned "the model does not work" into a one-line assembler fix, and kept the fast kernels.

## Cross-build sherpa-onnx
Duration: 20:00

```bash
scripts/build_sherpa.sh
```

The script clones sherpa-onnx at a tested revision, applies the QNX patch, and configures it with CMake and our toolchain file. Three porting fixes are worth understanding:

1. **CMake link feature.** sherpa-onnx's Kaldi dependencies link with `$<LINK_LIBRARY:WHOLE_ARCHIVE,...>`. CMake defines that feature for Linux but not for QNX, so configuring fails with `Feature 'WHOLE_ARCHIVE' ... is not supported`. QNX links with GNU ld, so `scripts/qnx-x86_64.toolchain.cmake` defines it the Linux way:

   ```cmake
   set(CMAKE_CXX_LINK_LIBRARY_USING_WHOLE_ARCHIVE
       "LINKER:--push-state,--whole-archive" "<LINK_ITEM>" "LINKER:--pop-state")
   set(CMAKE_CXX_LINK_LIBRARY_USING_WHOLE_ARCHIVE_SUPPORTED TRUE)
   ```

2. **A BSD-only function.** sherpa-onnx calls `setlinebuf(stderr)`, which QNX's C library does not have. The standard C call does the same thing: `setvbuf(stderr, nullptr, _IOLBF, 0)` (`patches/0001-parse-options-use-setvbuf.patch`).

3. **No libpthread.** QNX provides POSIX threads in `libc`; there is no `libpthread`. One dependency links `pthread` anyway, so the linker fails with `cannot find -lpthread`. An empty archive on the link path satisfies it without changing any code:

   ```bash
   ntox86_64-ar rc qnx-compat/libpthread.a
   # and -L qnx-compat in CMAKE_EXE_LINKER_FLAGS
   ```

When it finishes, `~/qnx/sherpa-build/bin` holds about 140 programs.

## Ship it to the target
Duration: 10:00

A QNX program needs its shared libraries on the target. List what onnxruntime depends on with the QNX `readelf`:

```bash
ntox86_64-readelf -d $QNX_TARGET/x86_64/usr/local/lib/libonnxruntime.so.1.23.2 | grep NEEDED
```

You will see `libprotobuf`, `libre2` and many `libabsl_*` libraries; `scripts/deploy.sh` collects them. Fetch the official models and deploy:

```bash
scripts/fetch_models.sh      # Silero VAD, a keyword spotter, a streaming recogniser, Kokoro
scripts/deploy.sh            # to /data/sherpa on root@127.0.0.1:2222
```

On the target, check that everything loads:

```bash
export LD_LIBRARY_PATH=/data/sherpa/lib
/data/sherpa/bin/sherpa-onnx-version
```

```
sherpa-onnx version : 2.0.3
onnxruntime version : 1.23.2
```

## Keyword spotting
Duration: 5:00

A keyword spotter listens for a few fixed phrases, like a wake word, with a tiny model.

```bash
cd /data/sherpa/models
K=sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01
/data/sherpa/bin/sherpa-onnx-keyword-spotter --tokens=$K/tokens.txt \
  --encoder=$K/encoder-epoch-12-avg-2-chunk-16-left-64.int8.onnx \
  --decoder=$K/decoder-epoch-12-avg-2-chunk-16-left-64.int8.onnx \
  --joiner=$K/joiner-epoch-12-avg-2-chunk-16-left-64.int8.onnx \
  --keywords-file=$K/test_wavs/test_keywords.txt $K/test_wavs/0.wav $K/test_wavs/1.wav
```

```
{"keyword": "LIGHT UP", "timestamps": [3.00, 3.04, 3.08, 3.16], ...}
{"keyword": "LOVELY CHILD", ...}
{"keyword": "FOREVER", ...}
```

## Voice activity detection
Duration: 3:00

VAD finds where someone is speaking, so the recogniser only runs on speech.

```bash
A=sherpa-onnx-streaming-zipformer-en-20M-2023-02-17
/data/sherpa/bin/sherpa-onnx-vad --silero-vad-model=silero_vad.onnx $A/test_wavs/1.wav /tmp/speech.wav
```

```
0.326 -- 16.704
Saved to /tmp/speech.wav
```

## Streaming speech recognition
Duration: 5:00

```bash
/data/sherpa/bin/sherpa-onnx --num-threads=2 --tokens=$A/tokens.txt \
  --encoder=$A/encoder-epoch-99-avg-1.int8.onnx --decoder=$A/decoder-epoch-99-avg-1.int8.onnx \
  --joiner=$A/joiner-epoch-99-avg-1.int8.onnx $A/test_wavs/0.wav
```

```
Real time factor (RTF) = 0.41/6.6 = 0.062
{ "text": "AFTER EARLY NIGHTFALL THE YELLOW LAMPS WOULD LIGHT UP HERE AND THERE THE SQUALID QUARTER OF THE BROFFALS" ...
```

That is exactly what the official Linux build prints for this file, 16 times faster than real time. With an onnxruntime built without `--divide`, the same command returns empty text: the bug from the testing step, seen from an application.

## Text to speech
Duration: 5:00

```bash
T=kokoro-multi-lang-v1_0        # or kokoro-int8-multi-lang-v1_0 with model.int8.onnx: smaller, rougher
/data/sherpa/bin/sherpa-onnx-offline-tts --num-threads=4 --sid=26 \
  --kokoro-model=$T/model.onnx --kokoro-voices=$T/voices.bin --kokoro-tokens=$T/tokens.txt \
  --kokoro-lexicon=$T/lexicon-gb-en.txt --kokoro-data-dir=$T/espeak-ng-data \
  --output-filename=/tmp/hello.wav "Speech synthesis is running on Q N X eight."
```

Copy `/tmp/hello.wav` to your PC and listen. `--sid=26` is the British voice `bm_george` (`--debug=1` prints the list of voices).

Negative
: **Words missing from the lexicon are skipped silently.** "QNX" is not in it, so "running on QNX" comes out as "running on". The log says `OOV word skipped: 'QNX'` with `--debug=1`. Spell such words out ("Q N X") or add them to the lexicon file. Kokoro also needs its lexicon file at all (`--kokoro-lexicon`): the older v0.19 package has none, so use v1.0.

Positive
: With the fixed kernels Kokoro (full precision) speaks 5.1 s of audio in about 2 s on 4 vCPUs, fast enough for live replies. With the portable kernels it took 18.6 s.

## What you learned
Duration: 2:00

- Cross-building a big CMake project for QNX 8.0 with a toolchain file, and fixing three typical porting gaps
- Collecting and shipping shared libraries with `readelf`
- Running a library's own tests on the target, which caught a silent wrong-results bug that an application would only show as "the model does not work", and tracing it to a one-flag assembler fix
- Running a full offline speech stack on QNX

Everything here is scripted in the [sherpa-onnx-qnx repository](https://github.com/codewarriorGeek/sherpa-onnx-qnx), with the test logs in `evidence/`.
