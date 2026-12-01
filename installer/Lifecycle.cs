using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.Win32;

internal static class Lifecycle
{
    internal const string Marker = ".wizard-managed";
    internal const string Uninstaller = "Uninstall-CStart.exe";
    internal const string Manifest = "release.files";
    private const string RegistryFolder = @"Software\Microsoft\Windows\CurrentVersion\Uninstall";
    private static readonly Regex ReleaseName = new Regex(@"^app-[0-9a-f]{32}$");
    private static readonly Regex LauncherRelease = new Regex(@"(app-[0-9a-f]{32})\\python\\python\.exe");

    internal static bool IsInstalled(string folder)
    {
        string marker = Path.Combine(folder, Marker);
        return File.Exists(marker) && File.ReadAllText(marker).Trim() == "CStart Windows Wizard";
    }

    internal static string ExistingFolder(string fallback)
    {
        if (IsInstalled(fallback)) return fallback;
        using (RegistryKey key = Registry.CurrentUser.OpenSubKey("Environment"))
        {
            string path = key == null ? "" : key.GetValue("Path", "") as string;
            foreach (string entry in (path ?? "").Split(';'))
            {
                string folder = Environment.ExpandEnvironmentVariables(entry.Trim().Trim('"'));
                if (Path.IsPathRooted(folder) && IsInstalled(folder)) return folder;
            }
        }
        return fallback;
    }

    private static string RegistryKeyFor(string folder)
    {
        using (var sha = SHA256.Create())
        {
            byte[] hash = sha.ComputeHash(Encoding.UTF8.GetBytes(folder.TrimEnd('\\').ToUpperInvariant()));
            return RegistryFolder + @"\CStart-" + BitConverter.ToString(hash, 0, 8).Replace("-", "");
        }
    }

    internal static void Register(string folder, string version)
    {
        using (RegistryKey key = Registry.CurrentUser.CreateSubKey(RegistryKeyFor(folder)))
        {
            key.SetValue("DisplayName", "CStart");
            key.SetValue("DisplayVersion", version);
            key.SetValue("Publisher", "CStart");
            key.SetValue("InstallLocation", folder);
            key.SetValue("UninstallString", "\"" + Path.Combine(folder, Uninstaller) + "\"");
            key.SetValue("NoModify", 1, RegistryValueKind.DWord);
            key.SetValue("NoRepair", 1, RegistryValueKind.DWord);
        }
    }

    private static bool IsLink(string path)
    {
        return (File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0;
    }

    internal static bool RemoveOldReleases(string folder, string active, string[] fallback)
    {
        bool complete = true;
        foreach (string release in Directory.EnumerateDirectories(folder, "app-*"))
        {
            if (Path.GetFileName(release) == active || !ReleaseName.IsMatch(Path.GetFileName(release)) || IsLink(release))
                continue;
            try { RemoveRelease(release, fallback); }
            catch (IOException) { complete = false; }
            catch (UnauthorizedAccessException) { complete = false; }
        }
        return complete;
    }

    private static void RemoveRelease(string folder, string[] fallback)
    {
        string list = Path.Combine(folder, Manifest);
        if (!File.Exists(list))
        {
            // Older wizards used these same runtime and kit paths without a manifest.
            if (!File.Exists(Path.Combine(folder, @"python\python.exe")) ||
                !File.Exists(Path.Combine(folder, @"kit\cstart.py"))) return;
            File.WriteAllLines(list, fallback);
        }
        if (IsLink(list)) return;
        var directories = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (string name in File.ReadAllLines(list))
        {
            string relative = name.Replace('/', '\\');
            string[] parts = relative.Split('\\');
            if (parts.Length < 2 || (parts[0] != "kit" && parts[0] != "python") ||
                parts.Any(part => part.Length == 0 || part == ".." || part == "." ||
                                  part.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0 ||
                                  part.EndsWith(".") || part.EndsWith(" ")))
                continue;
            string parent = folder;
            bool safe = true;
            foreach (string part in parts.Take(parts.Length - 1))
            {
                parent = Path.Combine(parent, part);
                if (!Directory.Exists(parent) || IsLink(parent)) { safe = false; break; }
                directories.Add(parent);
            }
            if (safe)
            {
                string path = Path.Combine(parent, parts.Last());
                if (File.Exists(path) && !IsLink(path)) File.Delete(path);
            }
        }
        string kit = Path.Combine(folder, "kit");
        string cache = Path.Combine(kit, "__pycache__");
        if (Directory.Exists(kit) && !IsLink(kit) && Directory.Exists(cache) && !IsLink(cache))
        {
            foreach (string file in Directory.EnumerateFiles(cache, "cstart_*.pyc"))
                if (!IsLink(file) && Regex.IsMatch(Path.GetFileName(file),
                    @"^cstart_(install|version)\.cpython-[0-9]+(\.opt-[12])?\.pyc$"))
                    File.Delete(file);
            DeleteIfEmpty(cache);
        }
        File.Delete(list);
        foreach (string directory in directories.OrderByDescending(path => path.Length))
            DeleteIfEmpty(directory);
        DeleteIfEmpty(folder);
    }

    private static void DeleteIfEmpty(string folder)
    {
        if (Directory.Exists(folder) && !Directory.EnumerateFileSystemEntries(folder).Any())
            Directory.Delete(folder);
    }

    internal static void Remove(string folder, bool changeSettings)
    {
        folder = Path.GetFullPath(folder);
        if (!IsInstalled(folder) || IsLink(folder))
            throw new InvalidOperationException("This folder is not a CStart wizard installation.");
        string launcher = Path.Combine(folder, "cstart.cmd");
        string active = File.Exists(launcher) ? LauncherRelease.Match(File.ReadAllText(launcher)).Groups[1].Value : "";
        string list = Path.Combine(folder, active, Manifest);
        if (File.Exists(launcher) && (active.Length == 0 || IsLink(launcher)))
            throw new InvalidOperationException("The CStart launcher has changed. Its files were left in place.");
        string[] fallback = active.Length != 0 && File.Exists(list) && !IsLink(list)
            ? File.ReadAllLines(list) : new string[0];
        if (!RemoveOldReleases(folder, null, fallback))
            throw new IOException("Some CStart files are in use. Close running CStart commands and try again.");
        if (changeSettings)
        {
            Setup.UpdatePath(folder, false);
            Setup.RemoveShortcut(launcher, Environment.SpecialFolder.Programs);
            Setup.RemoveShortcut(launcher, Environment.SpecialFolder.DesktopDirectory);
            Registry.CurrentUser.DeleteSubKey(RegistryKeyFor(folder), false);
        }
        File.Delete(launcher);
        File.Delete(Path.Combine(folder, Uninstaller));
        File.Delete(Path.Combine(folder, ".cleanup-pending"));
        File.Delete(Path.Combine(folder, Marker));
        DeleteIfEmpty(folder);
    }
}
