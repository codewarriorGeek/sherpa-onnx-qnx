# Comment on qnx-ports/build-files#355: posted 11 Dec 2026 as https://github.com/qnx-ports/build-files/issues/355#issuecomment-7613775375

Our own issue draft became a duplicate when we found #355, so we added our results there instead.

---

Confirming this on AMD as well, with onnxruntime's full MLAS test suite.

**Setup:** QNX SDP 8.0 (Build 141), `mkqnximage --type=qemu` x86_64 image, QEMU/KVM `-cpu host` on an AMD Zen 5 laptop (Ryzen AI 9 HX 370), 4 vCPU. onnxruntime `qnx-v1.23.2` built with `ports/onnxruntime` (x86_64), default options.

**`onnxruntime_mlas_test` on the target, same VM and CPU settings:**

| Build | Result |
|---|---|
| default | 3,507 of 27,931 fail: `SQNBitGemmBlkBitWidth4BlkLen*`, `DGemm_NoPack_*`, `SGemm_*`, `Conv2dNchwc_*`, `Q4GemmFPBlkQ4*`, `QGemm*_Fp32_*`, `SQ8BitGemmKernel`, `Conv2d_Threaded` |
| `-DCMAKE_ASM_FLAGS="-Wa,--divide"` (your patch) | **27,931 of 27,931 pass** |

So beyond float MatMul/Gemm, the flag also fixes the quantized, 4-bit and NCHWc convolution kernels, including the AVX-512 variants. With AVX-512 hidden from the guest the default build fails 2,381 of 24,064, the same suites.

**End to end (sherpa-onnx 2.0.3 on the same target):** without the flag the streaming zipformer recogniser returns empty text and Kokoro TTS writes noise; with it, transcripts match the official Linux build word for word and Kokoro full precision runs at 0.38x real time (the portable `onnxruntime_FORCE_GENERIC_ALGORITHMS=ON` kernels we used before finding this issue: 3.6x).

`ntox86_64-as` 2.43.0 (qnx800) shows the same `.equ X, 32 / 4` result you describe (0x20 without `--divide`, 0x8 with it).

Scripts and logs: https://github.com/codewarriorGeek/sherpa-onnx-qnx (`evidence/mlas_test_summary.txt`, `tests/test_asm_divide.py`). Thank you for tracking down the cause. If it helps, we are happy to open a pull request with your `common.mk` patch (credited to you), unless you are already preparing one.
