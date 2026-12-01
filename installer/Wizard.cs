using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;

internal sealed class Wizard : Form
{
    private enum Page { Welcome, Location, Options, Notices, Review, Installing, Finish }

    private static readonly Color Ink = Color.FromArgb(21, 33, 54);
    private static readonly Color Muted = Color.FromArgb(70, 83, 106);
    private static readonly Color Accent = Color.FromArgb(37, 91, 193);
    private readonly Label[] steps = new Label[6];
    private readonly Panel content = new Panel();
    private readonly Button back = new Button();
    private readonly Button next = new Button();
    private readonly Button cancel = new Button();
    private readonly string defaultFolder;
    private readonly List<string> shortcutErrors = new List<string>();
    private string folder;
    private string launcher;
    private TextBox location;
    private Page page;
    private bool addPath = true;
    private bool startMenu;
    private bool desktop;
    private bool openOnFinish = true;

    internal Wizard(string destination)
    {
        defaultFolder = folder = destination;
        Text = "CStart Setup Wizard";
        Font = new Font("Segoe UI", 10);
        ForeColor = Ink;
        BackColor = Color.White;
        AutoScaleMode = AutoScaleMode.Font;
        ClientSize = new Size(786, 462);
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        MinimizeBox = false;

        var sidebar = new Panel { BackColor = Ink, Bounds = new Rectangle(0, 0, 217, 400) };
        sidebar.Controls.Add(new Label {
            Text = "CStart", ForeColor = Color.White, Font = new Font("Segoe UI", 23, FontStyle.Bold),
            Bounds = new Rectangle(22, 23, 174, 45)
        });
        sidebar.Controls.Add(new Label {
            Text = "SETUP WIZARD", ForeColor = Color.FromArgb(165, 187, 220),
            Bounds = new Rectangle(25, 72, 174, 25)
        });
        string[] names = { "Welcome", "Install folder", "Options", "Notices", "Review", "Finish" };
        for (int i = 0; i < names.Length; i++)
        {
            steps[i] = new Label {
                Text = "  " + names[i], TextAlign = ContentAlignment.MiddleLeft,
                Bounds = new Rectangle(17, 114 + i * 41, 183, 34)
            };
            sidebar.Controls.Add(steps[i]);
        }

        content.SetBounds(217, 0, 569, 400);
        var footer = new Panel {
            BackColor = Color.FromArgb(240, 244, 250), Bounds = new Rectangle(0, 400, 786, 62)
        };
        ConfigureButton(back, "Back", 450, 15, 96);
        ConfigureButton(cancel, "Cancel", 556, 15, 96);
        ConfigureButton(next, "Next", 662, 15, 102);
        next.FlatStyle = FlatStyle.Flat;
        next.FlatAppearance.BorderSize = 0;
        next.BackColor = Accent;
        next.ForeColor = Color.White;
        footer.Controls.AddRange(new Control[] { back, cancel, next });
        Controls.AddRange(new Control[] { sidebar, content, footer });

        AcceptButton = next;
        CancelButton = cancel;
        next.Click += Advance;
        back.Click += delegate {
            if (page == Page.Location) folder = location.Text;
            ShowPage((Page)((int)page - 1));
        };
        cancel.Click += delegate { Close(); };
        FormClosing += (sender, args) => { args.Cancel = page == Page.Installing; };
        ShowPage(Page.Welcome);
    }

    private static void ConfigureButton(Button button, string text, int x, int y, int width)
    {
        button.Text = text;
        button.SetBounds(x, y, width, 34);
    }

    private void AddText(string text, int y, int height, bool title = false)
    {
        var label = new Label {
            Text = text, ForeColor = title ? Ink : Muted,
            Bounds = new Rectangle(30, y, 508, height)
        };
        if (title) label.Font = new Font("Segoe UI", 21, FontStyle.Bold);
        content.Controls.Add(label);
    }

    private void AddTitle(string heading, string description)
    {
        AddText(heading, 32, 46, true);
        AddText(description, 91, 52);
    }

    private void AddOption(string text, bool initial, int y, Action<bool> changed)
    {
        var box = new CheckBox { Text = text, Checked = initial, Bounds = new Rectangle(30, y, 508, 30) };
        box.CheckedChanged += delegate { changed(box.Checked); };
        content.Controls.Add(box);
    }

    private void AddAction(string text, int x, int y, int width, Action action)
    {
        var button = new Button();
        ConfigureButton(button, text, x, y, width);
        button.Click += delegate { action(); };
        content.Controls.Add(button);
    }

    private void ShowPage(Page current)
    {
        page = current;
        while (content.Controls.Count > 0) content.Controls[0].Dispose();
        int active = Math.Min((int)current, steps.Length - 1);
        for (int i = 0; i < steps.Length; i++)
        {
            steps[i].BackColor = i == active ? Accent : Ink;
            steps[i].ForeColor = i == active ? Color.White : Color.FromArgb(189, 202, 223);
        }
        bool installing = current == Page.Installing;
        back.Enabled = current > Page.Welcome && current < Page.Installing;
        cancel.Enabled = current < Page.Installing;
        next.Enabled = !installing;
        bool upgrade = current == Page.Review && Lifecycle.IsInstalled(folder);
        next.Text = current == Page.Review ? (upgrade ? "Update" : "Install") :
            current == Page.Finish ? "Finish" : "Next";

        switch (current)
        {
            case Page.Welcome:
                AddTitle("Welcome to CStart", "Create, build, and test C++ projects from your terminal.");
                AddText("This wizard installs CStart for your Windows account. The download includes the Python runtime and works offline.", 153, 66);
                AddText("After installation, run the setup check to see whether your computer has the C++ tools needed to build a project.", 231, 66);
                break;
            case Page.Location:
                AddTitle("Choose the install folder", "Use the default location or choose a folder you can write to.");
                AddText("Install folder", 153, 24);
                location = new TextBox { Text = folder, Bounds = new Rectangle(30, 181, 388, 30) };
                location.AccessibleName = "Install folder";
                content.Controls.Add(location);
                AddAction("Browse…", 430, 177, 108, Browse);
                AddAction("Use default", 30, 231, 125, () => location.Text = defaultFolder);
                AddText("CStart stores its launcher and bundled runtime in this folder.", 284, 54);
                location.Focus();
                break;
            case Page.Options:
                AddTitle("Choose your options", "Select the ways you want to open CStart after installation.");
                AddOption("Add CStart to my user PATH", addPath, 145, value => addPath = value);
                AddText("Lets you run cstart from any new terminal.", 180, 25);
                AddOption("Add a setup check shortcut to the Start menu", startMenu, 217, value => startMenu = value);
                AddOption("Add a setup check shortcut to the desktop", desktop, 255, value => desktop = value);
                AddOption("Open the setup check when I click Finish", openOnFinish, 293, value => openOnFinish = value);
                break;
            case Page.Notices:
                AddTitle("Included software", "CStart bundles Python to run on computers without a separate Python installation.");
                AddText("The Python license is included in the installed runtime. You can read it before continuing.", 151, 70);
                AddAction("View Python license", 30, 236, 178, ShowLicense);
                break;
            case Page.Review:
                AddTitle(upgrade ? "Ready to update" : "Ready to install",
                    "Review your selections for CStart " + ReleaseVersion.Value + ". Use Back to make changes.");
                var summary = new TextBox {
                    Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical,
                    BackColor = Color.FromArgb(244, 247, 252), Bounds = new Rectangle(30, 143, 508, 194),
                    Text = "Install folder\r\n" + folder + "\r\n\r\n" +
                        "Add to user PATH: " + YesNo(addPath) + "\r\n" +
                        "Start menu shortcut: " + YesNo(startMenu) + "\r\n" +
                        "Desktop shortcut: " + YesNo(desktop) + "\r\n" +
                        "Open setup check on Finish: " + YesNo(openOnFinish)
                };
                content.Controls.Add(summary);
                break;
            case Page.Installing:
                AddTitle("Installing CStart", "Copying the launcher and bundled Python runtime…");
                content.Controls.Add(new ProgressBar {
                    Style = ProgressBarStyle.Marquee, Bounds = new Rectangle(30, 158, 508, 17)
                });
                break;
            case Page.Finish:
                AddTitle("CStart is installed", addPath
                    ? "Reopen your terminal or VS Code to use cstart from any folder."
                    : "Use cstart.cmd from the install folder to launch CStart.");
                AddText("The setup check will tell you whether CMake, CTest, and your compiler are ready.", 148, 57);
                AddOption("Open the setup check when I click Finish", openOnFinish, 211, value => openOnFinish = value);
                AddAction("Open install folder", 30, 257, 170,
                    () => TryOpen(() => Process.Start(folder), "Could not open the install folder"));
                if (shortcutErrors.Count > 0)
                    AddText(String.Join("\r\n", shortcutErrors), 308, 83);
                break;
        }
    }

    private static string YesNo(bool selected) { return selected ? "Yes" : "No"; }

    private void Browse()
    {
        using (var dialog = new FolderBrowserDialog())
        {
            dialog.Description = "Choose a folder for CStart";
            dialog.SelectedPath = Directory.Exists(location.Text) ? location.Text : Setup.UserFolder;
            dialog.ShowNewFolderButton = true;
            if (dialog.ShowDialog(this) == DialogResult.OK) location.Text = dialog.SelectedPath;
        }
    }

    private void ShowLicense()
    {
        TryOpen(() => {
            using (var dialog = new Form {
                Text = "Python license", StartPosition = FormStartPosition.CenterParent,
                Size = new Size(700, 500), MinimizeBox = false
            })
            {
                dialog.Controls.Add(new TextBox {
                    Dock = DockStyle.Fill, Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical,
                    Font = new Font("Consolas", 10),
                    Text = Setup.PythonLicense().Replace("\r\n", "\n").Replace("\n", "\r\n")
                });
                dialog.ShowDialog(this);
            }
        }, "Could not open the Python license");
    }

    private void TryOpen(Action action, string title)
    {
        try { action(); }
        catch (Exception error) { MessageBox.Show(this, error.Message, title, MessageBoxButtons.OK, MessageBoxIcon.Warning); }
    }

    private async void Advance(object sender, EventArgs args)
    {
        if (page == Page.Location)
        {
            try { folder = Setup.ValidateFolder(location.Text.Trim()); }
            catch (Exception error)
            {
                MessageBox.Show(this, error.Message, "Choose an install folder", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }
        }
        if (page == Page.Finish)
        {
            if (openOnFinish) TryOpen(() => Setup.OpenCheck(launcher), "Could not open the setup check");
            Close();
            return;
        }
        if (page != Page.Review)
        {
            ShowPage((Page)((int)page + 1));
            return;
        }

        ShowPage(Page.Installing);
        try { launcher = await Task.Run(() => Setup.Install(folder, addPath)); }
        catch (Exception error)
        {
            ShowPage(Page.Review);
            MessageBox.Show(this, error.Message, "Installation couldn’t finish", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return;
        }
        if (startMenu) AddShortcut(Environment.SpecialFolder.Programs, "Start menu");
        if (desktop) AddShortcut(Environment.SpecialFolder.DesktopDirectory, "Desktop");
        if (File.Exists(Path.Combine(folder, ".cleanup-pending")))
            shortcutErrors.Add("Some old files are in use. Close CStart commands and rerun setup to clean them up.");
        ShowPage(Page.Finish);
    }

    private void AddShortcut(Environment.SpecialFolder specialFolder, string name)
    {
        try { Setup.CreateShortcut(launcher, specialFolder); }
        catch (Exception error) { shortcutErrors.Add(name + " shortcut: " + error.Message); }
    }
}
