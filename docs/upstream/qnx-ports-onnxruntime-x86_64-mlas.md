# Draft issue for qnx-ports/build-files (not yet posted)

**Title:** onnxruntime (qnx-v1.23.2): MLAS x86_64 assembly kernels give wrong results on QNX 8.0 x86_64

**Environment**
- QNX SDP 8.0 (Build 141), target: QEMU/KVM x86_64 image from `mkqnximage --type=qemu` (4 vCPU, `-cpu host`, AMD Ryzen AI 9 HX 370 host)
- onnxruntime `qnx-v1.23.2` built with `build-files/ports/onnxruntime` (x86_64 variant, default options)

**What happens**
`onnxruntime_mlas_test` on the target: 2,381 of 24,064 tests fail, all in the x86_64 kernel suites:
SGemm_* (96 per suite), DGemm_NoPack_* (128), QGemm{U8U8,U8S8,S8U8,S8S8}_Fp32_* (16), SQNBitGemmBlkBitWidth4BlkLen* (186 to 732), Conv2dNchwc_* (35), Conv2d_Threaded (2), SQ8BitGemmKernel (1).
Example: `SGemm_NoPack_SingleThread.A/B/BatchSize1/M9xN9xK9/Alpha1/Beta0` fails at element [0,0,0].

Applications built on it return wrong output silently (sherpa-onnx: empty ASR text, Kokoro TTS saturated).

**What we checked**
- Same failures with AVX-512 hidden from the guest (`-cpu host,-avx512f,-avx512dq,-avx512cd,-avx512bw,-avx512vl`), so not the AVX-512 paths only.
- Single-threaded tests fail the same way, so not a thread-pool issue.
- `onnxruntime_FORCE_GENERIC_ALGORITHMS=ON`: `onnxruntime_mlas_test` passes 8,412 of 8,412, and the applications give the same output as the official Linux build.
- The `.S` files use the Linux path (asmmacro.h only special-cases Apple).

**Workaround**
Build with `-Donnxruntime_FORCE_GENERIC_ALGORITHMS=ON` (slower). Scripts and logs: https://github.com/codewarriorGeek/sherpa-onnx-qnx

Happy to run more tests on our setup.
