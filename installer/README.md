# Build the Windows wizard

Download the Windows x64 embeddable ZIP for Python 3.13.17. The build script checks its SHA-256 against the publisher's checksum and includes the runtime license in the installer. [Python 3.13.17 files](https://www.python.org/downloads/release/python-31317/#files)

From the repository on Windows, run this with Python installed.

```powershell
python installer/build.py path/to/python-3.13.17-embed-amd64.zip
```

The script uses the Windows .NET Framework compiler and writes `build/installer/CStart-Setup-x64.exe`. The built installer can run offline.

For an isolated smoke test, launch the executable with `--quiet --no-path --dir` followed by a temporary folder. Then use that folder's `cstart.cmd` to check the installed CLI.
