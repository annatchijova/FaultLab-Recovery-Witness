# QNX 8 AArch64 cross-compilation toolchain for the Recovery Witness bench.
#
# Compilation is verified (see docs/qnx-environment.md); there is no AArch64
# QEMU image to run it on yet, so this toolchain file is untested beyond
# `cmake --build`. Usage mirrors cmake/qnx-x86_64.toolchain.cmake:
#
#   source ~/qnx800/qnxsdp-env.sh
#   cmake -S . -B build-qnx-aarch64 --toolchain cmake/qnx-aarch64.toolchain.cmake
#   cmake --build build-qnx-aarch64

if(NOT DEFINED ENV{QNX_HOST} OR NOT DEFINED ENV{QNX_TARGET})
    message(FATAL_ERROR
        "QNX_HOST/QNX_TARGET are not set. Source the QNX SDP environment "
        "script (e.g. ~/qnx800/qnxsdp-env.sh) before configuring with this "
        "toolchain file.")
endif()

set(CMAKE_SYSTEM_NAME QNX)
set(CMAKE_SYSTEM_PROCESSOR aarch64)

set(CMAKE_CXX_COMPILER q++)
set(CMAKE_CXX_COMPILER_TARGET gcc_ntoaarch64le_gpp)

set(CMAKE_FIND_ROOT_PATH "$ENV{QNX_TARGET}")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)

set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
