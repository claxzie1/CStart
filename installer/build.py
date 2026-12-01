"""Build the offline x64 Windows wizard from a verified Python runtime zip."""

import hashlib
import os
from pathlib import Path
import subprocess
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cstart_install import FILES
from cstart_version import VERSION

PYTHON_SHA256 = "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38"


def main(runtime):
    if hashlib.sha256(runtime.read_bytes()).hexdigest() != PYTHON_SHA256:
        raise SystemExit("The runtime must be the official Python 3.13.17 Windows x64 embeddable ZIP.")
    output = ROOT / "build" / "installer"
    output.mkdir(parents=True, exist_ok=True)
    payload = output / "payload.zip"
    with zipfile.ZipFile(runtime) as python, zipfile.ZipFile(
        payload, "w", compression=zipfile.ZIP_DEFLATED
    ) as bundle:
        for item in python.infolist():
            contents = python.read(item)
            if item.filename.endswith("._pth"):
                contents += b"\n../kit\n"
            bundle.writestr("python/" + item.filename, contents)
        for name in FILES:
            bundle.write(ROOT / name, "kit/" + name)

    compiler = Path(os.environ["WINDIR"]) / r"Microsoft.NET\Framework64\v4.0.30319\csc.exe"
    executable = output / "CStart-Setup-x64.exe"
    uninstaller = output / "Uninstall-CStart.exe"
    release_file = output / "ReleaseVersion.cs"
    release_file.write_text(
        'internal static class ReleaseVersion { internal const string Value = "' + VERSION + '"; }\n',
        encoding="utf-8",
    )
    common = [
        str(compiler), "/nologo", "/target:winexe", "/platform:x64",
        "/reference:System.IO.Compression.dll,System.IO.Compression.FileSystem.dll",
    ]
    sources = [str(release_file)] + [
        str(ROOT / "installer" / source) for source in ("Setup.cs", "Wizard.cs", "Lifecycle.cs")
    ]
    subprocess.run(
        [*common, "/main:Uninstall", f"/out:{uninstaller}", *sources,
         str(ROOT / "installer" / "Uninstall.cs")],
        check=True,
    )
    subprocess.run(
        [*common,
         f"/resource:{payload},CStart.Payload", f"/out:{executable}",
         f"/resource:{uninstaller},CStart.Uninstaller", *sources],
        check=True,
    )
    print(executable)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python installer/build.py path/to/python-3.13.17-embed-amd64.zip")
    main(Path(sys.argv[1]))
