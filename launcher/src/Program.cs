// Deus Lo Vult: Ascendance launcher. A T!DEMARCH Studios revival project.
// Sits in the Medieval II Total War folder next to M2EX.exe and starts the mod the way DLVA.bat does:
//   M2EX.exe --features.mod=mods/Deus_Lo_Vult_Ascendance_Beta_1180   (plus the Settings page's switches)
// DLVA_Launcher.exe            the window
// DLVA_Launcher.exe --launch   start the game straight away, no window (for a shortcut), like DLVA.bat
// DLVA_Launcher.exe --game "<folder>"   use that Medieval II folder
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Deus Lo Vult: Ascendance launcher")]
[assembly: AssemblyProduct("Deus Lo Vult: Ascendance")]
[assembly: AssemblyCompany("T!DEMARCH Studios")]
[assembly: AssemblyDescription("Starts Deus Lo Vult: Ascendance under M2EX")]
[assembly: AssemblyVersion("1.1.0.0")]
[assembly: AssemblyFileVersion("1.1.0.0")]
[assembly: AssemblyInformationalVersion("1.1.0")]

namespace DlvaLauncher
{
    public static class Program
    {
        public const string Version = "1.1";

        [DllImport("user32.dll")] static extern bool SetProcessDPIAware();

        [STAThread]
        public static int Main(string[] args)
        {
            try { if (Environment.OSVersion.Version.Major >= 6) SetProcessDPIAware(); } catch { }
            AppDomain.CurrentDomain.UnhandledException += (a, e) =>
            {
                Log.Write("unhandled error: " + e.ExceptionObject);
                try { MessageBox.Show("The launcher stopped with an error:\n" + e.ExceptionObject + "\n\nDetails are in logs\\DLVA\\launcher.log in the game folder.", "Deus Lo Vult: Ascendance"); } catch { }
            };
            Application.ThreadException += (a, e) =>
            {
                Log.Write("error: " + e.Exception);
                MessageBox.Show("The launcher hit an error:\n" + e.Exception.Message + "\n\nDetails are in logs\\DLVA\\launcher.log in the game folder.", "Deus Lo Vult: Ascendance");
            };
            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            bool launch = args.Any(a => a.Equals("--launch", StringComparison.OrdinalIgnoreCase));
            int gi = Array.FindIndex(args, a => a.Equals("--game", StringComparison.OrdinalIgnoreCase));
            string gameArg = gi >= 0 && gi + 1 < args.Length ? args[gi + 1] : null;

            using (var one = new Mutex(false, "TIDEMARCH.DLVA.Launcher"))
            {
                if (!launch && !one.WaitOne(0)) return 0;   // already open

                var set = Settings.Load();
                var ins = new Install();
                ins.Game = gameArg != null && File.Exists(Path.Combine(gameArg, "M2EX.exe")) ? gameArg : Install.FindGame(set.Get("game"));
                if (ins.Game == null && !launch) ins.Game = AskForGame();
                if (ins.Game != null) set.Set("game", ins.Game);
                ins.ModName = Install.FindMod(ins.Game, set.Get("mod"));
                set.Set("mod", ins.ModName);
                set.Save();
                Log.File = ins.Game != null ? ins.LauncherLog : Path.Combine(Settings.Folder, "launcher.log");
                Log.Write("launcher " + Version + " opened" + (launch ? " (--launch)" : "") + "; game " + (ins.Game ?? "not found") + "; mod " + ins.ModName);

                if (launch) return LaunchOnly(ins, set);
                Application.Run(new MainForm(ins, set));
            }
            return 0;
        }

        static string AskForGame()
        {
            MessageBox.Show("The launcher could not find M2EX.exe next to itself.\n\nPick your Medieval II Total War folder (the one with M2EX.exe). " +
                "Next time, put DLVA_Launcher.exe in that folder, next to M2EX.exe.", "Deus Lo Vult: Ascendance");
            using (var d = new FolderBrowserDialog { Description = "Your Medieval II Total War folder, with M2EX.exe in it" })
                while (d.ShowDialog() == DialogResult.OK)
                {
                    if (File.Exists(Path.Combine(d.SelectedPath, "M2EX.exe"))) return d.SelectedPath;
                    MessageBox.Show("There is no M2EX.exe in that folder. Pick the folder that holds M2EX.exe.", "Deus Lo Vult: Ascendance");
                }
            return null;
        }

        // --launch: DLVA.bat's job, with the launcher's settings and log.
        static int LaunchOnly(Install ins, Settings set)
        {
            var bad = Launch.Checks(ins).FirstOrDefault(c => c.Level >= 2);
            if (bad != null) { Log.Write("--launch stopped: " + bad.Text); MessageBox.Show(bad.Text, "Deus Lo Vult: Ascendance"); return 1; }
            try { Launch.Start(ins, set); return 0; }
            catch (Exception e) { Log.Write("--launch failed: " + e); MessageBox.Show("Windows could not start M2EX: " + e.Message, "Deus Lo Vult: Ascendance"); return 1; }
        }
    }
}
