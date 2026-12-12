# QNX 8 x86-64 cross-compilation toolchain for the Recovery Witness bench.
#
# Source the QNX SDP environment first (sets QNX_HOST/QNX_TARGET), then
# configure against this file:
#
#   source ~/qnx800/qnxsdp-env.sh
#   cmake -S . -B build-qnx-x86_64 --toolchain cmake/qnx-x86_64.toolchain.cmake
#   cmake --build build-qnx-x86_64
#
# Mirrors the manually-run command recorded in docs/qnx-environment.md
# (q++ -Vgcc_ntox86_64_gpp -std=c++17 -Wall -Wextra -Wpedantic -Werror),
# so a target run can use the project's own CMake/CTest instead of a
# hand-invoked compiler line.

if(NOT DEFINED ENV{QNX_HOST} OR NOT DEFINED ENV{QNX_TARGET})
    message(FATAL_ERROR
        "QNX_HOST/QNX_TARGET are not set. Source the QNX SDP environment "
        "script (e.g. ~/qnx800/qnxsdp-env.sh) before configuring with this "
        "toolchain file.")
endif()

set(CMAKE_SYSTEM_NAME QNX)
set(CMAKE_SYSTEM_PROCESSOR x86_64)

set(CMAKE_CXX_COMPILER q++)
set(CMAKE_CXX_COMPILER_TARGET gcc_ntox86_64_gpp)

set(CMAKE_FIND_ROOT_PATH "$ENV{QNX_TARGET}")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)

# q++'s own driver needs the full link step to resolve the QNX interpreter
# and startup objects; CMake's compiler-detection probe otherwise tries a
# bare link that can fail for unrelated reasons before the real build runs.
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
