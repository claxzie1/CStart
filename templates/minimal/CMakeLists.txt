cmake_minimum_required(VERSION 3.24)
project(@NAME@ LANGUAGES CXX)

add_executable(starter_app src/main.cpp)
set_target_properties(starter_app PROPERTIES
    OUTPUT_NAME "${PROJECT_NAME}"
    CXX_STANDARD 17
    CXX_STANDARD_REQUIRED ON
    CXX_EXTENSIONS OFF
)
if(IS_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/include")
    target_include_directories(starter_app PRIVATE include)
endif()

include(CTest)
if(BUILD_TESTING)
    set(check "${CMAKE_CURRENT_SOURCE_DIR}/tests/check-output.cmake")
    add_test(NAME greeting.default COMMAND "${CMAKE_COMMAND}"
        "-DAPP=$<TARGET_FILE:starter_app>" "-DEXPECTED=Hello, World!" -P "${check}")
    add_test(NAME greeting.named COMMAND "${CMAKE_COMMAND}"
        "-DAPP=$<TARGET_FILE:starter_app>" "-DARG=Ada Lovelace"
        "-DEXPECTED=Hello, Ada Lovelace!" -P "${check}")
    add_test(NAME greeting.help COMMAND "${CMAKE_COMMAND}"
        "-DAPP=$<TARGET_FILE:starter_app>" "-DARG=--help"
        "-DEXPECTED=Usage: ${PROJECT_NAME} [name]" -P "${check}")
endif()
