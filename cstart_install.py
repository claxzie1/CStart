import os
from pathlib import Path
import shlex
import tempfile


PAYLOAD = ".cstart-kit"
MARKER = "cstart-managed"
FILES = (
    "cstart.py",
    "cstart.cmd",
    "cstart_install.py",
    "cstart_tools.py",
    "cstart_version.py",
    "scripts/check-setup.cmake",
    "scripts/new-project.cmake",
    "scripts/toolchain/CMakeLists.txt",
    "scripts/toolchain/main.cpp",
    "templates/minimal/CMakeLists.txt",
    "templates/minimal/src/main.cpp",
    "templates/minimal/tests/check-output.cmake",
    "docs/setup.md",
    "docs/troubleshooting.md",
    "docs/project-readme.md.in",
    ".github/workflows/build.yml",
)


def write_file(path, contents, executable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        temporary.write_bytes(contents)
        if executable:
            temporary.chmod(0o755)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def add_windows_user_path(directory):
    import ctypes
    import winreg

    def normalize(entry):
        return os.path.normcase(os.path.normpath(os.path.expandvars(entry.strip('"'))))

    with winreg.CreateKeyEx(
        winreg.HKEY_CURRENT_USER, "Environment", access=winreg.KEY_READ | winreg.KEY_SET_VALUE
    ) as key:
        try:
            old_path, value_type = winreg.QueryValueEx(key, "Path")
        except FileNotFoundError:
            old_path, value_type = "", winreg.REG_EXPAND_SZ
        if value_type not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
            raise ValueError("Your Windows user PATH has an unexpected registry value type.")
        entries = [entry for entry in old_path.split(";") if entry]
        entries = [entry for entry in entries if normalize(entry) != normalize(str(directory))]
        new_path = ";".join([str(directory), *entries])
        if new_path == old_path:
            return
        winreg.SetValueEx(key, "Path", 0, value_type, new_path)

    # Tell Explorer about the change so new windows can inherit it.
    ctypes.windll.user32.SendMessageTimeoutW(
        0xFFFF, 0x001A, 0, ctypes.c_wchar_p("Environment"), 0x0002, 1000, None
    )


def install(source, bin_dir=None, no_path=False):
    windows = os.name == "nt"
    if bin_dir is None:
        bin_dir = (
            Path(os.environ["LOCALAPPDATA"]) / "CStart"
            if windows
            else Path.home() / ".local" / "bin"
        )
    bin_dir = Path(bin_dir).expanduser().resolve()
    if any(character in str(bin_dir) for character in ("\n", "\r", os.pathsep)):
        raise ValueError("The install folder cannot contain a newline or the PATH separator.")

    payload = bin_dir / PAYLOAD
    launcher = bin_dir / ("cstart.cmd" if windows else "cstart")
    marker = payload / MARKER
    if payload.is_symlink() or (payload.exists() and not marker.is_file()):
        raise ValueError(f"{payload} already exists and is not managed by CStart.")
    if launcher.is_symlink() or (launcher.exists() and not marker.is_file()):
        raise ValueError(f"{launcher} already exists and is not managed by CStart.")

    # Read the complete kit first so a missing source file can't interrupt an update.
    files = {name: (source / name).read_bytes() for name in FILES}
    if windows:
        launcher_contents = files["cstart.cmd"].replace(
            b"%~dp0cstart.py", b"%~dp0.cstart-kit\\cstart.py"
        )
    else:
        script = shlex.quote(str(payload / "cstart.py"))
        launcher_contents = f'#!/bin/sh\nexec python3 {script} "$@"\n'.encode("utf-8")

    if not marker.is_file():
        payload.mkdir(parents=True)
        write_file(marker, b"CStart installation\n")
    for name, contents in files.items():
        write_file(payload / name, contents)
    write_file(launcher, launcher_contents, executable=not windows)

    print(f"Installed CStart at {launcher}", flush=True)
    if windows and not no_path:
        add_windows_user_path(bin_dir)
        print("Saved to your Windows user PATH. Reopen your terminal app, then run cstart setup.")
    elif not windows and not no_path and str(bin_dir) not in os.get_exec_path():
        print(f'Add the launcher to this shell with export PATH={shlex.quote(str(bin_dir))}:"$PATH"')
        print("Save that line in your shell startup file to use cstart in future sessions.")
    else:
        print("Run cstart setup once the launcher folder is on PATH.")
    return 0
