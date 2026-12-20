// Deus Lo Vult: Ascendance launcher - starting M2EX the way DLVA.bat does, and seeing whether it stays up.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

namespace DlvaLauncher
{
    public static class Log
    {
        public static string File;
        public static void Write(string m)
        {
            try
            {
                if (File == null) return;
                Directory.CreateDirectory(Path.GetDirectoryName(File));
                var fi = new FileInfo(File);
                if (fi.Exists && fi.Length > 512 * 1024)   // keep it small enough to attach
                {
                    var keep = System.IO.File.ReadAllLines(File);
                    System.IO.File.WriteAllLines(File, keep.Skip(keep.Length / 2));
                }
                System.IO.File.AppendAllText(File, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture) + "  " + m + "\r\n");
            }
            catch { }
        }
    }

    public class Check { public string Text; public int Level; /* 0 good, 1 note, 2 stops the start */ }

    public static class Launch
    {
        public static List<Check> Checks(Install ins)
        {
            var r = new List<Check>();
            if (ins.HasExe) r.Add(new Check { Text = "M2EX.exe found in your Medieval II folder", Level = 0 });
            else r.Add(new Check { Text = "M2EX.exe not found. Put this launcher in the Medieval II Total War folder, next to M2EX.exe.", Level = 2 });
            if (ins.HasMod) r.Add(new Check { Text = "DLVA mod folder found: mods\\" + ins.ModName, Level = 0 });
            else r.Add(new Check { Text = "DLVA mod folder not found: mods\\" + ins.ModName + "\\data", Level = 2 });
            if (Install.GameRunning()) r.Add(new Check { Text = "M2EX is already running. Close it first.", Level = 2 });
            else r.Add(new Check { Text = "M2EX is not already running", Level = 0 });
            if (ins.HasMod && !File.Exists(ins.MapRwm))
                r.Add(new Check { Text = "map.rwm is missing, so this start rebuilds the map. The first load is slow.", Level = 1 });
            return r;
        }

        // DLVA.bat's log keeping: M2EX overwrites system.log.txt on every start, so copy the last one to logs\DLVA (newest 10 kept).
        public static void KeepLastLog(Install ins)
        {
            try
            {
                if (!File.Exists(ins.SystemLog)) return;
                Directory.CreateDirectory(ins.LogDir);
                var stamp = File.GetLastWriteTime(ins.SystemLog).ToString("yyyy-MM-dd_HH-mm-ss", CultureInfo.InvariantCulture);
                var dest = Path.Combine(ins.LogDir, "system.log." + stamp + ".txt");
                if (!File.Exists(dest)) File.Copy(ins.SystemLog, dest);
                foreach (var old in Directory.GetFiles(ins.LogDir, "system.log.*.txt").OrderByDescending(File.GetLastWriteTime).Skip(10))
                    File.Delete(old);
                Log.Write("kept the last game log as " + Path.GetFileName(dest));
            }
            catch (Exception e) { Log.Write("could not copy the last game log: " + e.Message); }
        }

        public static Process Start(Install ins, Settings s)
        {
            if (s.On("keep_logs")) KeepLastLog(ins);
            var args = s.Arguments(ins);
            Log.Write("starting " + ins.Exe + " " + args + "  (in " + ins.Game + "; " + s.Describe() + ")");
            // Through the Windows shell, like a double-click, so "Run as administrator" on M2EX.exe still works.
            var psi = new ProcessStartInfo(ins.Exe, args) { WorkingDirectory = ins.Game, UseShellExecute = true };
            return Process.Start(psi);
        }

        // The last lines of the game's log written since `since`, or null.
        public static string LogTail(Install ins, DateTime since, int n)
        {
            try
            {
                if (!File.Exists(ins.SystemLog)) return null;
                if (File.GetLastWriteTime(ins.SystemLog) < since.AddSeconds(-2)) return null;
                return Tail(ins.SystemLog, n);
            }
            catch { return null; }
        }

        public static string Tail(string path, int n)
        {
            try
            {
                using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                using (var sr = new StreamReader(fs, Encoding.Default))
                {
                    var q = new Queue<string>();
                    string l;
                    while ((l = sr.ReadLine()) != null) { if (l.Trim().Length == 0) continue; q.Enqueue(l); if (q.Count > n) q.Dequeue(); }
                    return string.Join("\r\n", q);
                }
            }
            catch { return null; }
        }

        // Has the log reached the main menu? (the markers TWEX's load test uses)
        public static bool ReachedMenu(Install ins, DateTime since)
        {
            try
            {
                if (!File.Exists(ins.SystemLog) || File.GetLastWriteTime(ins.SystemLog) < since.AddSeconds(-2)) return false;
                string t;
                using (var fs = new FileStream(ins.SystemLog, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                using (var sr = new StreamReader(fs, Encoding.Default)) t = sr.ReadToEnd();
                return t.Contains("phase ProcessInit -> DataBuild") && t.Contains("FrameStats");
            }
            catch { return false; }
        }

        // Moves map.rwm aside so the game rebuilds it on the next start. Returns what happened, in words.
        public static string RebuildMap(Install ins)
        {
            try
            {
                if (!File.Exists(ins.MapRwm)) return "There is no map.rwm, so the next start builds it anyway.";
                var bak = ins.MapRwm + ".bak";
                if (File.Exists(bak)) File.Delete(bak);
                File.Move(ins.MapRwm, bak);
                Log.Write("moved map.rwm to map.rwm.bak so the game rebuilds it");
                return "The next start rebuilds the map. The old file is kept as map.rwm.bak.";
            }
            catch (Exception e) { return "Could not move map.rwm: " + e.Message; }
        }

        public static string BackupSaves(Install ins)
        {
            try
            {
                var saves = SaveFile.List(ins.SavesDir);
                if (saves.Count == 0) return "There are no saves to back up.";
                var dir = Path.Combine(ins.ModDir, "saves_backup");
                Directory.CreateDirectory(dir);
                var zip = Path.Combine(dir, "saves-" + DateTime.Now.ToString("yyyy-MM-dd_HH-mm", CultureInfo.InvariantCulture) + ".zip");
                if (File.Exists(zip)) File.Delete(zip);
                using (var z = ZipFile.Open(zip, ZipArchiveMode.Create))
                    foreach (var sv in saves) z.CreateEntryFromFile(sv.Path, Path.GetFileName(sv.Path), CompressionLevel.Optimal);
                Log.Write("backed up " + saves.Count + " saves to " + zip);
                return "Backed up " + saves.Count + " saves to mods\\" + ins.ModName + "\\saves_backup\\" + Path.GetFileName(zip) + ".";
            }
            catch (Exception e) { return "Could not back up the saves: " + e.Message; }
        }
    }

    // One zip with what's needed to look into a problem: the game logs, the launcher log, the settings,
    // the versions and the newest save. It goes on the Desktop.
    public static class BugReport
    {
        public static string Make(Install ins, Settings s, string lastStart, string note, out string error)
        {
            error = null;
            try
            {
                var desk = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
                if (string.IsNullOrEmpty(desk) || !Directory.Exists(desk)) desk = ins.Game;
                var zip = Path.Combine(desk, "DLVA-bug-report-" + DateTime.Now.ToString("yyyy-MM-dd_HH-mm", CultureInfo.InvariantCulture) + ".zip");
                if (File.Exists(zip)) File.Delete(zip);
                var list = new StringBuilder();
                using (var z = ZipFile.Open(zip, ZipArchiveMode.Create))
                {
                    Add(z, ins.SystemLog, "game/system.log.txt", list);
                    if (Directory.Exists(ins.LogDir))
                        foreach (var f in Directory.GetFiles(ins.LogDir, "system.log.*.txt").OrderByDescending(File.GetLastWriteTime).Take(10))
                            Add(z, f, "game/earlier/" + Path.GetFileName(f), list);
                    Add(z, ins.LauncherLog, "launcher/launcher.log", list);
                    Add(z, Settings.FilePath, "launcher/settings.ini", list);
                    var newest = SaveFile.List(ins.SavesDir).FirstOrDefault();
                    if (newest != null) Add(z, newest.Path, "save/" + Path.GetFileName(newest.Path), list);
                    var info = new StringBuilder();
                    info.Append("Deus Lo Vult: Ascendance bug report\r\n\r\nWhat happened, in the player's words:\r\n");
                    info.Append(string.IsNullOrEmpty((note ?? "").Trim()) ? "  (nothing written)" : "  " + note.Trim().Replace("\r\n", "\n").Replace("\n", "\r\n  ")).Append("\r\n\r\n");
                    info.Append("Made: ").Append(DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss zzz", CultureInfo.InvariantCulture)).Append("\r\n");
                    info.Append("Launcher: ").Append(Program.Version).Append("\r\n");
                    info.Append("Mod folder: mods\\").Append(ins.ModName).Append("\r\n");
                    info.Append("M2EX: ").Append(ins.HasExe ? ins.M2exVersion() : "not found").Append("\r\n");
                    try { if (ins.HasExe) info.Append("M2EX.exe: ").Append(new FileInfo(ins.Exe).Length).Append(" bytes, ").Append(File.GetLastWriteTime(ins.Exe).ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture)).Append("\r\n"); } catch { }
                    info.Append("Command line: ").Append(s.Arguments(ins)).Append("\r\n");
                    info.Append("Settings: ").Append(s.Describe()).Append("\r\n");
                    info.Append("Last start: ").Append(lastStart ?? "none from this launcher").Append("\r\n");
                    info.Append("Windows: ").Append(Environment.OSVersion.VersionString).Append(Environment.Is64BitOperatingSystem ? " (64-bit)" : " (32-bit)").Append("\r\n");
                    info.Append("map.rwm: ").Append(File.Exists(ins.MapRwm) ? File.GetLastWriteTime(ins.MapRwm).ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture) : "missing").Append("\r\n");
                    info.Append("\r\nFiles in this zip:\r\n").Append(list);
                    var e = z.CreateEntry("ABOUT-THIS-REPORT.txt");
                    using (var w = new StreamWriter(e.Open(), new UTF8Encoding(false))) w.Write(Scrub(info.ToString()));
                }
                Log.Write("bug report made: " + zip);
                return zip;
            }
            catch (Exception e) { error = e.Message; Log.Write("bug report failed: " + e); return null; }
        }

        static void Add(ZipArchive z, string path, string name, StringBuilder list)
        {
            try
            {
                if (path == null || !File.Exists(path)) return;
                byte[] b;
                using (var src = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                using (var ms = new MemoryStream()) { src.CopyTo(ms); b = ms.ToArray(); }
                var ext = Path.GetExtension(path).ToLowerInvariant();
                if (ext == ".txt" || ext == ".log" || ext == ".ini") b = ScrubBytes(b);   // never the save
                var e = z.CreateEntry(name, CompressionLevel.Optimal);
                e.LastWriteTime = File.GetLastWriteTime(path);
                using (var dst = e.Open()) dst.Write(b, 0, b.Length);
                list.Append("  ").Append(name).Append("\r\n");
            }
            catch (Exception ex) { list.Append("  (could not add ").Append(name).Append(": ").Append(ex.Message).Append(")\r\n"); }
        }

        // the Windows user name out of a text: the profile folder becomes <home>, any other C:\Users\<name> <user>
        public static string Scrub(string t)
        {
            string home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            if (!string.IsNullOrEmpty(home) && home.Length > 3)
                t = Regex.Replace(t, Regex.Escape(home).Replace(@"\\", @"[\\/]"), "<home>", RegexOptions.IgnoreCase);
            t = Regex.Replace(t, @"(?i)([\\/]Users[\\/])[^\\/\r\n""<]+", "$1<user>");
            var user = Environment.UserName;
            if (!string.IsNullOrEmpty(user) && user.Length > 2) t = Regex.Replace(t, @"\b" + Regex.Escape(user) + @"\b", "<user>", RegexOptions.IgnoreCase);
            return t;
        }

        static byte[] ScrubBytes(byte[] b)
        {
            bool utf16 = b.Length >= 2 && b[0] == 0xFF && b[1] == 0xFE;
            var enc = utf16 ? Encoding.Unicode : Encoding.GetEncoding(28591);
            string t = enc.GetString(b, utf16 ? 2 : 0, b.Length - (utf16 ? 2 : 0));
            byte[] o = enc.GetBytes(Scrub(t));
            if (!utf16) return o;
            var r = new byte[o.Length + 2]; r[0] = 0xFF; r[1] = 0xFE; Array.Copy(o, 0, r, 2, o.Length); return r;
        }
    }
}
