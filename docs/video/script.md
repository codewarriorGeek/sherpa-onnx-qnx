# Video script: sherpa-onnx for QNX 8.0 (draft v1, 11 Dec 2026)

Target 2:30 to 2:50. Narration: Phonon, voice Trevor. Each line: on-screen caption, then the spoken text fed to the voice (numbers and names spelled for speech).
Visuals: the gallery images in docs/images/ (rendered from real logs) and Kokoro audio generated on QNX (evidence/kokoro_bm_george_on_qnx.wav). Every number on screen is in CLAIMS.md.

## 1. Hook (images 03)
- 3,507 of onnxruntime's own tests fail on QNX 8.0 x86_64, as the community port builds it. And nothing tells you.
  - spoken: Three thousand, five hundred and seven. That many of onyx runtime's own tests fail on Q N X eight, on x eighty-six, as the community port builds it. And nothing tells you.

## 2. What we set out to do (images 01)
- We set out to bring sherpa-onnx, a popular open-source speech toolkit, to QNX 8.0: wake words, speech recognition and a natural voice, all on the device.
  - spoken: We set out to bring sherpa onyx, a popular open-source speech toolkit, to Q N X eight. Wake words, speech recognition and a natural voice, all on the device.

## 3. The symptom (images 02)
- The build worked and the programs ran. But speech recognition printed empty text, and the voice was noise. No crash, no error.
  - spoken: The build worked, and the programs ran. But speech recognition printed empty text, and the voice was noise. No crash, no error.

## 4. Run the library's own tests (images 03, 04)
- Before blaming the models, we ran onnxruntime's kernel tests on the target: 3,507 failed.
  - spoken: So before blaming the models, we ran onyx runtime's own kernel tests on the target. Three thousand, five hundred and seven failed.
- A 32 by 32 matrix product returned -0.5 where 55,967 was expected. Every failure was in the x86 math kernels.
  - spoken: A thirty-two by thirty-two matrix product returned minus zero point five, where fifty-five thousand, nine hundred and sixty-seven was expected. Every failure was in the x eighty-six math kernels.

## 5. Narrow it down (images 05)
- With portable C++ kernels, all 8,412 tests passed. So the hand-written assembly was wrong, yet it is the same code Linux uses. We looked at the assembler.
  - spoken: With portable C plus plus kernels, every test passed. So the hand-written assembly was wrong, yet it is the same code Linux uses. We looked at the assembler.

## 6. The cause (images 06)
- QNX's x86 assembler treats a slash as a comment, unless it gets --divide. So 32 / 4 silently became 32.
  - spoken: Q N X's x eighty-six assembler treats a slash as a comment, unless it gets the divide option. So thirty-two divided by four silently became thirty-two.
- Another developer reported this root cause first, in the QNX ports tracker (issue 355). We credited it, reproduced it, and pinned it with a test.
  - spoken: Another developer reported this root cause first, in the Q N X ports tracker. We credited it, reproduced it, and pinned it with a test.

## 7. The fix (images 07, 08)
- The fix is one assembler flag. Only the assembly files rebuild.
  - spoken: The fix is one assembler flag. Only the assembly files rebuild.
- Then all 27,931 tests pass, including the AVX-512 kernels.
  - spoken: Then all twenty-seven thousand, nine hundred and thirty-one tests pass, including the A V X five twelve kernels.

## 8. Speech on QNX, checked (images 09, 10)
- Keyword spotting, voice detection and streaming recognition now work on QNX, word for word what Linux prints.
  - spoken: Now keyword spotting, voice detection and streaming recognition work on Q N X, word for word what Linux prints.
- A checker with the expected results written down in advance: 9 of 9. The unfixed build: 4 of 9.
  - spoken: A checker with the expected results written down in advance scores nine of nine. The unfixed build scores four of nine.

## 9. Fast (images 11)
- 17 seconds of audio transcribed in 0.65 seconds. And here is Kokoro, generated on QNX in under 2 seconds:
  - spoken: And it is fast. Seventeen seconds of audio are transcribed in under a second. Here is Kokoro's voice, generated on Q N X in under two seconds.
- [Kokoro clip generated on QNX, 5.1 s: "Speech synthesis is running on QNX 8, on the target itself."]

## 10. Upstream and the codelab (images 12)
- sherpa-onnx needed one source change: a standard C call in place of a BSD one. It is upstream as pull request 4473, and our results are shared with the QNX community ports.
  - spoken: Sherpa onyx needed just one source change: a standard C call in place of a B S D one. We sent it upstream as a pull request, and shared our results with the Q N X community ports.
- A step-by-step codelab teaches the whole path, including how to follow failing tests to a one-flag fix.
  - spoken: And a step-by-step codelab teaches the whole path, including how to follow failing tests to a one-flag fix.

## 11. Close (images title card)
- sherpa-onnx for QNX 8.0. Offline speech, measured and correct. github.com/codewarriorGeek/sherpa-onnx-qnx
  - spoken: Sherpa onyx on Q N X eight. Offline speech, measured, and correct.
