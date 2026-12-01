# Customize the starter project

Start with a change to the greeting in `src/greeting.cpp` and update its expected output in `tests/greeting_tests.cpp`. Build and run CTest again using the commands in the [README](../README.md).

## Add a source file

When you add code that both the app and tests should use, put its declaration in `include/` and implementation in `src/`. Add the source to the existing library in `CMakeLists.txt`.

```cmake
target_sources(greeting PRIVATE src/format_name.cpp)
```

Place this line after `add_library(greeting ...)` once you have created `src/format_name.cpp`.

## Add a library

For code you want to keep separate, define a library and link it to the app. Place these lines after the app target is declared, and create the source file first.

```cmake
add_library(text_utils STATIC src/text_utils.cpp)
target_include_directories(text_utils PUBLIC include)
target_link_libraries(hello PRIVATE text_utils)
```

The app's CMake target is `hello`. The `app_name` setting controls the executable filename.

## Add a test

Add a test case in `tests/greeting_tests.cpp`. For example, handle the case name `punctuation` by checking that `make_greeting("Ada!")` returns `"Hello, Ada!!"`. Register it inside the `if(BUILD_TESTING)` block.

```cmake
add_test(NAME greeting.punctuation COMMAND greeting_tests punctuation)
```

Configure again after changing `CMakeLists.txt`, then build and run CTest. A test should return zero on success and a nonzero status on failure.
