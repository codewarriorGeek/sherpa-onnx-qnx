# Pull request to k2-fsa/sherpa-onnx: opened 10 Dec 2026 as https://github.com/k2-fsa/sherpa-onnx/pull/4473, merged 11 Dec 2026

**Title:** Use standard setvbuf instead of BSD setlinebuf in ParseOptions

`ParseOptions` calls `setlinebuf(stderr)`, a BSD extension that some C libraries do not provide (QNX 8.0, for example), so sherpa-onnx does not compile there. `setvbuf(stderr, nullptr, _IOLBF, 0)` is the standard C equivalent and behaves the same on Linux and macOS.

This is the only source change needed to build sherpa-onnx for QNX 8.0 x86_64 (the rest is build configuration): https://github.com/codewarriorGeek/sherpa-onnx-qnx

Patch: ../../patches/0001-parse-options-use-setvbuf.patch
