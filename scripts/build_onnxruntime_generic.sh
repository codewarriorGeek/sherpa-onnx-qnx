#!/usr/bin/env bash
# Rebuilds onnxruntime for QNX 8.0 x86_64 with MLAS's portable C++ kernels
# (onnxruntime_FORCE_GENERIC_ALGORITHMS=ON) instead of its x86 assembly
# kernels, which give wrong results on QNX 8.0 x86_64 (see README). Same
# settings as the qnx-ports build otherwise; separate build folder.
#
#   scripts/build_onnxruntime_generic.sh [WORKDIR] [BUILD_DIR]   (defaults ~/qnx/ort, ~/qnx/ort/build-generic)
set -euo pipefail
W=${1:-$HOME/qnx/ort}
B=${2:-$W/build-generic}
JOBS=${JOBS:-6}
command -v qcc >/dev/null || { echo "source qnxsdp-env.sh first" >&2; exit 1; }
P=$W/build-files/ports/onnxruntime
T=$QNX_TARGET
INC="-I$T/usr/include -I$T/x86_64/usr/local/include -I$T/usr/local/include -isystem $T/usr/include/c++/v1/ -D_QNX_SOURCE"
cmake -S "$W/onnxruntime/cmake" -B "$B" \
  -DCMAKE_TOOLCHAIN_FILE="$P/qnx.nto.toolchain.cmake" \
  -DCMAKE_SYSTEM_PROCESSOR=x86_64 \
  -DCMAKE_C_COMPILER_TARGET=gcc_ntox86_64 -DCMAKE_CXX_COMPILER_TARGET=gcc_ntox86_64 -DCMAKE_ASM_COMPILER_TARGET=gcc_ntox86_64 \
  -DCMAKE_C_FLAGS="$INC" -DCMAKE_CXX_FLAGS="-DNDEBUG $INC" \
  -DCMAKE_EXE_LINKER_FLAGS="-Wl,--build-id=md5" \
  -DCMAKE_FIND_ROOT_PATH="$T;$T/x86_64" \
  -DCMAKE_MODULE_PATH="$T/x86_64/usr/local/lib/cmake" \
  -DCMAKE_BUILD_TYPE=Release -DPatch_EXECUTABLE=/usr/bin/patch -DCMAKE_UNAME=/usr/bin/uname \
  -Donnxruntime_BUILD_SHARED_LIB=ON -Donnxruntime_ENABLE_PYTHON=OFF -Donnxruntime_USE_FULL_PROTOBUF=ON \
  -Donnxruntime_ENABLE_CPUINFO=OFF -Donnxruntime_DISABLE_RTTI=OFF \
  -Donnxruntime_FORCE_GENERIC_ALGORITHMS=ON
cmake --build "$B" -j "$JOBS" --target onnxruntime onnxruntime_mlas_test
ls -l "$B"/libonnxruntime.so* "$B"/onnxruntime_mlas_test
