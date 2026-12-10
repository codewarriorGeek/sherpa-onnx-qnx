#!/usr/bin/env bash
# Builds onnxruntime 1.23.2 for QNX 8.0 x86_64 with the QNX community ports
# (github.com/qnx-ports), installing into a staging folder instead of the SDP:
#   $STAGE/x86_64/usr/local/{include,lib}
#
#   scripts/build_onnxruntime.sh [WORKDIR] [STAGE]     (defaults ~/qnx/ort, ~/qnx/stage)
# Run inside the SDP environment (source qnxsdp-env.sh). Uses $JOBS make jobs (default 6).
# Adds -Wa,--divide to the assembler flags (see README); ORT_ASM_DIVIDE=0 leaves it out.
set -euo pipefail
W=${1:-$HOME/qnx/ort}
STAGE=${2:-$HOME/qnx/stage}
JOBS=${JOBS:-6}
command -v qcc >/dev/null || { echo "source qnxsdp-env.sh first" >&2; exit 1; }
mkdir -p "$W" "$STAGE"
cd "$W"
[[ -d build-files ]] || git clone -q https://github.com/qnx-ports/build-files.git
[[ -d onnxruntime ]] || { git clone -q -b qnx-v1.23.2 https://github.com/qnx-ports/onnxruntime && (cd onnxruntime && git submodule update -q --init); }
# x86_64 only: skip the aarch64 variants of every port
for d in build-files/ports/*/nto-aarch64*; do touch "$d/Makefile.dnm"; done
# QNX's x86_64 assembler treats '/' as a comment unless given --divide, so
# MLAS's ".equ ... 32 / .LFgemmElementSize" constants assemble wrong and the
# SGEMM, DGEMM, QGEMM and convolution kernels return wrong numbers (root cause
# and fix: github.com/qnx-ports/build-files/issues/355). Pass --divide.
# ORT_ASM_DIVIDE=0 builds the port exactly as qnx-ports ships it (to see the bug).
MK=build-files/ports/onnxruntime/common.mk
if [[ ${ORT_ASM_DIVIDE:-1} == 0 ]]; then
  sed -i '/-DCMAKE_ASM_FLAGS="-Wa,--divide"/d' "$MK"
else
grep -q -- '--divide' "$MK" || sed -i 's|^\(CMAKE_ARGS = .*\)$|\1\n             -DCMAKE_ASM_FLAGS="-Wa,--divide" \\|' "$MK"
grep -q -- '-Wa,--divide' "$MK" || { echo "could not add -Wa,--divide to $MK" >&2; exit 1; }
fi
export INSTALL_ROOT_nto="$STAGE" USE_INSTALL_ROOT=true JLEVEL="$JOBS"
# The SDP's make 4.4 hands sub-builds a "fifo:" jobserver that the host's
# gmake 4.3 (used by CMake for host tools such as flatc) cannot read. A gmake
# wrapper first on PATH drops that jobserver note; the build then runs serially
# at that level only.
mkdir -p "$W/bin"
cat > "$W/bin/gmake" <<'WRAP'
#!/bin/sh
MAKEFLAGS=$(printf '%s' "$MAKEFLAGS" | sed 's/--jobserver-auth=fifo:[^ ]*//g; s/--jobserver-fds=[^ ]*//g')
export MAKEFLAGS
exec /usr/bin/gmake "$@"
WRAP
chmod +x "$W/bin/gmake"
export PATH="$W/bin:$PATH"
./build-files/ports/onnxruntime/install_all.sh
make -C build-files/ports/onnxruntime install -j"$JOBS"
ls -l "$STAGE"/x86_64/usr/local/lib/libonnxruntime*
