cmake_minimum_required(VERSION 3.24)
project(cpp_setup_kit LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(greeting STATIC src/greeting.cpp)
target_include_directories(greeting PUBLIC include)

add_executable(hello src/main.cpp)
target_link_libraries(hello PRIVATE greeting)
set(app_name hello)
set_target_properties(hello PROPERTIES OUTPUT_NAME "${app_name}")
target_compile_definitions(hello PRIVATE APP_NAME="${app_name}")

include(CTest)
if(BUILD_TESTING)
    add_executable(greeting_tests tests/greeting_tests.cpp)
    target_link_libraries(greeting_tests PRIVATE greeting)

    add_test(NAME greeting.default COMMAND greeting_tests default)
    add_test(NAME greeting.named COMMAND greeting_tests named)
    add_test(NAME greeting.empty COMMAND greeting_tests empty)
endif()
