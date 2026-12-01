# Platform setup

Install Python 3.8 or newer to use the CStart CLI. In a new terminal, check it with `python --version` on Windows or `python3 --version` on macOS and Linux. [Python downloads](https://www.python.org/downloads/)

## Optional portable toolchain on Windows x64

`cstart setup` lists the tools it finds, checks the minimum CMake and CTest versions, and tries a C++17 build.

- `cstart setup --check-updates` compares the CStart-managed bundle with the publisher's latest release.
- `cstart setup --install-tools` shows the download size and install folder and waits for your approval. The command also upgrades a managed bundle if a newer release is available.
- Use `--download-limit-mb 100` to cap the download at 100 MB. The default cap is 500 MB. Extracted files need additional disk space.

CStart stores the bundle under `%LOCALAPPDATA%\CStartTools` and uses it inside CStart commands. To use a custom location across commands, set `CSTART_TOOLCHAIN_DIR` before installing and keep it set when using CStart. For a one-time setup check at a different location, pass `--toolchain-dir`.

```powershell
$env:CSTART_TOOLCHAIN_DIR = "$env:USERPROFILE\Tools\CStartTools"
cstart setup --install-tools --download-limit-mb 100
cstart setup --check-updates
```

An explicit `CXX` or `CMAKE_GENERATOR` takes precedence. Tools installed separately stay under their original installer. Managed versions are stored side by side so existing CMake builds can keep their compiler paths. To try the new toolchain on an existing project, configure a new build folder with `cstart quickstart --build-dir build-new`. [Portable toolchain releases](https://github.com/skeeto/w64devkit/releases)

## Windows quick start

Use PowerShell with CMake 3.24 or newer, a C++17-capable GCC toolchain (`g++`), and Ninja on `PATH`. Git is optional. If you need the tools, w64devkit bundles them for x64 and x86 Windows. Extract it and add its `bin` folder to `PATH`, then open a new PowerShell window. [w64devkit setup](https://github.com/skeeto/w64devkit#usage)

Run these commands from the project folder.

```powershell
$env:CMAKE_GENERATOR = 'Ninja'
$env:CXX = 'g++'
cmake -P .\scripts\check-setup.cmake
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
.\build\hello.exe 'Ada Lovelace'
```

The app prints `Hello, Ada Lovelace!`. Run it without a name for `Hello, World!`, or use `--help` to see its usage. `./scripts/check-setup.ps1` is a PowerShell launcher for the same check and also reports when CMake is missing.

### Windows with Visual Studio 2022

Install Visual Studio 2022 or its Build Tools with the **Desktop development with C++** workload and a Windows SDK. Make sure CMake 3.24 or newer is on `PATH`. Start in a fresh PowerShell window and use a separate build directory from GCC. [Microsoft C++ setup](https://learn.microsoft.com/en-us/cpp/build/vscpp-step-0-installation?view=msvc-170)

```powershell
$env:CMAKE_GENERATOR = 'Visual Studio 17 2022'
cmake -P .\scripts\check-setup.cmake
cmake -S . -B build/msvc
cmake --build build/msvc --config Debug
ctest --test-dir build/msvc -C Debug --output-on-failure
.\build\msvc\Debug\hello.exe 'Ada Lovelace'
```

## macOS and Linux quick start

On **macOS**, run `xcode-select --install` if you need Clang and Make. Install CMake 3.24 or newer and make sure `cmake` and `ctest` are on `PATH`. [Apple Command Line Tools](https://developer.apple.com/documentation/xcode/installing-the-command-line-tools/) · [CMake downloads](https://cmake.org/download/)

On **Ubuntu 24.04**, run `sudo apt update` and `sudo apt install build-essential cmake` for GCC, Make, and CMake. On other distributions, install the equivalent tools and check that CMake is at least 3.24. [Ubuntu CMake package](https://packages.ubuntu.com/noble/cmake)

Run these commands from the project folder. Use `export CXX=clang++` on macOS and `export CXX=g++` on Linux before running the block.

```sh
export CMAKE_GENERATOR='Unix Makefiles'
sh scripts/check-setup.sh
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
./build/hello 'Ada Lovelace'
```

