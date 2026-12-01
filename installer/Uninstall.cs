using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class Uninstall
{
    [STAThread]
    private static int Main(string[] args)
    {
        bool quiet = Array.IndexOf(args, "--quiet") >= 0;
        try
        {
            if (args.Length >= 3 && args[0] == "--worker")
            {
                try
                {
                    using (Process parent = Process.GetProcessById(Int32.Parse(args[2])))
                        parent.WaitForExit();
                }
                catch (ArgumentException) { }
                Lifecycle.Remove(args[1], !quiet);
                if (!quiet)
                    MessageBox.Show("CStart was removed. Reopen any open terminals to refresh PATH.", "CStart Uninstall");
                return 0;
            }

            if (args.Length != 0 && !(args.Length == 1 && quiet)) return 2;
            string executable = typeof(Uninstall).Assembly.Location;
            string folder = Path.GetDirectoryName(executable);
            if (!Lifecycle.IsInstalled(folder))
                throw new InvalidOperationException("Run the uninstaller from the CStart install folder.");
            if (!quiet && MessageBox.Show("Remove CStart, its shortcuts, and its user PATH entry? Your projects will be kept.",
                "Uninstall CStart", MessageBoxButtons.OKCancel, MessageBoxIcon.Question) != DialogResult.OK)
                return 0;

            // The helper waits for this process to exit before removing the installed executable.
            string worker = Path.Combine(Path.GetTempPath(), "CStart-Uninstall-" + Guid.NewGuid().ToString("N") + ".exe");
            File.Copy(executable, worker);
            string arguments = "--worker \"" + folder.TrimEnd('\\') + "\" " + Process.GetCurrentProcess().Id;
            Process.Start(new ProcessStartInfo(worker, arguments + (quiet ? " --quiet" : "")) { UseShellExecute = false });
            return 0;
        }
        catch (Exception error)
        {
            if (!quiet)
                MessageBox.Show(error.Message, "CStart Uninstall", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
