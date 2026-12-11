# Video script: sherpa-onnx for QNX 8.0 (v2, 11 Dec 2026)

About 2:46. Narration: Phonon, voice Trevor, first person. Each line: the on-screen caption, then the text given to the voice (numbers and names spelled for speech).
Visuals: the gallery images in docs/images/ (rendered from real logs) and the Kokoro clip generated on QNX (evidence/kokoro_bm_george_on_qnx.wav). Every number on screen is in CLAIMS.md.

## 1. Hook (images 03)
- Porting a speech toolkit to QNX 8.0, I found 3,507 of onnxruntime's own tests failing on x86_64. Nothing had warned me.
  - spoken: Porting a speech toolkit to Q N X eight, I found three thousand five hundred and seven of onyx runtime's own tests failing on x eighty-six. Nothing had warned me.

## 2. What we set out to do (images 01)
- The goal was sherpa-onnx, a popular open-source speech toolkit, running on QNX 8.0: wake words, speech recognition and a natural voice, all on the device.
  - spoken: The goal was to get sherpa onyx, a popular open-source speech toolkit, running on Q N X eight: wake words, speech recognition and a natural voice, all on the device.

## 3. The symptom (images 02)
- Everything built and ran. But the recogniser printed empty text and the voice came out as noise, without a single error message.
  - spoken: Everything built and ran. But the recogniser printed empty text, and the voice came out as noise, without a single error message.

## 4. Run the library's own tests (images 03, 04)
- Before blaming the models, I ran onnxruntime's own kernel tests on the target. 3,507 of them failed.
  - spoken: Before blaming the models, I ran onyx runtime's own kernel tests on the target. Three thousand five hundred and seven of them failed.
- One example: a 32 by 32 matrix multiply returned -0.5 instead of 55,967. All the failures were in the x86 math kernels.
  - spoken: One example: a thirty-two by thirty-two matrix multiply returned minus zero point five instead of fifty-five thousand nine hundred and sixty-seven. All the failures were in the x eighty-six math kernels.

## 5. Narrow it down (images 05)
- With the portable C++ kernels, all 8,412 tests passed. So the problem was in the hand-written assembly, even though Linux runs the same files without trouble. That pointed at the assembler.
  - spoken: With the portable C plus plus kernels, all eight thousand four hundred and twelve tests passed. So the problem was in the hand-written assembly, even though Linux runs the same files without trouble. That pointed at the assembler.

## 6. The cause (images 06)
- It turns out QNX's x86 assembler reads a slash as the start of a comment unless you pass --divide. So 32 / 4 came out as 32.
  - spoken: It turns out Q N X's x eighty-six assembler reads a slash as the start of a comment, unless you pass the divide option. So thirty-two divided by four came out as thirty-two.
- Another developer had already reported this on the QNX ports issue tracker (issue 355). I reproduced it here and added a test for it.
  - spoken: Another developer had already reported this on the Q N X ports issue tracker. I reproduced it here and added a test for it.

## 7. The fix (images 07, 08)
- The fix is a single assembler flag, and only the assembly files need rebuilding.
  - spoken: The fix is a single assembler flag, and only the assembly files need rebuilding.
- After that, all 27,931 tests pass, AVX-512 kernels included.
  - spoken: After that, all twenty-seven thousand nine hundred and thirty-one tests pass, A V X five twelve kernels included.

## 8. Speech on QNX, checked (images 09, 10)
- Keyword spotting, voice detection and streaming recognition now give the same output on QNX as on Linux, word for word.
  - spoken: Keyword spotting, voice detection and streaming recognition now give the same output on Q N X as on Linux, word for word.
- I wrote down the expected results before running anything. The fixed build passes 9 of 9 checks; the broken one passes 4.
  - spoken: I wrote down the expected results before running anything. The fixed build passes nine of nine checks. The broken one passes four.

## 9. Fast (images 11)
- It's quick, too: 17 seconds of audio transcribed in 0.65 seconds. This is the Kokoro voice, generated on QNX in under 2 seconds:
  - spoken: It's quick, too: seventeen seconds of audio transcribed in well under a second. This is the Kokoro voice, generated on Q N X in under two seconds.
- [Kokoro clip generated on QNX, 5.1 s: "Speech synthesis is running on QNX 8, on the target itself."]

## 10. Upstream and the codelab (images 12)
- sherpa-onnx itself needed one small code change: a standard C call instead of a BSD-only one. I've sent it upstream as pull request 4473, and posted my test results on the QNX ports issue.
  - spoken: Sherpa onyx itself needed one small code change: a standard C call instead of a B S D only one. I've sent it upstream as a pull request, and posted my test results on the Q N X ports issue.
- The codelab walks through all of it step by step, including how I traced the failing tests down to that one flag.
  - spoken: The codelab walks through all of it, step by step, including how I traced the failing tests down to that one flag.

## 11. Close (images )
- Scripts, logs and the codelab are on GitHub: github.com/codewarriorGeek/sherpa-onnx-qnx. Thanks for watching.
  - spoken: The scripts, logs and the codelab are all on GitHub. Thanks for watching.
