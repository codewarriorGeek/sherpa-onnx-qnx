# CMake toolchain for QNX 8.0 x86_64 (SDP environment sourced: qcc, q++ on PATH).
set(QNX TRUE)
set(CMAKE_SYSTEM_NAME QNX)
set(CMAKE_SYSTEM_PROCESSOR x86_64)
set(CMAKE_C_COMPILER qcc)
set(CMAKE_CXX_COMPILER q++)
set(CMAKE_ASM_COMPILER qcc)
set(CMAKE_C_COMPILER_TARGET gcc_ntox86_64)
set(CMAKE_CXX_COMPILER_TARGET gcc_ntox86_64)
set(CMAKE_ASM_COMPILER_TARGET gcc_ntox86_64)
set(CMAKE_FIND_ROOT_PATH "$ENV{QNX_TARGET};$ENV{QNX_TARGET}/x86_64")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)

# CMake's QNX platform module does not define the WHOLE_ARCHIVE link feature
# ($<LINK_LIBRARY:WHOLE_ARCHIVE,...>), which sherpa-onnx's dependencies use.
# QNX links with GNU ld, so it is the same as on Linux.
foreach(lang C CXX)
  set(CMAKE_${lang}_LINK_LIBRARY_USING_WHOLE_ARCHIVE "LINKER:--push-state,--whole-archive" "<LINK_ITEM>" "LINKER:--pop-state")
  set(CMAKE_${lang}_LINK_LIBRARY_USING_WHOLE_ARCHIVE_SUPPORTED TRUE)
endforeach()
