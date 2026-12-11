#!/usr/bin/env bash
# Cross-builds sherpa-onnx for QNX 8.0 x86_64 against the onnxruntime built by
# scripts/build_onnxruntime.sh. Run in the SDP environment.
#
#   scripts/build_sherpa.sh [SHERPA_SRC] [STAGE] [BUILD_DIR]
#   defaults: ~/qnx/sherpa-onnx, ~/qnx/stage, ~/qnx/sherpa-build
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
SRC=${1:-$HOME/qnx/sherpa-onnx}
STAGE=${2:-$HOME/qnx/stage}
B=${3:-$HOME/qnx/sherpa-build}
JOBS=${JOBS:-6}
command -v qcc >/dev/null || { echo "source qnxsdp-env.sh first" >&2; exit 1; }
REV=f9313978dfe31778941f8b14d64903dfb03b8cd0   # sherpa-onnx master, tested 2026-12-06 (reports version 2.0.3)
if [[ ! -d $SRC ]]; then
  git clone -q https://github.com/k2-fsa/sherpa-onnx.git "$SRC"
  git -C "$SRC" checkout -q "$REV"
fi
[[ $(git -C "$SRC" rev-parse HEAD) == "$REV" ]] || echo "warning: $SRC is not at the tested revision $REV" >&2
for p in "$HERE"/../patches/*.patch; do   # the QNX source fixes, applied once
  if git -C "$SRC" apply --check "$p" 2>/dev/null; then git -C "$SRC" apply "$p" && echo "applied $(basename "$p")"
  elif git -C "$SRC" apply --reverse --check "$p" 2>/dev/null; then echo "already applied $(basename "$p")"
  else echo "patch does not apply: $(basename "$p")" >&2; exit 1; fi
done
# the QNX ports install into the SDP's usr/local by default; a staging folder also works
hf=$(find "$STAGE" "$QNX_TARGET/usr/local/include" -name onnxruntime_cxx_api.h 2>/dev/null | head -1)
lf=$(find "$STAGE" "$QNX_TARGET/x86_64/usr/local/lib" -name 'libonnxruntime.so' 2>/dev/null | head -1)
[[ -n $hf && -n $lf ]] || { echo "onnxruntime not found in $STAGE or the SDP: run scripts/build_onnxruntime.sh first" >&2; exit 1; }
hdr=$(dirname "$hf"); lib=$(dirname "$lf")
export SHERPA_ONNXRUNTIME_INCLUDE_DIR=$hdr SHERPA_ONNXRUNTIME_LIB_DIR=$lib
# QNX has POSIX threads in libc and no libpthread, but a dependency
# (simple-sentencepiece) links "pthread" unconditionally: an empty archive
# on the link path satisfies -lpthread without changing anything.
COMPAT="$B/qnx-compat"
mkdir -p "$COMPAT"
[[ -f $COMPAT/libpthread.a ]] || ntox86_64-ar rc "$COMPAT/libpthread.a"
cmake -S "$SRC" -B "$B" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$HERE/qnx-x86_64.toolchain.cmake" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_C_FLAGS="-D_QNX_SOURCE" -DCMAKE_CXX_FLAGS="-D_QNX_SOURCE" \
  -DCMAKE_EXE_LINKER_FLAGS="-L$COMPAT" -DCMAKE_SHARED_LINKER_FLAGS="-L$COMPAT" \
  -DBUILD_SHARED_LIBS=OFF \
  -DSHERPA_ONNX_ENABLE_PORTAUDIO=OFF \
  -DSHERPA_ONNX_ENABLE_WEBSOCKET=OFF \
  -DSHERPA_ONNX_ENABLE_PYTHON=OFF \
  -DSHERPA_ONNX_ENABLE_TESTS=OFF \
  -DSHERPA_ONNX_ENABLE_BINARY=ON \
  -DSHERPA_ONNX_ENABLE_C_API=ON \
  -DSHERPA_ONNX_ENABLE_TTS=ON \
  -DSHERPA_ONNX_ENABLE_SPEAKER_DIARIZATION=ON \
  -DSHERPA_ONNX_USE_PRE_INSTALLED_ONNXRUNTIME_IF_AVAILABLE=ON
cmake --build "$B" -j "$JOBS"
ls "$B"/bin | head -50
