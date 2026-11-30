cmake_minimum_required(VERSION 3.16)

project(recovery_witness LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(ecu_bench src/ecu_bench.cpp)

if (MSVC)
    target_compile_options(ecu_bench PRIVATE /W4 /WX)
else()
    target_compile_options(ecu_bench PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()

enable_testing()
add_test(NAME ecu_bench_help COMMAND ecu_bench --help)
add_test(NAME ecu_bench_identifiers COMMAND ${CMAKE_COMMAND}
    -DBENCH=$<TARGET_FILE:ecu_bench> -P ${CMAKE_CURRENT_SOURCE_DIR}/tests/identifiers.cmake)
if(UNIX)
    find_package(Python3 COMPONENTS Interpreter)
    if(Python3_Interpreter_FOUND)
        add_test(NAME ecu_bench_oracle_permissions COMMAND ${Python3_EXECUTABLE}
            ${CMAKE_CURRENT_SOURCE_DIR}/tests/oracle_permissions.py $<TARGET_FILE:ecu_bench>)
    endif()
endif()
