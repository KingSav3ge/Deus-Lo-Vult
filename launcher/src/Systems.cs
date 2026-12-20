// Deus Lo Vult: Ascendance launcher - the mod's script systems, which can be switched on and off,
// and the campaign and battle AI presets.
//
// A system is one M2EX script module in <game>\script\modules\. M2EX loads every module there (DLVA's script\main.nut),
// so the launcher switches one off by moving it to <game>\script\dlva_modules_off\ and back. Modules that others build on
// are switched together: turning one off turns off those that need it, turning one on turns on what it needs.
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;

namespace DlvaLauncher
{
    public class SystemInfo
    {
        public string File, Name, Desc, Group; public bool Core, AllMods; public string[] Needs = new string[0];
    }

    public static class Systems
    {
        static SystemInfo S(string file, string group, string name, string desc, params string[] needs)
        {
            return new SystemInfo { File = file, Group = group, Name = name, Desc = desc, Needs = needs };
        }

        public static readonly string[] Groups = { "Realm and court", "Faith and culture", "History and the world", "Armies and the AI", "Screens and names", "Logs only" };

        // needs: other modules that must be on for this one (read from the scripts' own calls into each other)
        public static readonly List<SystemInfo> All = new List<SystemInfo>
        {
            new SystemInfo { File = "dlva_00_ui_compat", Group = "Core", Name = "Panel kit", Desc = "Draws every DLVA screen. Always on.", Core = true },
            new SystemInfo { File = "dlva_01_incidents", Group = "Core", Name = "Event engine", Desc = "The clock, cards and saved state the other systems share. Always on.", Core = true },
            new SystemInfo { File = "dlva_02_options", Group = "Core", Name = "In-game options", Desc = "The switches under Ledger > Options in the game. Always on.", Core = true },

            S("dlva_court", "Realm and court", "The Court", "Choose your heir, call the lords together and hear of new rulers abroad."),
            S("dlva_crown", "Realm and court", "Crown", "Regencies, coronations and other crown events."),
            S("dlva_succession", "Realm and court", "Succession guard", "A realm does not fall while it still has a grown lord."),
            S("dlva_switch", "Realm and court", "Take Up Another Crown", "Leave your realm to rule one that has returned, formed or risen."),
            S("dlva_revival", "Realm and court", "Faction revival", "Fallen realms can return, or be restored by you."),
            S("dlva_unions", "Realm and court", "Unions by agreement", "Close allies can join their crowns without a war."),
            S("dlva_formables", "Realm and court", "Formable nations", "Scripted unions that form new realms."),
            S("dlva_breakaways", "Realm and court", "Colonial chain", "Conquest, colony vassals, then post-colonial revolts."),
            S("dlva_access", "Realm and court", "Starting access", "Military access between vassals and lords on the first turn."),
            S("dlva_offices", "Realm and court", "Military offices", "Commander, marshal and admiral in every realm."),
            S("dlva_provinces", "Realm and court", "Provincial great offices", "One great office per historic province."),
            S("dlva_province", "Realm and court", "Province administration", "Each settlement is held under one form of rule."),
            S("dlva_titles", "Realm and court", "Settlement lordships", "Every settlement has a lordship for a lord to hold."),
            S("dlva_purse", "Realm and court", "Small-realm purse", "An income floor for realms of one to three towns."),
            S("dlva_realm", "Realm and court", "Battle Balance systems", "BB 4.36's campaign economy and realm costs.", "dlva_building_reserve_pilot"),
            S("dlva_ledger", "Realm and court", "Realm Ledger", "Every town of the realm in one table, and the treasury."),

            S("dlva_faiths", "Faith and culture", "Faiths", "Faith leaders, favour and holy wars for every faith."),
            S("dlva_faith_ways", "Faith and culture", "Faith practices", "One living practice per faith, every year."),
            S("dlva_baptism", "Faith and culture", "Union of Krewo", "Lithuania's conversion offer, from 1385."),
            S("dlva_orders", "Faith and culture", "Military orders", "Founding, dissolution and rise of the orders."),
            S("dlva_missions", "Faith and culture", "Reformation and colonial missions", "The Reformation from 1515 and colonial missions."),
            S("dlva_cultures", "Faith and culture", "Cultures", "One living mechanic per culture."),
            S("dlva_culture_depth", "Faith and culture", "Peoples of the realm", "The peoples living in each realm."),
            S("dlva_community_homelands", "Faith and culture", "Community homelands", "Objectives for the community factions."),

            S("dlva_history", "History and the world", "Historical windows", "Dated historical events, such as the Fourth Crusade.", "dlva_trade_war"),
            S("dlva_stories", "History and the world", "1180 stories", "Dated story events, after BCBuff's."),
            S("dlva_shocks", "History and the world", "Disasters", "Dated shocks, such as the 1202 Levant earthquake.", "dlva_settlements"),
            S("dlva_settlements", "History and the world", "Settlement events", "Siege aftermath, markets reopening, revolts."),
            S("dlva_grain", "History and the world", "Grain", "Harvests, stores and rationing."),
            S("dlva_trade_war", "History and the world", "Trade and war", "Convoys, port rights, ransoms and charters.", "dlva_ventures"),
            S("dlva_ventures", "History and the world", "Ventures", "The last donor mechanics: expeditions and ventures.", "dlva_tech"),
            S("dlva_tech", "History and the world", "Technology", "Techniques spread realm by realm, 1180 to 1550."),
            S("dlva_people", "History and the world", "Great people", "Scholars, builders and poets look for a patron."),
            S("dlva_wonders", "History and the world", "Natural wonders", "Your family's first sight of a wonder."),
            S("dlva_waymarks", "History and the world", "Waymarks", "Passes, marches, pilgrim roads and refitting."),
            S("dlva_climes", "History and the world", "Climes", "Lords feel the land and climate they fight in."),
            S("dlva_victories", "History and the world", "Victories", "Prestige victories beyond the usual conditions."),
            S("dlva_tidings", "History and the world", "Tidings and last stands", "News of foreign realms, and last stands."),

            S("dlva_host", "Armies and the AI", "The Host", "Armies at home refill; veteran regiments earn names."),
            S("dlva_upgrades", "Armies and the AI", "Unit upgrades", "Veterans can be re-equipped as better troops."),
            S("dlva_ai_reigns", "Armies and the AI", "AI personalities", "Each AI ruler's temperament changes as rulers come and go."),
            S("dlva_ai_armies", "Armies and the AI", "AI army templates", "AI realms raise armies and fleets to their character."),
            S("dlva_ai_rebelpush", "Armies and the AI", "AI rebel push", "AI realms take back rebel towns next door."),
            S("dlva_solvency", "Armies and the AI", "AI solvency", "An AI realm deep in debt stands down troops."),

            S("dlva_prologue", "Screens and names", "Opening book", "\"The World in This Age\", read at the start.", "dlva_ai_reigns"),
            S("dlva_local_names", "Screens and names", "Local unit names", "Your units under your realm's own names."),
            S("dlva_family_names", "Screens and names", "Family names", "Surnames for the dead and renamed children."),
            S("dlva_minimap", "Screens and names", "Minimap zoom", "Opens the campaign with the minimap zoomed in."),
            new SystemInfo { File = "recruit_order", Group = "Screens and names", Name = "Recruitment order", Desc = "The recruitment panel in your own order. For every mod.", AllMods = true },
            new SystemInfo { File = "raze_settlement", Group = "Screens and names", Name = "Raze settlement", Desc = "A fourth choice on the capture scroll. For every mod.", AllMods = true },
            new SystemInfo { File = "avoid_growth", Group = "Screens and names", Name = "Avoid growth", Desc = "A tick that stops a town growing. For every mod.", AllMods = true },

            S("dlva_ai_watch", "Logs only", "AI watch", "Writes what the campaign AI does to the log. Changes nothing."),
            S("dlva_ai_warwatch", "Logs only", "War watch", "Writes judgements on AI wars to the log. Changes nothing."),
            S("dlva_building_reserve_pilot", "Logs only", "Building reserve pilot", "A trial in Canterbury and Kerak, used by the BB systems."),
        };

        public static string OnDir(Install i) { return Path.Combine(Path.Combine(i.Game, "script"), "modules"); }
        public static string OffDir(Install i) { return Path.Combine(Path.Combine(i.Game, "script"), "dlva_modules_off"); }

        // 1 on, 0 off, -1 not installed
        public static int State(Install ins, SystemInfo s)
        {
            if (File.Exists(Path.Combine(OnDir(ins), s.File + ".nut"))) return 1;
            if (File.Exists(Path.Combine(OffDir(ins), s.File + ".nut"))) return 0;
            return -1;
        }

        public static SystemInfo Get(string file) { return All.FirstOrDefault(x => x.File == file); }

        // What changes if s is flipped: s itself, plus those that need it (off) or what it needs (on).
        public static List<SystemInfo> Plan(Install ins, SystemInfo s, bool turnOn)
        {
            var set = new List<SystemInfo>();
            var todo = new Queue<SystemInfo>(); todo.Enqueue(s);
            while (todo.Count > 0)
            {
                var x = todo.Dequeue();
                if (x == null || x.Core || set.Contains(x)) continue;
                if (State(ins, x) == -1 || State(ins, x) == (turnOn ? 1 : 0)) { if (x != s) continue; }
                set.Add(x);
                if (turnOn) foreach (var n in x.Needs) todo.Enqueue(Get(n));
                else foreach (var y in All.Where(a => a.Needs.Contains(x.File))) todo.Enqueue(y);
            }
            return set;
        }

        public static string Flip(Install ins, SystemInfo s, out List<SystemInfo> also)
        {
            also = new List<SystemInfo>();
            if (s.Core) return s.Name + " is always on.";
            if (Install.GameRunning()) return "Close the game first: it reads the systems when it starts.";
            bool turnOn = State(ins, s) == 0;
            var plan = Plan(ins, s, turnOn);
            try
            {
                Directory.CreateDirectory(OffDir(ins));
                foreach (var x in plan)
                {
                    var from = Path.Combine(turnOn ? OffDir(ins) : OnDir(ins), x.File + ".nut");
                    var to = Path.Combine(turnOn ? OnDir(ins) : OffDir(ins), x.File + ".nut");
                    if (!File.Exists(from)) continue;
                    if (File.Exists(to)) File.Delete(to);
                    File.Move(from, to);
                    Log.Write("system " + x.File + " -> " + (turnOn ? "on" : "off"));
                }
            }
            catch (Exception e) { return "Could not switch it: " + e.Message; }
            also = plan.Where(x => x != s).ToList();
            var msg = s.Name + (turnOn ? " is on" : " is off");
            if (also.Count > 0) msg += ", and so " + (also.Count == 1 ? "is " : "are ") + string.Join(", ", also.Select(x => x.Name)) +
                (turnOn ? ", which it needs" : ", which need it");
            return msg + ". It takes effect the next time the game starts.";
        }
    }

    public class Preset { public string Id, Name, Desc; }

    // AI presets: whole descr_campaign_ai_db_ex.xml and config_ai_battle.xml files built from DLVA's own with TWEX 0.7's
    // presets (every label rebuilt from one preset, label names kept, so the campaign still finds them). They ship in
    // presets.zip inside the exe. "DLVA's own" puts back the mod's file, kept as <file>.dlva_own the first time a preset goes in.
    public static class Presets
    {
        public const string CaiFile = "descr_campaign_ai_db_ex.xml", BaiFile = "config_ai_battle.xml";

        // From the DLVA TWEX pass (TWEX 0.8.1, 20 December): each keeps every realm's own personality and moves it as a
        // play modifier. Names and descriptions as in presets.dat's about.json.
        public static readonly Preset[] Cai =
        {
            new Preset { Id = "own", Name = "DLVA personalities", Desc = "The mod's own: every realm keeps its temperament. Rivals press the player harder from Hard up." },
            new Preset { Id = "relaxed", Name = "Gentle rivals", Desc = "Easier: realms are slower to start wars on you, keep truces longer and make peace sooner." },
            new Preset { Id = "hardened", Name = "Iron rivals", Desc = "Harder: neighbours plan wars on you from Medium up, on a smaller edge, and press them." },
            new Preset { Id = "warring", Name = "Age of war", Desc = "Every realm expands on a smaller edge, keeps one more war going and makes peace later." },
            new Preset { Id = "peaceful", Name = "Age of peace", Desc = "Realms need a larger edge to expand, keep fewer wars, hold truces long and settle early." },
            new Preset { Id = "holy_war", Name = "Holy wars", Desc = "Faith first: realms are keener to attack other faiths and slower to fight their own." },
            new Preset { Id = "safe_realm", Name = "Safe realm", Desc = "A sandbox for building: no realm starts a new war on you. The rest of the world plays on." },
        };
        public static readonly Preset[] Bai =
        {
            new Preset { Id = "own", Name = "DLVA's own", Desc = "Deus Lo Vult 6.0's battle AI, with its unread values fixed." },
            new Preset { Id = "steady", Name = "Steady lines", Desc = "Holds its formation, trades missiles longer and attacks only with a clear edge." },
            new Preset { Id = "bold", Name = "Bold commanders", Desc = "Engages from further, closes faster, holds on longer before falling back, attacks on a smaller edge." },
            new Preset { Id = "stubborn_walls", Name = "Stubborn garrisons", Desc = "More men on the walls, sallies only with a large edge, fights for the streets." },
            new Preset { Id = "engine_defaults", Name = "M2EX defaults", Desc = "Every setting taken out, so the engine's own values apply." },
        };

        // The files of the first 1.1 presets, replaced on 20 December, and earlier builds of the current ones. A mod file that is one of them is an old preset, not
        // the mod's own, so it is never kept as .dlva_own, and "DLVA's own" puts the kept file back.
        static readonly HashSet<string> Retired = new HashSet<string>
        {
            "66-4C-F2-69-84-38-43-9F-87-F3-23-21-27-73-F4-64-E2-78-46-64-D8-54-04-74-90-E1-DC-DE-22-FE-3D-39", // bai/aggressive.xml
            "54-20-68-18-4C-97-F3-43-1A-87-A9-E2-87-C7-58-D4-1E-CC-4D-2B-E4-09-EC-F0-31-02-FE-1C-11-49-2E-90", // bai/balanced.xml
            "82-62-57-E3-97-C5-95-F5-79-DE-B5-B1-7F-B8-31-34-55-9A-60-4E-9F-32-24-E6-78-1E-92-7D-55-4B-97-8F", // bai/cautious.xml
            "2C-BB-77-27-40-AD-48-2C-F6-FA-A3-57-17-18-F2-E7-A8-82-65-5C-6D-96-5C-A7-F6-26-E1-9E-D1-AD-FC-D1", // bai/engine_defaults.xml
            "C6-D8-F6-8A-79-91-D9-6F-14-B7-D6-D8-35-3F-03-1E-97-9A-C8-C6-77-E3-EB-6B-08-89-5B-00-58-19-99-C3", // bai/siege_defender.xml
            "2E-FF-A3-91-7F-EA-19-43-F4-74-1F-7E-72-A7-6B-B3-EE-93-D0-E7-82-BF-48-F8-1E-B3-57-AE-84-45-88-11", // cai/balanced.xml
            "10-46-83-08-5E-76-14-F4-0A-12-50-EF-4E-B7-58-89-ED-42-59-1C-22-AC-D0-44-FA-BF-73-3B-C2-C5-3B-16", // cai/defensive.xml
            "89-41-09-7E-00-DD-FC-22-39-14-35-A2-74-EE-0F-2C-AC-57-19-98-F8-9A-04-D6-50-E3-38-75-D2-18-3E-84", // cai/expansionist.xml
            "E1-02-5E-2D-47-1C-78-8D-0F-FB-25-01-63-26-9D-17-CF-01-F6-FF-58-A6-7A-63-FA-8C-83-6D-EA-A8-87-08", // cai/horde.xml
            "12-5E-A1-FA-0C-CC-15-A4-6F-17-95-51-A2-31-5B-A0-0A-59-09-D8-6E-BA-22-FC-91-25-34-41-33-4E-C3-8A", // cai/loyal_ally.xml
            "94-70-A8-0B-AB-D5-6A-40-41-0F-64-24-7E-D3-87-D7-75-A0-A4-A8-5A-93-1D-1D-BE-89-CF-95-C8-CE-8E-5C", // cai/merchant.xml
            "71-37-94-AA-8E-82-D5-29-3E-F3-59-56-72-26-FC-27-18-7A-4E-64-44-06-D5-87-A1-A0-E4-AF-07-E9-F9-6B", // cai/minor_power.xml
            "73-88-1C-70-2D-17-4E-32-1B-0D-89-CE-7D-53-5E-2D-F9-F9-22-7A-9C-17-6D-4E-0F-4A-5D-7B-FE-62-31-75", // cai/opportunist.xml
            "40-7C-EE-80-0C-C9-18-79-81-AB-FF-EE-59-15-A6-47-0D-5B-27-F4-A1-39-7D-E6-59-D9-82-9F-D2-93-A6-75", // cai/holy_war.xml, TWEX pass first build (20 Dec 06:20), retuned for TWEX 0.8.2
        };

        public const string Older = "older";

        static Dictionary<string, byte[]> files;
        internal static byte[] Bytes(string kind, string id) { return Entry(kind + "/" + id + ".xml"); }
        internal static byte[] Entry(string name)
        {
            if (files == null)
            {
                files = new Dictionary<string, byte[]>();
                using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("presets.zip"))
                    if (s != null)
                        using (var z = new ZipArchive(s, ZipArchiveMode.Read))
                            foreach (var e in z.Entries)
                                using (var es = e.Open())
                                using (var ms = new MemoryStream()) { es.CopyTo(ms); files[e.FullName] = ms.ToArray(); }
            }
            byte[] b;
            return files.TryGetValue(name, out b) ? b : null;
        }
        internal static IEnumerable<string> Names() { Entry(""); return files.Keys; }

        static string Hash(byte[] b) { using (var h = SHA256.Create()) return BitConverter.ToString(h.ComputeHash(b)); }

        public static string Target(Install ins, string kind) { return Path.Combine(ins.ModData, kind == "cai" ? CaiFile : BaiFile); }

        // Which preset the mod's file is now: a preset id, Older for a replaced 1.1 preset, "own" for anything else,
        // or null when there is no file.
        public static string Current(Install ins, string kind)
        {
            try
            {
                var p = Target(ins, kind);
                if (!File.Exists(p)) return null;
                var h = Hash(File.ReadAllBytes(p));
                foreach (var pr in kind == "cai" ? Cai : Bai)
                {
                    if (pr.Id == "own") continue;
                    var b = Bytes(kind, pr.Id);
                    if (b != null && Hash(b) == h) return pr.Id;
                }
                return Retired.Contains(h) ? Older : "own";
            }
            catch { return null; }
        }

        public static string Apply(Install ins, string kind, Preset pr)
        {
            if (Install.GameRunning()) return "Close the game first: it reads the AI files when it starts.";
            var target = Target(ins, kind);
            var own = target + ".dlva_own";
            try
            {
                var cur = Current(ins, kind);
                if (cur == null) return "The mod has no " + Path.GetFileName(target) + " to replace.";
                if (pr.Id == cur) return pr.Name + " is already in use.";
                if (cur == "own") File.Copy(target, own, true);   // keep the mod's file, the newest one, before a preset replaces it
                if (pr.Id == "own")
                {
                    if (!File.Exists(own)) return "The mod's own file was not kept, so it can't be put back. Reinstalling the mod restores it.";
                    File.Copy(own, target, true);
                }
                else
                {
                    var b = Bytes(kind, pr.Id);
                    if (b == null) return "This launcher has no " + pr.Name + " file.";
                    File.WriteAllBytes(target, b);
                }
                Log.Write((kind == "cai" ? "campaign" : "battle") + " AI preset -> " + pr.Id);
                return (kind == "cai" ? "Campaign AI: " : "Battle AI: ") + pr.Name + ". It takes effect the next time the game starts.";
            }
            catch (Exception e) { return "Could not change the AI file: " + e.Message; }
        }
    }

    public class OptionPreset { public string Id, Name, Desc; public int Order; public string[] On = new string[0], Off = new string[0]; }

    // Options presets: which of DLVA's systems are on, from the DLVA TWEX pass (options/<id>.txt in presets.dat).
    // Each lists every non-core module as on or off, built against Systems' Needs, so a preset never leaves a system
    // on without what it needs.
    public static class OptionPresets
    {
        static List<OptionPreset> list;
        public static List<OptionPreset> All
        {
            get
            {
                if (list != null) return list;
                list = new List<OptionPreset>();
                try
                {
                    foreach (var n in Presets.Names().Where(x => x.StartsWith("options/") && x.EndsWith(".txt")).ToList())
                    {
                        var p = new OptionPreset { Id = Path.GetFileNameWithoutExtension(n) };
                        foreach (var line in System.Text.Encoding.UTF8.GetString(Presets.Entry(n)).Split('\n'))
                        {
                            int eq = line.IndexOf('='); if (eq < 0) continue;
                            string k = line.Substring(0, eq), v = line.Substring(eq + 1).Trim();
                            if (k == "name") p.Name = v; else if (k == "desc") p.Desc = v;
                            else if (k == "order") int.TryParse(v, out p.Order);
                            else if (k == "on") p.On = v.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries);
                            else if (k == "off") p.Off = v.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries);
                        }
                        if (p.Name != null) list.Add(p);
                    }
                }
                catch { }
                list = list.OrderBy(x => x.Order).ToList();
                return list;
            }
        }

        // The preset that matches the systems as they are now, or null. Systems not installed are left out.
        public static OptionPreset Current(Install ins)
        {
            foreach (var p in All)
            {
                bool ok = true;
                foreach (var f in p.On) { var s = Systems.Get(f); if (s != null && Systems.State(ins, s) == 0) { ok = false; break; } }
                if (ok) foreach (var f in p.Off) { var s = Systems.Get(f); if (s != null && Systems.State(ins, s) == 1) { ok = false; break; } }
                if (ok) return p;
            }
            return null;
        }

        public static string Apply(Install ins, OptionPreset p)
        {
            if (Install.GameRunning()) return "Close the game first: it reads the systems when it starts.";
            int moved = 0;
            try
            {
                Directory.CreateDirectory(Systems.OffDir(ins));
                foreach (var pair in p.On.Select(f => new { f, on = true }).Concat(p.Off.Select(f => new { f, on = false })))
                {
                    var s = Systems.Get(pair.f);
                    if (s == null || s.Core) continue;
                    int st = Systems.State(ins, s);
                    if (st == -1 || st == (pair.on ? 1 : 0)) continue;
                    var from = Path.Combine(pair.on ? Systems.OffDir(ins) : Systems.OnDir(ins), s.File + ".nut");
                    var to = Path.Combine(pair.on ? Systems.OnDir(ins) : Systems.OffDir(ins), s.File + ".nut");
                    if (File.Exists(to)) File.Delete(to);
                    File.Move(from, to);
                    moved++;
                }
            }
            catch (Exception e) { return "Could not switch the systems: " + e.Message; }
            Log.Write("options preset -> " + p.Id + " (" + moved + " systems moved)");
            return p.Name + ": " + p.On.Count(f => Systems.Get(f) != null && Systems.State(ins, Systems.Get(f)) == 1) + " systems on" +
                (p.Off.Length > 0 ? ", " + p.Off.Length + " off" : "") + ". It takes effect the next time the game starts.";
        }
    }
}
