import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory(prefix="cstart-cli-") as directory:
        work = Path(directory)
        bin_dir = work / "installed tools"
        subprocess.run(
            [sys.executable, str(ROOT / "cstart.py"), "install", "--bin-dir", str(bin_dir), "--no-path"],
            cwd=work, check=True,
        )
        launcher = bin_dir / ("cstart.cmd" if os.name == "nt" else "cstart")
        environment = dict(os.environ, PATH=str(bin_dir) + os.pathsep + os.environ["PATH"])

        def cli(*arguments, success=True):
            result = subprocess.run(
                [str(launcher), *arguments], cwd=work, env=environment,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
            )
            print(result.stdout, end="", flush=True)
            if (result.returncode == 0) != success:
                raise RuntimeError(f"Unexpected exit code {result.returncode} for {arguments}.")
            return result.stdout

        cli("setup")
        project = "generated project"
        preview = cli("new", "SmokeApp", "--dir", project, "--include", "--ci", "--dry-run")
        if (work / project).exists() or ".github/workflows/build.yml" not in preview:
            raise RuntimeError("The preview should report optional files without creating anything.")
        cli("new", "SmokeApp", "--dir", project)
        files = {
            entry.relative_to(work / project).as_posix()
            for entry in (work / project).rglob("*") if entry.is_file()
        }
        if files != {"CMakeLists.txt", "README.md", ".gitignore", "src/main.cpp", "tests/check-output.cmake"}:
            raise RuntimeError(f"Unexpected starter files: {sorted(files)}")
        diagnostic = cli("quickstart", "--project", ".", success=False)
        if "No CMakeLists.txt" not in diagnostic or "--project" not in diagnostic:
            raise RuntimeError("The CLI should explain how to select a project.")
        cli("quickstart", "--project", project)
        output = cli("run", "--project", project, "--", "Ada Lovelace")
        if "Hello, Ada Lovelace!" not in output:
            raise RuntimeError("The generated executable did not receive its argument.")


if __name__ == "__main__":
    main()
