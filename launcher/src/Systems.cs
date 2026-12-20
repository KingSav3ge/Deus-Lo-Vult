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

        public static readonly Preset[] Cai =
        {
            new Preset { Id = "own", Name = "DLVA personalities", Desc = "The mod's own: every realm has its own temperament, and it changes as rulers come and go." },
            new Preset { Id = "balanced", Name = "Balanced", Desc = "Expands when clearly stronger, keeps alliances most of the time, defends sensibly." },
            new Preset { Id = "expansionist", Name = "Expansionist", Desc = "Wants land: starts wars on a smaller edge, keeps more wars going, presses you harder." },
            new Preset { Id = "defensive", Name = "Defensive", Desc = "Holds what it has, rarely starts wars, makes peace early." },
            new Preset { Id = "opportunist", Name = "Opportunist", Desc = "Strikes neighbours already at war elsewhere; alliances last while they pay." },
            new Preset { Id = "loyal_ally", Name = "Loyal allies", Desc = "Almost never turns on allies, and joins wars against their enemies." },
            new Preset { Id = "merchant", Name = "Merchant", Desc = "Prefers trade to war: wars only on a large edge, seeks peace fast." },
            new Preset { Id = "horde", Name = "Horde", Desc = "All attack: little caution, few friends, many wars at once." },
            new Preset { Id = "minor_power", Name = "Minor powers", Desc = "Small and careful: avoids wars and asks stronger neighbours for protection." },
        };
        public static readonly Preset[] Bai =
        {
            new Preset { Id = "own", Name = "DLVA's own", Desc = "The mod's battle AI, from Deus Lo Vult 6.0." },
            new Preset { Id = "balanced", Name = "Balanced", Desc = "Middle values across the board." },
            new Preset { Id = "aggressive", Name = "Aggressive", Desc = "Closes fast, engages from further, sallies more readily." },
            new Preset { Id = "cautious", Name = "Cautious", Desc = "Holds formation, shoots longer, engages late." },
            new Preset { Id = "siege_defender", Name = "Siege defender", Desc = "Mans the walls and holds the streets." },
            new Preset { Id = "engine_defaults", Name = "M2EX defaults", Desc = "Every setting taken out, so the engine's own values apply." },
        };

        static Dictionary<string, byte[]> files;
        static byte[] Bytes(string kind, string id)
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
            return files.TryGetValue(kind + "/" + id + ".xml", out b) ? b : null;
        }

        static string Hash(byte[] b) { using (var h = SHA256.Create()) return BitConverter.ToString(h.ComputeHash(b)); }

        public static string Target(Install ins, string kind) { return Path.Combine(ins.ModData, kind == "cai" ? CaiFile : BaiFile); }

        // Which preset the mod's file is now: a preset id, "own" for anything else, or null when there is no file.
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
                return "own";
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
}
