#!/usr/bin/env bash
# Downloads the sherpa-onnx test models from the project's own releases.
#   scripts/fetch_models.sh [DIR]      (default ~/qnx/sherpa-models)
set -euo pipefail
D=${1:-$HOME/qnx/sherpa-models}; mkdir -p "$D"; cd "$D"
R=https://github.com/k2-fsa/sherpa-onnx/releases/download
for u in $R/asr-models/silero_vad.onnx \
         $R/kws-models/sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01.tar.bz2 \
         $R/asr-models/sherpa-onnx-streaming-zipformer-en-20M-2023-02-17.tar.bz2 \
         $R/tts-models/kokoro-int8-multi-lang-v1_0.tar.bz2; do
  f=$(basename "$u"); [[ -f $f ]] || curl -fL --retry 3 -o "$f" "$u"
  [[ $f == *.tar.bz2 && ! -d ${f%.tar.bz2} ]] && tar xjf "$f"
done
ls -d */ silero_vad.onnx
