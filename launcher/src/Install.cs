// Deus Lo Vult: Ascendance launcher - finding the game and the mod, and what the mod says about itself.
// A T!DEMARCH Studios revival project. C# 5 / .NET Framework 4.5, no other libraries.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

namespace DlvaLauncher
{
    // Where things are. The launcher sits in the Medieval II Total War folder next to M2EX.exe, like DLVA.bat.
    public class Install
    {
        public const string DefaultMod = "Deus_Lo_Vult_Ascendance_Beta_1180";
        public static readonly string[] ModPrefixes = { "Deus_Lo_Vult_Ascendance", "dlv_ascendance" };

        public string Game;      // the Medieval II Total War folder (holds M2EX.exe)
        public string ModName;   // folder name under mods\

        public string Exe { get { return Game == null ? null : Path.Combine(Game, "M2EX.exe"); } }
        public string ModDir { get { return (Game == null || ModName == null) ? null : Path.Combine(Path.Combine(Game, "mods"), ModName); } }
        public string ModData { get { return ModDir == null ? null : Path.Combine(ModDir, "data"); } }
        public string ModArg { get { return "mods/" + ModName; } }   // as DLVA.bat passes it
        public string SystemLog { get { return Path.Combine(Game, "system.log.txt"); } }
        public string LogDir { get { return Path.Combine(Path.Combine(Game, "logs"), "DLVA"); } }   // same folder DLVA.bat keeps its copies in
        public string LauncherLog { get { return Path.Combine(LogDir, "launcher.log"); } }
        public string SavesDir { get { return Path.Combine(ModDir, "saves"); } }
        public string MapRwm { get { return Path.Combine(Path.Combine(Path.Combine(Path.Combine(ModData, "world"), "maps"), "base"), "map.rwm"); } }
        public string DescrStrat
        {
            get { return Path.Combine(Path.Combine(Path.Combine(Path.Combine(Path.Combine(ModData, "world"), "maps"), "campaign"), "imperial_campaign"), "descr_strat.txt"); }
        }

        public bool HasExe { get { return Exe != null && File.Exists(Exe); } }
        public bool HasMod { get { return ModData != null && Directory.Exists(ModData); } }

        // The game folder: next to the launcher, or two folders up when the launcher sits in mods\<mod>\,
        // or the one remembered from last time.
        public static string FindGame(string remembered)
        {
            var here = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\', '/');
            var tries = new List<string> { here };
            try
            {
                var up = Directory.GetParent(here);
                if (up != null && up.Parent != null && string.Equals(up.Name, "mods", StringComparison.OrdinalIgnoreCase)) tries.Add(up.Parent.FullName);
                if (up != null) tries.Add(up.FullName);
            }
            catch { }
            if (!string.IsNullOrEmpty(remembered)) tries.Add(remembered);
            foreach (var t in tries)
                if (t != null && File.Exists(Path.Combine(t, "M2EX.exe"))) return t;
            return null;
        }

        // The mod: the remembered name if its folder exists, else the Beta 1180 folder, else any DLVA-looking folder.
        public static string FindMod(string game, string remembered)
        {
            if (game == null) return remembered ?? DefaultMod;
            var mods = Path.Combine(game, "mods");
            foreach (var n in new[] { remembered, DefaultMod })
                if (!string.IsNullOrEmpty(n) && Directory.Exists(Path.Combine(Path.Combine(mods, n), "data"))) return n;
            try
            {
                foreach (var d in Directory.GetDirectories(mods).OrderByDescending(Directory.GetLastWriteTime))
                {
                    var n = Path.GetFileName(d);
                    if (ModPrefixes.Any(p => n.StartsWith(p, StringComparison.OrdinalIgnoreCase)) && Directory.Exists(Path.Combine(d, "data"))) return n;
                }
            }
            catch { }
            return remembered ?? DefaultMod;
        }

        public string ModLabel
        {
            get
            {
                var n = ModName ?? DefaultMod;
                foreach (var p in ModPrefixes) if (n.StartsWith(p, StringComparison.OrdinalIgnoreCase)) n = n.Substring(p.Length);
                n = n.Trim('_', ' ').Replace('_', ' ');
                return n.Length == 0 ? "DLVA" : "DLVA " + n;
            }
        }

        public string M2exVersion()
        {
            try
            {
                var v = FileVersionInfo.GetVersionInfo(Exe);
                foreach (var x in new[] { v.ProductVersion, v.FileVersion })
                    if (!string.IsNullOrEmpty(x) && x.Trim().Length > 0 && x.Trim() != "0.0.0.0") return x.Trim();
            }
            catch { }
            try { return "built " + File.GetLastWriteTime(Exe).ToString("d MMM yyyy", CultureInfo.InvariantCulture); } catch { }
            return "unknown";
        }

        public static bool GameRunning()
        {
            try { return Process.GetProcessesByName("M2EX").Length > 0; } catch { return false; }
        }
    }

    // What the campaign's descr_strat.txt says: start, clock, settlements, playable realms. Anything not found stays null.
    public class CampaignFacts
    {
        public string Start, Clock, Settlements, Playable;

        public static CampaignFacts Read(string descrStrat)
        {
            var f = new CampaignFacts();
            if (descrStrat == null || !File.Exists(descrStrat)) return f;
            string[] lines;
            try { lines = File.ReadAllLines(descrStrat, Encoding.Default); } catch { return f; }
            int settlements = 0, playable = 0; bool inPlayable = false; double timescale = 0;
            string startYear = null, startSeason = null;
            foreach (var raw in lines)
            {
                var l = raw; int c = l.IndexOf(';'); if (c >= 0) l = l.Substring(0, c);
                l = l.Trim(); if (l.Length == 0) continue;
                var w = Regex.Split(l, @"\s+");
                var k = w[0].ToLowerInvariant();
                if (inPlayable) { if (k == "end") inPlayable = false; else playable++; continue; }
                if (k == "playable") { inPlayable = true; continue; }
                if (k == "settlement") { settlements++; continue; }
                if (k == "start_date" && w.Length > 1) { startYear = w[1]; if (w.Length > 2) startSeason = w[2]; continue; }
                if (k == "timescale" && w.Length > 1) double.TryParse(w[1], NumberStyles.Float, CultureInfo.InvariantCulture, out timescale);
            }
            if (startYear != null)
                f.Start = (startSeason != null ? CultureInfo.InvariantCulture.TextInfo.ToTitleCase(startSeason.ToLowerInvariant()) + " " : "") + startYear;
            if (timescale > 0)
            {
                double perYear = 1.0 / timescale;
                if (Math.Abs(perYear - Math.Round(perYear)) < 0.01)
                    f.Clock = Math.Round(perYear) == 1 ? "1 turn a year" : ((int)Math.Round(perYear)) + " turns a year";
                else f.Clock = timescale.ToString("0.##", CultureInfo.InvariantCulture) + " years a turn";
            }
            if (settlements > 0) f.Settlements = settlements + " settlements";
            if (playable > 0) f.Playable = playable + " playable";
            return f;
        }
    }

    // One campaign save.
    public class SaveFile
    {
        public string Path, Name; public DateTime When; public long Bytes;
        public static List<SaveFile> List(string dir)
        {
            var r = new List<SaveFile>();
            try
            {
                if (!Directory.Exists(dir)) return r;
                foreach (var p in Directory.GetFiles(dir, "*.sav"))
                {
                    var fi = new FileInfo(p);
                    r.Add(new SaveFile { Path = p, Name = System.IO.Path.GetFileNameWithoutExtension(p), When = fi.LastWriteTime, Bytes = fi.Length });
                }
            }
            catch { }
            return r.OrderByDescending(s => s.When).ToList();
        }
    }
}
