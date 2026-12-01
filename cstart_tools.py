import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.request import Request, urlopen
import zlib


REPOSITORY = "skeeto/w64devkit"
TOOLS = ("cmake", "ctest", "g++", "ninja")
VERSION = re.compile(r"\d+\.\d+\.\d+")
USER_AGENT = {"User-Agent": "CStart"}


def available():
    return os.name == "nt" and platform.machine().lower() in ("amd64", "x86_64")


def toolchain_root():
    override = os.environ.get("CSTART_TOOLCHAIN_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return Path(os.environ["LOCALAPPDATA"]) / "CStartTools"


def version_key(version):
    return tuple(map(int, version.split(".")))


def managed_bin(root):
    if not root.is_dir():
        return None
    versions = sorted(
        (path for path in root.iterdir()
         if VERSION.fullmatch(path.name) and (path / ".cstart-toolchain").is_file()),
        key=lambda path: version_key(path.name), reverse=True,
    )
    return next(
        (path / "bin" for path in versions if all(
            (path / "bin" / (tool + ".exe")).is_file() for tool in TOOLS
        )),
        None,
    )


def with_tools(env, bin_dir):
    result = env.copy()
    result["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
    result.update(CMAKE_GENERATOR="Ninja", CXX="g++")
    return result


def inventory(env, verbose=False):
    names = TOOLS + ("clang++", "cl", "make")
    print("Tools on CStart's PATH:")
    for name in names:
        program = shutil.which(name, path=env.get("PATH"))
        if not program:
            print(f"  {name:<8} not found")
            continue
        try:
            result = subprocess.run(
                [program] if name == "cl" else [program, "--version"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                errors="replace", timeout=5, stdin=subprocess.DEVNULL, env=env,
            )
            description = next((line.strip() for line in result.stdout.splitlines() if line.strip()), "")
        except (OSError, subprocess.TimeoutExpired):
            description = ""
        match = re.search(r"\b\d+\.\d+(?:\.\d+)*\b", description)
        version = match.group() if match else "version unavailable"
        print(f"  {name:<8} {version}")
        if verbose:
            print(f"           {program}\n           {description or 'version unavailable'}")


def latest_release():
    url = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
    with urlopen(Request(url, headers=USER_AGENT), timeout=20) as response:
        release = json.load(response)
    tag = release.get("tag_name", "")
    if not tag.startswith("v") or not VERSION.fullmatch(tag[1:]):
        raise ValueError("The publisher did not report a supported w64devkit version.")
    name = f"w64devkit-x64-{tag[1:]}.7z.exe"
    expected_url = f"https://github.com/{REPOSITORY}/releases/download/{tag}/{name}"
    for asset in release.get("assets", []):
        digest = asset.get("digest") or ""
        size = asset.get("size", 0)
        if (asset.get("name") == name and asset.get("browser_download_url") == expected_url
                and re.fullmatch(r"sha256:[a-f0-9]{64}", digest)
                and isinstance(size, int) and size > 0):
            return tag[1:], expected_url, size, digest.split(":")[1]
    raise ValueError("The publisher did not provide a Windows x64 download with a SHA-256 checksum.")


def download(url, output, size, expected_hash):
    digest = hashlib.sha256()
    received = 0
    with urlopen(Request(url, headers=USER_AGENT), timeout=30) as response, output.open("wb") as file:
        for chunk in iter(lambda: response.read(1024 * 1024), b""):
            received += len(chunk)
            if received > size:
                raise ValueError("The download exceeded the published file size.")
            digest.update(chunk)
            file.write(chunk)
    if received != size or digest.hexdigest() != expected_hash:
        raise ValueError("The download does not match the publisher's file size and SHA-256.")


def extract(package, work):
    # The publisher ships a 7-Zip archive with a self-extracting Windows stub.
    # Read the archive with Windows tar rather than starting the stub.
    archive = work / "toolchain.7z"
    with package.open("rb") as source:
        prefix = source.read(1024 * 1024)
        offset = prefix.find(b"7z\xbc\xaf\x27\x1c")
        while offset >= 0:
            header = prefix[offset:offset + 32]
            if len(header) == 32 and zlib.crc32(header[12:32]) == int.from_bytes(header[8:12], "little"):
                break
            offset = prefix.find(b"7z\xbc\xaf\x27\x1c", offset + 1)
        if offset < 0:
            raise ValueError("The verified package does not contain a readable 7-Zip archive.")
        source.seek(offset)
        with archive.open("wb") as file:
            shutil.copyfileobj(source, file)
    destination = work / "extracted"
    destination.mkdir()
    tar = Path(os.environ["SystemRoot"]) / "System32" / "tar.exe"
    if not tar.is_file():
        raise ValueError("Windows tar.exe is required to extract this portable toolchain.")
    if subprocess.run([str(tar), "-xf", str(archive), "-C", str(destination)]).returncode:
        raise ValueError("Windows could not extract the verified toolchain archive.")
    for folder in (destination, destination / "w64devkit"):
        if all((folder / "bin" / (tool + ".exe")).is_file() for tool in TOOLS):
            return folder
    raise ValueError("The downloaded bundle does not contain GCC, Ninja, CMake, and CTest.")


def manage(install, limit_mb, verify):
    if not available():
        raise ValueError("Portable installation and update checks are supported on Windows x64. "
                         "Use your system's tool installation instructions on this machine.")
    root = toolchain_root()
    current = managed_bin(root)
    version, url, size, digest = latest_release()
    if current:
        installed = current.parent.name
        if version_key(installed) >= version_key(version):
            print(f"Managed w64devkit {installed} is up to date.")
            return
        print(f"Update available for managed w64devkit: {installed} → {version}.")
    else:
        print(f"No CStart-managed toolchain found. Portable w64devkit {version} is available.")
    print("Tools installed separately are maintained by their original installer.")
    if not install:
        print("Run cstart setup --install-tools to review and approve the download.")
        return
    target = root / version
    if target.exists() or target.is_symlink():
        raise ValueError(f"{target} already exists. Choose a different CSTART_TOOLCHAIN_DIR.")
    print(f"Download: {size / 1_000_000:.1f} MB. Destination: {target}", flush=True)
    print("The extracted tools take additional disk space. CStart adds them to its own process PATH.")
    if size > limit_mb * 1_000_000:
        raise ValueError(f"The download exceeds your {limit_mb} MB limit.")
    if not sys.stdin.isatty() or input("Continue with this download? [y/N] ").strip().lower() not in ("y", "yes"):
        print("Skipped toolchain download.")
        return
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".staging-", dir=root) as directory:
        work = Path(directory)
        package = work / "download.exe"
        print("Downloading and verifying the portable toolchain...", flush=True)
        download(url, package, size, digest)
        folder = extract(package, work)
        if verify(folder / "bin"):
            raise ValueError("The new toolchain did not pass the build check. Existing tools are still available.")
        (folder / ".cstart-toolchain").touch()
        folder.rename(target)
    print(f"Installed w64devkit {version} in {target}.", flush=True)
