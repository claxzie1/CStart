cmake_minimum_required(VERSION 3.24)
project(setup_kit_toolchain_probe LANGUAGES CXX)

message(STATUS "Generator: ${CMAKE_GENERATOR}")
message(STATUS "C++ compiler: ${CMAKE_CXX_COMPILER_ID} ${CMAKE_CXX_COMPILER_VERSION} (${CMAKE_CXX_COMPILER})")

try_compile(can_build_cpp17 "${CMAKE_CURRENT_BINARY_DIR}/probe"
    SOURCES "${CMAKE_CURRENT_SOURCE_DIR}/main.cpp"
    CXX_STANDARD 17
    CXX_STANDARD_REQUIRED ON
    CXX_EXTENSIONS OFF
    OUTPUT_VARIABLE probe_output
)
if(NOT can_build_cpp17)
    message(FATAL_ERROR "Could not compile and link a C++17 program:\n${probe_output}")
endif()
