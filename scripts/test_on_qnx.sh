#!/bin/sh
# Runs the four sherpa-onnx capabilities on the QNX 8.0 target and prints the
# results. Run ON THE TARGET (ksh), after scripts/deploy.sh:
#   /data/sherpa/test_on_qnx.sh [LIBDIR]      (default /data/sherpa/lib: onnxruntime built with -Wa,--divide;
#                                              /data/sherpa/lib-generic: portable kernels, for comparison)
L=${1:-/data/sherpa/lib}
export LD_LIBRARY_PATH=$L:/data/sherpa/lib
cd /data/sherpa/models || exit 1
B=/data/sherpa/bin
uname -a
$B/sherpa-onnx-version 2>&1 | grep -E "version"
echo "== 1. keyword spotting (zipformer KWS 3.3M, int8)"
K=sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01
$B/sherpa-onnx-keyword-spotter --num-threads=2 --tokens=$K/tokens.txt \
  --encoder=$K/encoder-epoch-12-avg-2-chunk-16-left-64.int8.onnx \
  --decoder=$K/decoder-epoch-12-avg-2-chunk-16-left-64.int8.onnx \
  --joiner=$K/joiner-epoch-12-avg-2-chunk-16-left-64.int8.onnx \
  --keywords-file=$K/test_wavs/test_keywords.txt $K/test_wavs/0.wav $K/test_wavs/1.wav 2>&1 | grep '"keyword"'
echo "== 2. voice activity detection (Silero)"
A=sherpa-onnx-streaming-zipformer-en-20M-2023-02-17
$B/sherpa-onnx-vad --silero-vad-model=silero_vad.onnx $A/test_wavs/1.wav /tmp/vad_out.wav 2>&1 | grep -E "Saved|segment|-- " | head -5
echo "== 3. streaming speech recognition (zipformer 20M, int8)"
$B/sherpa-onnx --num-threads=2 --tokens=$A/tokens.txt --encoder=$A/encoder-epoch-99-avg-1.int8.onnx \
  --decoder=$A/decoder-epoch-99-avg-1.int8.onnx --joiner=$A/joiner-epoch-99-avg-1.int8.onnx \
  $A/test_wavs/0.wav $A/test_wavs/1.wav 2>&1 | grep -E '"text"|Real time factor' | sed 's/, "tokens".*//'
echo "== 4. text to speech (Kokoro multi-lang v1.0, voice bm_george)"
# full-precision model if present, else int8
T=kokoro-multi-lang-v1_0; M=model.onnx
[ -f $T/$M ] || { T=kokoro-int8-multi-lang-v1_0; M=model.int8.onnx; }
$B/sherpa-onnx-offline-tts --num-threads=4 --sid=26 --kokoro-model=$T/$M --kokoro-voices=$T/voices.bin \
  --kokoro-tokens=$T/tokens.txt --kokoro-lexicon=$T/lexicon-gb-en.txt --kokoro-data-dir=$T/espeak-ng-data \
  --output-filename=${KOUT:-/tmp/kokoro_qnx.wav} "Speech synthesis is running on Q N X eight, on the target itself." 2>&1 | grep -E "Audio duration|Real-time|Saved"
