#!/usr/bin/env bash
# Downloads the sherpa-onnx test models from the project's own releases and
# checks them against scripts/SHA256SUMS before unpacking.
#   scripts/fetch_models.sh [DIR]      (default ~/qnx/sherpa-models)
set -euo pipefail
SUMS=$(cd "$(dirname "$0")" && pwd)/SHA256SUMS
D=${1:-$HOME/qnx/sherpa-models}; mkdir -p "$D"; cd "$D"
R=https://github.com/k2-fsa/sherpa-onnx/releases/download
for u in $R/asr-models/silero_vad.onnx \
         $R/kws-models/sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01.tar.bz2 \
         $R/asr-models/sherpa-onnx-streaming-zipformer-en-20M-2023-02-17.tar.bz2 \
         $R/tts-models/kokoro-int8-multi-lang-v1_0.tar.bz2 \
         $R/tts-models/kokoro-multi-lang-v1_0.tar.bz2; do
  f=$(basename "$u")
  if [[ ! -f $f ]]; then curl -fL --retry 3 -o "$f.part" "$u"; mv "$f.part" "$f"; fi
  grep " $f\$" "$SUMS" | sha256sum -c --quiet - || { echo "checksum mismatch: $f (delete it and run again)" >&2; exit 1; }
  if [[ $f == *.tar.bz2 && ! -d ${f%.tar.bz2} ]]; then tar xjf "$f"; fi
done
ls -d */ silero_vad.onnx
