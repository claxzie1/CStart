import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from cstart_version import VERSION
import cstart_tools


ROOT = Path(__file__).resolve().parent
CREATOR = ROOT / "scripts" / "new-project.cmake"
WIZARD_LAUNCHER = os.environ.get("CSTART_WIZARD_LAUNCHER")


def require_tool(name, env):
    executable = shutil.which(name, path=env.get("PATH"))
    if not executable:
        raise ValueError(
            f"{name} is missing from PATH. Install CMake 3.24 or newer "
            f"with CTest, then reopen your terminal. See {ROOT / 'docs' / 'setup.md'}."
        )
    return executable


def setup(args):
    print(f"Python {sys.version.split()[0]}", flush=True)
    guide = ROOT / "docs" / "setup.md"
    if not CREATOR.is_file() or not (ROOT / "scripts" / "check-setup.cmake").is_file():
        raise ValueError(f"CStart's files are incomplete at {ROOT}. Reinstall from a complete copy.")
    if args.verbose:
        print(f"Python: {sys.executable}\nCStart files: {ROOT}\nSetup instructions: {guide}", flush=True)

    if args.toolchain_dir:
        os.environ["CSTART_TOOLCHAIN_DIR"] = str(Path(args.toolchain_dir).expanduser().resolve())
    env = toolchain_env()
    cstart_tools.inventory(env, args.verbose)
    if args.install_tools or args.check_updates:
        def verify(bin_dir):
            candidate = cstart_tools.with_tools(os.environ, bin_dir)
            return check(require_tool("cmake", candidate), candidate, args.verbose)

        cstart_tools.manage(args.install_tools, args.download_limit_mb, verify)
        env = toolchain_env()

    programs = {}
    for tool in ("cmake", "ctest"):
        program = shutil.which(tool, path=env.get("PATH"))
        if not program:
            print(f"FAIL  {tool} is missing from PATH.", file=sys.stderr)
            continue
        version = subprocess.run([program, "--version"], env=env, capture_output=True, text=True)
        match = re.match(r"\w+ version (\d+)\.(\d+)", version.stdout)
        if version.returncode or match is None or tuple(map(int, match.groups())) < (3, 24):
            print(f"FAIL  {tool} at {program} must be version 3.24 or newer.", file=sys.stderr)
            continue
        programs[tool] = program
    if len(programs) != 2:
        print(f"Install CMake with CTest and reopen your terminal. https://cmake.org/download/ See {guide}.",
              file=sys.stderr)
        return 1
    status = check(programs["cmake"], env, args.verbose, summary=True)
    if status == 0:
        print("Setup complete. Run cstart new my_app to create a project.")
    return status


def project_folder(value):
    project = Path(value).resolve()
    if project.name == "CMakeLists.txt" and project.is_file():
        raise ValueError(f"Pass its containing folder instead: --project \"{project.parent}\"")
    if not project.is_dir():
        raise ValueError(f"Project folder does not exist: {project}. Check the path passed to --project.")
    if not (project / "CMakeLists.txt").is_file():
        raise ValueError(
            f"No CMakeLists.txt in {project}. Enter a CMake project folder or use "
            '--project "./my_app" with the folder that contains CMakeLists.txt.'
        )
    return project


def toolchain_env():
    env = os.environ.copy()
    if cstart_tools.available() and not env.get("CMAKE_GENERATOR") and not env.get("CXX"):
        managed = cstart_tools.managed_bin(cstart_tools.toolchain_root())
        if managed:
            env = cstart_tools.with_tools(env, managed)
    if (
        os.name == "nt"
        and not env.get("CMAKE_GENERATOR")
        and not env.get("CXX")
        and shutil.which("g++")
        and shutil.which("ninja")
    ):
        env.update(CMAKE_GENERATOR="Ninja", CXX="g++")
    env.setdefault("CMAKE_BUILD_TYPE", "Debug")
    return env


def check(cmake, env, verbose=False, project=None, summary=False):
    probe = ROOT / "scripts" / "check-setup.cmake"
    require_tool("ctest", env)
    print("Checking the C++ toolchain...", flush=True)
    with tempfile.TemporaryDirectory(prefix="cstart-check-") as build_dir:
        result = subprocess.run(
            [cmake, f"-DPROBE_BUILD_DIR={build_dir}", "-P", str(probe)],
            env=env,
            cwd=project,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        )
    if verbose or result.returncode:
        print(result.stdout, end="", flush=True)
    else:
        for line in result.stdout.splitlines():
            if not summary and line.startswith(("-- CMake ", "-- Generator: ", "-- C++ compiler: ")):
                print(line[3:])
        print("PASS  CMake and CTest found. A C++17 program compiled and linked.", flush=True)
    if result.returncode:
        if "Could not find the compiler specified" in result.stdout:
            print("Check that CXX names an installed compiler on PATH.", file=sys.stderr)
        if "CMAKE_MAKE_PROGRAM" in result.stdout:
            print("Install the build tool for your CMake generator and put it on PATH.", file=sys.stderr)
        print(
            f"FAIL  Setup check failed. See {ROOT / 'docs' / 'setup.md'} "
            "for compiler and build tool installation.",
            file=sys.stderr,
        )
    return result.returncode


def configure_project(project, cmake, env, build_dir, config):
    configure = [cmake, "-S", str(project), "-B", str(build_dir)]
    if config is not None:
        configure.append(f"-DCMAKE_BUILD_TYPE={config}")
    return subprocess.run(configure, env=env, cwd=project).returncode


def build(project, cmake, env, build_dir, config, target=None):
    command = [cmake, "--build", str(build_dir), "--config", config or "Debug"]
    if target is not None:
        command.extend(["--target", target])
    return subprocess.run(command, env=env, cwd=project).returncode


def executable_target(build_dir, config, requested):
    reply = build_dir / ".cmake" / "api" / "v1" / "reply"

    def read_json(path):
        return json.loads(path.read_text(encoding="utf-8"))

    index = max(reply.glob("index-*.json"), default=None)
    if index is None:
        raise ValueError(f"CMake did not report build targets in {build_dir}.")
    model = read_json(reply / read_json(index)["reply"]["codemodel-v2"]["jsonFile"])
    configs = model["configurations"]
    if len(configs) == 1:
        selected = configs[0]
    else:
        selected = next((item for item in configs if item["name"].lower() == config.lower()), None)
        if selected is None:
            choices = ", ".join(item["name"] for item in configs)
            raise ValueError(f"Unknown configuration {config!r}. Available configurations: {choices}.")

    executables = {}
    for entry in selected["targets"]:
        target = read_json(reply / entry["jsonFile"])
        if target["type"] != "EXECUTABLE":
            continue
        for artifact in target.get("artifacts", []):
            path = Path(artifact["path"])
            if path.name == target.get("nameOnDisk"):
                executables[target["name"]] = build_dir / path
                break

    if requested is None and len(executables) == 1:
        requested = next(iter(executables))
    if requested not in executables:
        if not executables:
            raise ValueError("This project has no executable CMake targets.")
        choices = ", ".join(sorted(executables))
        raise ValueError(f"Choose an executable with --target. Available targets: {choices}.")
    return requested, executables[requested]


def new_project(args, cmake, env):
    name = args.name
    destination = args.directory
    if name is None:
        if not sys.stdin.isatty():
            raise ValueError("Pass a project name when running without an interactive terminal.")
        name = input("Project name: ").strip()
        if not name:
            raise ValueError("Enter a project name.")
        if destination is None:
            destination = input(f"Destination [./{name}]: ").strip() or name

    output = Path(destination if destination is not None else name).absolute()
    result = subprocess.run(
        [cmake, f"-DNAME={name}", f"-DDESTINATION={output}",
         f"-DWITH_CI={int(args.ci)}", f"-DWITH_INCLUDE={int(args.include)}",
         f"-DDRY_RUN={int(args.dry_run)}",
         "-P", str(CREATOR)], env=env
    )
    if result.returncode == 0 and not args.dry_run:
        if os.name == "nt":
            folder = "'" + str(output).replace("'", "''") + "'"
            enter = f"Set-Location -LiteralPath {folder}"
            command = "cstart"
            launcher_path = Path(WIZARD_LAUNCHER) if WIZARD_LAUNCHER else ROOT / "cstart.cmd"
            launcher_folder = (
                ROOT.parent if (ROOT / "cstart-managed").is_file() else launcher_path.parent
            )
            installed = os.path.normcase(str(launcher_folder))
            if installed not in {os.path.normcase(os.path.normpath(p)) for p in os.get_exec_path()}:
                launcher = str(launcher_path).replace("'", "''")
                command = f"& '{launcher}'"
        else:
            enter = "cd " + shlex.quote(str(output))
            command = "python3 " + shlex.quote(str(ROOT / "cstart.py"))
        print(f"\nNext steps:\n  {enter}\n  {command} quickstart")
    return result.returncode


def main():
    if sys.version_info < (3, 8):
        print("CStart requires Python 3.8 or newer. https://www.python.org/downloads/", file=sys.stderr)
        return 1
    parser = argparse.ArgumentParser(prog="cstart", description="Create and build C++ projects.")
    parser.add_argument("--version", action="version", version=f"CStart {VERSION}")
    commands = parser.add_subparsers(dest="command")
    if CREATOR.is_file():
        new = commands.add_parser("new", help="Create a starter project")
        new.add_argument("name", nargs="?", help="Project name (omit to be prompted)")
        new.add_argument("--dir", dest="directory", help="New directory for the project")
        new.add_argument("--ci", action="store_true", help="Add a GitHub Actions workflow")
        new.add_argument("--include", action="store_true", help="Add an include folder for headers")
        new.add_argument("--dry-run", action="store_true", help="Preview the files without creating them")
    checker = commands.add_parser("check", help="Check the C++ toolchain")
    checker.add_argument("--verbose", "-v", action="store_true", help="Show full CMake output")
    setup_parser = commands.add_parser("setup", help="Verify CStart and its prerequisites")
    setup_parser.add_argument("--verbose", "-v", action="store_true", help="Show full CMake output")
    setup_parser.add_argument("--install-tools", action="store_true",
                              help="Offer to install or update the portable Windows x64 toolchain")
    setup_parser.add_argument("--check-updates", action="store_true",
                              help="Check for a newer portable Windows x64 toolchain")
    setup_parser.add_argument("--toolchain-dir", help="Choose the folder for managed tool versions")
    setup_parser.add_argument("--download-limit-mb", type=int, default=500,
                              help="Maximum toolchain download size in MB (default: 500)")
    if CREATOR.is_file() and not WIZARD_LAUNCHER:
        installer = commands.add_parser("install", help="Install CStart for your user account")
        installer.add_argument("--bin-dir", help="Choose the install folder")
        installer.add_argument("--no-path", action="store_true", help="Skip PATH setup")
    for name, description in (
        ("build", "Configure and build the current project"),
        ("test", "Build the current project and run its tests"),
        ("quickstart", "Check, build, and test the current project"),
        ("run", "Build and run an executable"),
    ):
        command = commands.add_parser(name, help=description)
        command.add_argument("--build-dir", default="build", help="Build directory (default: build)")
        command.add_argument("--config", help="Build configuration (defaults to Debug for new builds)")
        command.add_argument("--project", default=".", help="Project folder (default: current folder)")
        if name in ("test", "quickstart"):
            command.add_argument("--filter", metavar="REGEX", help="Run tests whose names match this pattern")
        if name == "run":
            command.add_argument("--target", help="CMake target to run when the project has multiple executables")
            command.epilog = "Pass arguments to the app after -- (example: cstart run -- Ada)."
    cli_args = sys.argv[1:]
    app_args = []
    if cli_args[:1] == ["run"] and "--" in cli_args:
        separator = cli_args.index("--")
        cli_args, app_args = cli_args[:separator], cli_args[separator + 1:]
    args = parser.parse_args(cli_args)
    if args.command is None:
        parser.print_help()
        return 0

    try:
        if args.command == "setup":
            if args.download_limit_mb <= 0:
                raise ValueError("--download-limit-mb must be positive.")
            return setup(args)
        if args.command == "install":
            from cstart_install import install

            return install(ROOT, args.bin_dir, args.no_path)
        env = toolchain_env()
        cmake = require_tool("cmake", env)
        if args.command == "new":
            return new_project(args, cmake, env)
        if args.command == "check":
            return check(cmake, env, args.verbose)
        project = project_folder(args.project)
        ctest = require_tool("ctest", env) if args.command in ("test", "quickstart") else None
        if args.command == "quickstart":
            status = check(cmake, env, project=project)
            if status:
                return status
        build_dir = project / args.build_dir
        if args.command == "run":
            query = build_dir / ".cmake" / "api" / "v1" / "query"
            query.mkdir(parents=True, exist_ok=True)
            (query / "codemodel-v2").touch()
        status = configure_project(project, cmake, env, build_dir, args.config)
        if status:
            return status
        if args.command == "run":
            target, executable = executable_target(build_dir, args.config or "Debug", args.target)
            status = build(project, cmake, env, build_dir, args.config, target)
            if status:
                return status
            return subprocess.run([str(executable), *app_args], env=env, cwd=project).returncode
        status = build(project, cmake, env, build_dir, args.config)
        if status or ctest is None:
            return status
        command = [ctest, "--test-dir", str(build_dir), "-C", args.config or "Debug",
                   "--output-on-failure", "--no-tests=error"]
        if args.filter is not None:
            command.extend(["-R", args.filter])
        return subprocess.run(command, env=env, cwd=project).returncode
    except (OSError, ValueError, EOFError) as error:
        print(f"FAIL  {str(error) or 'No input received.'}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
