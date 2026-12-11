#!/usr/bin/env bash
# Copies sherpa-onnx, onnxruntime (with its shared dependencies) and the test
# models to a QNX 8.0 target over ssh, into /data/sherpa.
#
#   scripts/deploy.sh [MODELS_DIR] [SHERPA_BUILD] [ORT_GENERIC_BUILD]
#   defaults: ~/qnx/sherpa-models, ~/qnx/sherpa-build, ~/qnx/ort/build-generic
# Target: TARGET=root@127.0.0.1 PORT=2222 KEY=~/.ssh/id_ed25519 (the QEMU VM)
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
M=${1:-$HOME/qnx/sherpa-models}
SB=${2:-$HOME/qnx/sherpa-build}
G=${3:-$HOME/qnx/ort/build-generic}
TARGET=${TARGET:-root@127.0.0.1}; PORT=${PORT:-2222}; KEY=${KEY:-$HOME/.ssh/id_ed25519}
# Host-key checking is skipped only for the local QEMU VM (its key changes on
# every image rebuild); a real board on a network gets the normal check.
if [[ ${TARGET#*@} == 127.0.0.1 || ${TARGET#*@} == localhost ]]; then
  O=(-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o IdentitiesOnly=yes -o LogLevel=ERROR -i "$KEY")
else
  O=(-o StrictHostKeyChecking=accept-new -o IdentitiesOnly=yes -o LogLevel=ERROR -i "$KEY")
fi
S=(ssh -p "$PORT" "${O[@]}" "$TARGET")
C=(scp -q -P "$PORT" "${O[@]}")
L=$QNX_TARGET/x86_64/usr/local/lib
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
# onnxruntime's shared dependencies from the qnx-ports install
for f in $(ls "$L" | grep -E "^libabsl_.*\.so\.2505\.0\.0$|^libprotobuf\.so\.32$|^libre2\.so\.11$"); do cp -L "$L/$f" "$T/"; done
"${S[@]}" 'mkdir -p /data/sherpa/bin /data/sherpa/lib /data/sherpa/lib-generic /data/sherpa/models'
"${C[@]}" "$T"/* "$TARGET:/data/sherpa/lib/"
"${C[@]}" "$L/libonnxruntime.so.1.23.2" "$TARGET:/data/sherpa/lib/"           # qnx-ports build with -Wa,--divide (fast assembly kernels)
[ -f "$G/libonnxruntime.so.1.23.2" ] && "${C[@]}" "$G/libonnxruntime.so.1.23.2" "$TARGET:/data/sherpa/lib-generic/"   # optional: portable C++ kernels (slower)
"${S[@]}" 'for d in lib lib-generic; do cd /data/sherpa/$d && ln -sf libonnxruntime.so.1.23.2 libonnxruntime.so.1 && ln -sf libonnxruntime.so.1 libonnxruntime.so; done'
"${C[@]}" "$SB/bin/sherpa-onnx" "$SB/bin/sherpa-onnx-keyword-spotter" "$SB/bin/sherpa-onnx-vad" \
  "$SB/bin/sherpa-onnx-offline-tts" "$SB/bin/sherpa-onnx-version" "$TARGET:/data/sherpa/bin/"
"${C[@]}" "$HERE/test_on_qnx.sh" "$TARGET:/data/sherpa/"
cd "$M"
"${C[@]}" -r silero_vad.onnx sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01 \
  sherpa-onnx-streaming-zipformer-en-20M-2023-02-17 kokoro-int8-multi-lang-v1_0 kokoro-multi-lang-v1_0 \
  "$TARGET:/data/sherpa/models/"   # full-precision Kokoro (about 330 MB) gives the README numbers
echo "deployed; on the target run: /data/sherpa/test_on_qnx.sh"
