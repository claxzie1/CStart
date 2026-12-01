using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Win32;

internal static class Setup
{
    internal static string UserFolder
    {
        get { return Environment.GetFolderPath(Environment.SpecialFolder.UserProfile); }
    }

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    private static extern IntPtr SendMessageTimeout(IntPtr window, uint message, UIntPtr wParam,
        string lParam, uint flags, uint timeout, out UIntPtr result);

    internal static string ValidateFolder(string folder)
    {
        if (String.IsNullOrWhiteSpace(folder) || !Path.IsPathRooted(folder) ||
            Path.GetPathRoot(folder).Length < 3)
            throw new InvalidOperationException("Enter a full folder path or choose Browse.");
        folder = Path.GetFullPath(folder);
        if (folder.IndexOf(';') >= 0 || folder.IndexOf('%') >= 0)
            throw new InvalidOperationException("The install folder cannot contain semicolons or percent signs.");
        if (File.Exists(folder))
            throw new InvalidOperationException("The path is a file. Choose an install folder.");
        string launcher = Path.Combine(folder, "cstart.cmd");
        string marker = Path.Combine(folder, ".wizard-managed");
        if (File.Exists(launcher) && !File.Exists(marker) &&
            !File.Exists(Path.Combine(folder, @".cstart-kit\cstart-managed")))
            throw new InvalidOperationException("That folder already contains a different cstart.cmd.");
        return folder;
    }

    internal static string Install(string folder, bool addPath, bool register = true)
    {
        folder = ValidateFolder(folder);
        string launcher = Path.Combine(folder, "cstart.cmd");
        string marker = Path.Combine(folder, ".wizard-managed");
        Directory.CreateDirectory(folder);
        string versionFolder = "app-" + Guid.NewGuid().ToString("N");
        string versionPath = Path.Combine(folder, versionFolder);
        Directory.CreateDirectory(versionPath);
        string[] entries;
        using (Stream payload = typeof(Setup).Assembly.GetManifestResourceStream("CStart.Payload"))
        using (var zip = new ZipArchive(payload, ZipArchiveMode.Read))
        {
            zip.ExtractToDirectory(versionPath);
            entries = zip.Entries.Select(entry => entry.FullName).ToArray();
        }
        File.WriteAllLines(Path.Combine(versionPath, Lifecycle.Manifest), entries);

        string temporaryUninstaller = Path.Combine(versionPath, Lifecycle.Uninstaller);
        using (Stream resource = typeof(Setup).Assembly.GetManifestResourceStream("CStart.Uninstaller"))
        using (Stream file = File.Create(temporaryUninstaller))
            resource.CopyTo(file);
        ReplaceFile(temporaryUninstaller, Path.Combine(folder, Lifecycle.Uninstaller));

        string temporaryLauncher = Path.Combine(versionPath, "launcher.cmd");
        File.WriteAllText(temporaryLauncher, "@echo off\r\nsetlocal\r\n" +
            "set \"CSTART_WIZARD_LAUNCHER=%~f0\"\r\n" +
            "\"%~dp0" + versionFolder + "\\python\\python.exe\" -B \"%~dp0" +
            versionFolder + "\\kit\\cstart.py\" %*\r\nexit /b %errorlevel%\r\n");
        File.WriteAllText(marker, "CStart Windows Wizard\r\n");
        ReplaceFile(temporaryLauncher, launcher);
        if (addPath)
            UpdatePath(folder, true);
        if (register)
            Lifecycle.Register(folder, ReleaseVersion.Value);
        string pending = Path.Combine(folder, ".cleanup-pending");
        if (Lifecycle.RemoveOldReleases(folder, versionFolder, entries))
            File.Delete(pending);
        else
            File.WriteAllText(pending, "Close open CStart commands and rerun setup to remove old files.");
        return launcher;
    }

    private static void ReplaceFile(string temporary, string destination)
    {
        if (File.Exists(destination))
            File.Replace(temporary, destination, null);
        else
            File.Move(temporary, destination);
    }

    internal static string PythonLicense()
    {
        using (Stream payload = Assembly.GetExecutingAssembly().GetManifestResourceStream("CStart.Payload"))
        using (var zip = new ZipArchive(payload, ZipArchiveMode.Read))
        using (var reader = new StreamReader(zip.GetEntry("python/LICENSE.txt").Open()))
            return reader.ReadToEnd();
    }

    private static ProcessStartInfo SetupTerminal(string launcher)
    {
        string shell = Path.Combine(Environment.SystemDirectory, @"WindowsPowerShell\v1.0\powershell.exe");
        string command = "& '" + launcher.Replace("'", "''") + "' setup";
        string arguments = "-NoLogo -NoExit -Command \"" + command + "\"";
        return new ProcessStartInfo(shell, arguments) { WorkingDirectory = UserFolder };
    }

    internal static void OpenCheck(string launcher)
    {
        Process.Start(SetupTerminal(launcher));
    }

    internal static void CreateShortcut(string launcher, Environment.SpecialFolder location)
    {
        SetShortcut(launcher, location, true);
    }

    internal static void RemoveShortcut(string launcher, Environment.SpecialFolder location)
    {
        SetShortcut(launcher, location, false);
    }

    private static void SetShortcut(string launcher, Environment.SpecialFolder location, bool create)
    {
        string directory = Environment.GetFolderPath(location);
        if (String.IsNullOrEmpty(directory) && !create) return;
        if (String.IsNullOrEmpty(directory))
            throw new InvalidOperationException("Windows could not find the shortcut folder.");
        string linkPath = Path.Combine(directory, "CStart Setup Check.lnk");
        if (!create && !File.Exists(linkPath)) return;
        ProcessStartInfo terminal = SetupTerminal(launcher);
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        try
        {
            dynamic shortcut = shell.CreateShortcut(linkPath);
            try
            {
                if (File.Exists(linkPath) && ((string)shortcut.Arguments != terminal.Arguments ||
                    !String.Equals((string)shortcut.TargetPath, terminal.FileName, StringComparison.OrdinalIgnoreCase)))
                {
                    if (!create) return;
                    throw new InvalidOperationException("A different shortcut already uses that name.");
                }
                if (!create) { File.Delete(linkPath); return; }
                shortcut.TargetPath = terminal.FileName;
                shortcut.Arguments = terminal.Arguments;
                shortcut.WorkingDirectory = terminal.WorkingDirectory;
                shortcut.Description = "Check your CStart and C++ tools";
                shortcut.Save();
            }
            finally { Marshal.FinalReleaseComObject(shortcut); }
        }
        finally { Marshal.FinalReleaseComObject(shell); }
    }

    internal static void UpdatePath(string folder, bool add)
    {
        using (RegistryKey key = Registry.CurrentUser.CreateSubKey("Environment"))
        {
            object value = key.GetValue("Path", null, RegistryValueOptions.DoNotExpandEnvironmentNames);
            string oldPath = value as string;
            if (value != null && oldPath == null)
                throw new InvalidOperationException("Windows user PATH is not a text value.");
            RegistryValueKind kind = value == null ? RegistryValueKind.ExpandString : key.GetValueKind("Path");
            string[] entries = (oldPath ?? "").Split(new[] {';'}, StringSplitOptions.RemoveEmptyEntries);
            var updated = new System.Collections.Generic.List<string>();
            if (add) updated.Add(folder);
            foreach (string entry in entries)
                if (!String.Equals(Environment.ExpandEnvironmentVariables(entry.Trim().Trim('"')).TrimEnd('\\'),
                                   folder.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase))
                    updated.Add(entry);
            string newPath = String.Join(";", updated);
            if (newPath == oldPath) return;
            key.SetValue("Path", newPath, kind);
        }
        UIntPtr result;
        SendMessageTimeout(new IntPtr(0xffff), 0x001a, UIntPtr.Zero, "Environment", 0x0002, 1000, out result);
    }

    [STAThread]
    private static int Main(string[] args)
    {
        string folder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "CStart");
        if (args.Length != 0)
        {
            if (args.Length != 4 || args[0] != "--quiet" || args[1] != "--no-path" || args[2] != "--dir")
                return 2;
            try { Install(args[3], false, false); return 0; }
            catch (Exception error) { Console.Error.WriteLine(error.Message); return 1; }
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Wizard(Lifecycle.ExistingFolder(folder)));
        return 0;
    }
}

