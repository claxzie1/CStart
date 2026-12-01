# Troubleshooting

| Symptom | What to try |
| --- | --- |
| The terminal cannot find `cmake` or `ctest`. | Install the full CMake distribution, add its `bin` folder to `PATH`, and open a new terminal. Run `cmake --version` and `ctest --version` to confirm both are available. The kit needs CMake 3.24 or newer. |
| PowerShell blocks the `.ps1` launcher. | Run `cmake -P .\scripts\check-setup.cmake` from the kit folder. |
| CMake cannot find or use a C++ compiler. | For the Windows GCC quick start, run `g++ --version` and confirm `$env:CXX` is `g++`. For MSVC, check that your Visual Studio installation includes the C++ tools and a Windows SDK. On macOS or Linux, run `clang++ --version` or `g++ --version`. Open a new terminal after installing tools, then run the checker again. |
| CMake cannot find Ninja or Make. | Install the build tool expected by your generator. For Ninja, verify `ninja --version` in the same terminal. Check `CMAKE_GENERATOR` if CMake is choosing a different generator than expected. |
| CMake reports a generator mismatch or keeps using an old compiler. | Each build folder caches its generator and compiler. Configure and build in a new folder, such as `build/alternate`. Use the same new path when running CTest. |
| CTest reports no tests or cannot find the test binary. | Build first and pass the project build folder to `ctest --test-dir`. Check that you configured with `BUILD_TESTING` enabled, which is the default. For Visual Studio, build with `--config Debug` and run CTest with `-C Debug`. |
| The `hello` executable is missing from the expected path. | Check that the build succeeded. With Ninja or Make, look under the build folder itself. With a Visual Studio Debug build, look under `build/Debug/`. On Windows the binary is `hello.exe`. |

For compiler or linker failures, start with the first error in the checker output. CMake also writes configure logs under `.setup-check/CMakeFiles/` for the checker and `build/CMakeFiles/` for the project.
