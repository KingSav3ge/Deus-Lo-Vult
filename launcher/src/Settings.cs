// Deus Lo Vult: Ascendance launcher - the player's choices, kept in %APPDATA%\TIDEMARCH\DLVA Launcher\settings.ini.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

namespace DlvaLauncher
{
    public class Option
    {
        public string Id, Name, Desc; public bool Default;
        public Option(string id, string name, string desc, bool def) { Id = id; Name = name; Desc = desc; Default = def; }
    }

    public class Settings
    {
        // The launcher's switches. Each is handed to M2EX on the command line at every start; nothing in the mod changes.
        public static readonly Option[] Options =
        {
            new Option("windowed", "Play in a window", "Off plays full screen.", true),
            new Option("skip_videos", "Skip the intro videos", "Goes straight to the main menu.", true),
            new Option("auto_save", "Auto-save every turn", "Keeps a save from the start of each turn.", true),
            new Option("hdr", "HDR lighting", "Off turns HDR off for this start. On leaves the game's own setting.", true),
            new Option("bloom", "Bloom", "Off takes the glow off bright light. On leaves the game's own setting.", true),
            new Option("antialiasing", "Anti-aliasing", "Off turns anti-aliasing off, for speed. On leaves the game's own setting.", true),
            new Option("trace_log", "Detailed game log", "Writes far more to the game's log. Turn it on to hunt a crash, then off again.", false),
            new Option("keep_logs", "Keep the last 10 game logs", "M2EX overwrites its log on every start, so the launcher keeps copies.", true),
            new Option("close_after", "Close the launcher once the game runs", "Off keeps it open, to see how the start went.", true),
        };

        public static string Folder
        {
            get { return Path.Combine(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "TIDEMARCH"), "DLVA Launcher"); }
        }
        public static string FilePath { get { return Path.Combine(Folder, "settings.ini"); } }

        readonly Dictionary<string, string> v = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);

        public static Settings Load()
        {
            var s = new Settings();
            try
            {
                if (File.Exists(FilePath))
                    foreach (var line in File.ReadAllLines(FilePath, Encoding.UTF8))
                    {
                        int i = line.IndexOf('=');
                        if (i > 0 && !line.TrimStart().StartsWith(";")) s.v[line.Substring(0, i).Trim()] = line.Substring(i + 1).Trim();
                    }
            }
            catch { }
            return s;
        }

        public void Save()
        {
            try
            {
                Directory.CreateDirectory(Folder);
                var sb = new StringBuilder("; Deus Lo Vult: Ascendance launcher settings\r\n");
                foreach (var kv in v.OrderBy(k => k.Key)) sb.Append(kv.Key).Append(" = ").Append(kv.Value).Append("\r\n");
                File.WriteAllText(FilePath, sb.ToString(), Encoding.UTF8);
            }
            catch { }
        }

        public string Get(string k) { string r; return v.TryGetValue(k, out r) ? r : null; }
        public void Set(string k, string val) { if (val == null) v.Remove(k); else v[k] = val; }

        public bool On(string id)
        {
            var r = Get(id);
            if (r == null) { var o = Options.FirstOrDefault(x => x.Id == id); return o != null && o.Default; }
            return r == "1" || r.Equals("true", StringComparison.OrdinalIgnoreCase);
        }
        public void Flip(string id) { Set(id, On(id) ? "0" : "1"); Save(); }

        // the switches changed from their defaults, by name
        public List<string> Changed() { return Options.Where(o => On(o.Id) != o.Default).Select(o => o.Name).ToList(); }
        public void ResetOptions() { foreach (var o in Options) Set(o.Id, null); Save(); }

        public string Describe()
        {
            return string.Join(", ", Options.Select(o => o.Id + "=" + (On(o.Id) ? "on" : "off")));
        }

        // M2EX's command line: --section.key=value overrides the game's own settings for this start only.
        // The mod is given exactly as DLVA.bat gives it. The video keys are the ones AWiTW's launcher passes.
        public string Arguments(Install ins)
        {
            var a = new List<string> { "--features.mod=" + ins.ModArg };
            a.Add("--video.windowed=" + (On("windowed") ? "1" : "0"));
            if (On("skip_videos")) { a.Add("--video.movies=0"); a.Add("--video.intro_movies=0"); }
            a.Add("--game.auto_save=" + (On("auto_save") ? "1" : "0"));
            if (On("trace_log")) a.Add("\"--log.level=* trace\"");
            // graphics: only turned off here; On leaves the game's own preference (keys as AWiTW launcher 2.0 passes them)
            if (!On("hdr")) a.Add("--video.hdr=0");
            if (!On("bloom")) a.Add("--video.bloom=0");
            if (!On("antialiasing")) a.Add("--video.antialiasing=0");
            return string.Join(" ", a);
        }
    }
}
