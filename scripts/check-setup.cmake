cmake_minimum_required(VERSION 3.24)

message(STATUS "CMake ${CMAKE_VERSION}: ${CMAKE_COMMAND}")

find_program(ctest_on_path NAMES ctest PATHS ENV PATH NO_DEFAULT_PATH)
if(NOT ctest_on_path)
    message(FATAL_ERROR "CTest was not found on PATH. Install the full CMake distribution and reopen your terminal.")
endif()
message(STATUS "CTest: ${ctest_on_path}")

find_program(git_on_path NAMES git PATHS ENV PATH NO_DEFAULT_PATH)
if(git_on_path)
    message(STATUS "Git: ${git_on_path}")
else()
    message(STATUS "Git was not found on PATH. Git is optional when using a copy of the kit.")
endif()

if(NOT DEFINED PROBE_BUILD_DIR)
    set(PROBE_BUILD_DIR "${CMAKE_CURRENT_LIST_DIR}/../.setup-check")
endif()

execute_process(
    COMMAND "${CMAKE_COMMAND}" --fresh
        -S "${CMAKE_CURRENT_LIST_DIR}/toolchain"
        -B "${PROBE_BUILD_DIR}"
    RESULT_VARIABLE probe_result
)
if(NOT probe_result STREQUAL "0")
    message(FATAL_ERROR "The C++ toolchain check failed. See the CMake output above and docs/troubleshooting.md.")
endif()

message(STATUS "Setup check passed. You can now configure and build the project.")
