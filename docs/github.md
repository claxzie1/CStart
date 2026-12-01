# Put CStart on GitHub

Git saves snapshots of your files locally. A commit creates a snapshot, and a push copies your commits to GitHub. Start in the CStart folder in PowerShell.

## Review the first commit

If Git has no repository here yet, run `git init -b main`. Set your name and email for this repository before the first commit. Copy your GitHub-provided noreply address from **Settings → Emails** if you prefer to keep your address private.

```powershell
git config --local user.name "Your chosen name"
git config --local user.email "YOUR_GITHUB_NOREPLY_ADDRESS"
git status --short --untracked-files=all
git add .
git diff --cached --stat
git commit -m "Initial CStart project"
```

Check the file list before committing. It should include the source, docs, starter template, and workflows. Build outputs, the Python runtime archive, and local configuration belong outside the commit. [GitHub email settings](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address)

## Push to a private repository

Create a **private** repository called `CStart` on GitHub. Leave the README, license, and .gitignore options unchecked so the new repository starts empty. Copy its HTTPS URL from the quick setup screen and substitute it below.

```powershell
git remote add origin "YOUR_REPOSITORY_HTTPS_URL"
git push -u origin main
```

Follow Git's sign-in prompt if it appears. Open the repository's **Actions** tab after the push to see the Windows, macOS, and Linux jobs. [GitHub guide to importing local code](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github?platform=windows)

## Prepare the first installer release

Check the Actions results and test the installer from a fresh Windows account. Build the installer using the [Windows build instructions](../installer/README.md) and check `cstart --version` after installing it. The release tag should match the version, such as `v0.1.0`.

If you want others to use or modify CStart, choose a project license before making that release public. The installer already carries the bundled Python license. Attach only `CStart-Setup-x64.exe` to a draft release and include a short getting-started note. [GitHub licensing guide](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)
