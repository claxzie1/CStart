# CStart

CStart creates a C++17 starter project with a sample app, CMake build, and three tests. Its CLI needs Python 3.8 or newer. Install CMake 3.24 or newer with CTest and a C++17 toolchain to create and build projects. [Platform setup](docs/setup.md)

## Install for your account

On 64-bit Windows, open **CStart-Setup-x64.exe** and follow the wizard. Choose an install folder, confirm your PATH and shortcut options, and review your selections before clicking **Install**. The default folder is `%LOCALAPPDATA%\CStart`. The wizard includes Python and can open the setup check when you finish.

Fully reopen your terminal app or VS Code to pick up the PATH change. Then try `cstart new my_app` from the folder where you want to create your project.

Run `cstart --version` to see which release is active. To update, open the new setup wizard, select the existing install folder, and click **Update**. CStart switches to the new release before removing old files. To remove it, use **Settings → Apps → Installed apps → CStart → Uninstall** or open `Uninstall-CStart.exe` from the install folder. Your projects are kept.

If you're working from the source files with Python already installed, you can also run the command below in PowerShell.

```powershell
.\cstart.cmd install
```

The source installer uses the same location and adds it to your user PATH. Fully reopen your terminal app, then run `cstart setup`.

On macOS or Linux, run `python3 ./cstart.py install`. CStart installs under `~/.local/bin`. If that folder is missing from PATH, the installer prints the line to add to your shell startup file. Then run `cstart setup`.

Use `--bin-dir` to choose another folder or `--no-path` to skip PATH setup. Run the installer again from a newer copy of the kit to update your installation.

## Create a project

Open a terminal in the kit folder and run the command for your platform. CStart asks for a name and destination, then prints the commands to build and test your new project.

```powershell
.\cstart.cmd new
```

```sh
python3 ./cstart.py new
```

To skip the prompts, pass the name directly, such as `new my_tool`. CStart creates `./my_tool` by default. Use `--dir "path/to/my_tool"` to choose another location. Choose a new directory and a name that starts with a letter and uses only letters, digits, underscores, or hyphens.

A new project contains a CMake file, a README, a Git ignore file, one C++ source file, and a test script. Pass `--ci` to add GitHub Actions or `--include` to add a folder for headers. If CStart is on your PATH, you can run `cstart new` from any folder.

Preview the destination and file list with `cstart new my_tool --ci --include --dry-run`.

## Build and test

Run `cstart check` from any folder. The other project commands use the current folder by default. From a parent folder, run `cstart quickstart --project ./my_tool` or pass `--project` to `build`, `test`, or `run`. Relative `--build-dir` paths start at the project folder. If CStart is outside your PATH, call the launcher from the kit by its full path. The generated README also includes direct CMake commands.

| Command | What it does |
| --- | --- |
| `setup` | Shows tool versions and checks the compiler. Use `--verbose` for paths and full output. |
| `check` | Checks whether CMake, CTest, and a C++17 toolchain work together. Use `--verbose` for full output. |
| `build` | Configures and builds the project. |
| `test` | Builds the project and runs CTest. Use `--filter REGEX` to select tests by name. |
| `quickstart` | Checks your tools, builds the project, and runs its tests. |
| `run` | Builds and launches the app. Pass app arguments after `--` and use `--target` if there are multiple executables. |

```powershell
cstart run --project ./my_tool -- "Ada Lovelace"
cstart test --project ./my_tool --filter 'greeting[.]named'
```

On Windows, CStart chooses GCC and Ninja when both are on PATH and you haven't set a compiler or generator. See the [platform setup guide](docs/setup.md) for Visual Studio and direct CMake commands. If you switch toolchains, use a fresh build directory with `--build-dir`. For setup or build errors, see [Troubleshooting](docs/troubleshooting.md).

On Windows x64, `cstart setup --install-tools` can install a portable bundle with GCC, CMake, CTest, and Ninja. It lists the tools it detects and asks before downloading or updating the bundle. [Portable toolchain options](docs/setup.md#optional-portable-toolchain-on-windows-x64)

The [customization guide](docs/customization.md) shows how to add a source file, library, or test. The [build workflow](.github/workflows/build.yml) checks the kit. The [CLI workflow](.github/workflows/cli.yml) also installs CStart and checks that it can create, build, test, and run a new project on Windows, macOS, and Linux. See the [GitHub guide](docs/github.md) for the first push and Windows release checklist.

The Windows installer bundles the Python embeddable distribution. Its license is included in the installer and shown on the wizard’s **Notices** page. [Python runtime and installer build instructions](installer/README.md)
