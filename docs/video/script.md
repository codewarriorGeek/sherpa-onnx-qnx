# sherpa-onnx for QNX 8.0: story script v3 (for approval)

About 2:45. Narrator: Trevor, first person, plain speech. All audio clips are real recordings from the QNX VM.
The story is a small detective story: something sounds wrong, I follow the clues, and one flag fixes it.

## 1. Cold open (0:00 to 0:18): hear the problem

Black screen. Small text: "A speech model on QNX 8.0, first build."

- Play 2 seconds of the real broken output (harsh buzz, volume lowered).

> **Narrator:** That's a speech model running on QNX, trying to say one sentence.
>
> Here's the same model, on the same machine, after I changed one setting.

- Play the real fixed output: "Speech synthesis is running on QNX 8, on the target itself."

> **Narrator:** This is the story of that one setting.

## 2. Why I was doing this (0:18 to 0:40)

On screen: architecture image.

> **Narrator:** I wanted QNX developers to have a proper offline speech toolkit: wake words, speech recognition and natural voices, running on the device with no cloud. sherpa-onnx does all of that on Linux, Android and iOS, but not on QNX. So I ported it.

## 3. It built, it ran, and it was wrong (0:40 to 0:58)

On screen: the symptom log (empty transcripts).

> **Narrator:** It built. It ran. And the answers were wrong. The recogniser printed empty text, the voice was noise, and nothing reported an error.

## 4. Following the clues (0:58 to 1:35)

On screen: the 3,507 failures, then the 32 by 32 example, then portable kernels passing.

> **Narrator:** When a port gives you garbage, it's tempting to blame the models. Instead, I ran onnxruntime's own tests on the QNX target. Three thousand five hundred and seven of them failed. A small 32 by 32 matrix multiply came back as minus zero point five, where the answer should have been nearly fifty-six thousand.
>
> With the slower, portable math kernels, every test passed. So the problem was in the hand-written assembly. But Linux runs those exact same files without trouble. So it wasn't the code. It was the tool that assembles it.

## 5. The culprit (1:35 to 2:00)

On screen: the assembler check (32 / 4 becomes 32).

> **Narrator:** QNX's x86 assembler reads a forward slash as the start of a comment, unless you give it one option, called divide. So thirty-two divided by four became thirty-two, and every math kernel worked on blocks of the wrong size.
>
> Another developer had spotted this a few days earlier and reported it to the QNX ports project. I confirmed it on AMD, across the full test suite, and added my results to their report.

## 6. One flag (2:00 to 2:25)

On screen: 27,931 passing, then the speed chart, then the 9 of 9 checks.

> **Narrator:** With that one flag, all twenty-seven thousand nine hundred and thirty-one tests pass. Speech recognition matches Linux word for word, and the voice is about nine times faster than with the portable kernels.
>
> sherpa-onnx itself needed one line changed, and that's now a pull request upstream.

## 7. What I'd tell anyone porting to QNX (2:25 to 2:45)

On screen: the codelab, then the end card with github.com/codewarriorGeek/sherpa-onnx-qnx.

> **Narrator:** I wrote it all up as a step-by-step codelab, with the lesson I learned the hard way: before you blame the models, run the library's own tests on the target.
>
> So, one more time, on QNX:

- Play the fixed output once more: "Speech synthesis is running on QNX 8, on the target itself."
