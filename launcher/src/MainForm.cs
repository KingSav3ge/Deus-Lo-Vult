// Deus Lo Vult: Ascendance launcher - the window: five sections on DLVA's world map, lit in gold.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace DlvaLauncher
{
    public class MainForm : Form
    {
        const float W = 1100, H = 660;
        readonly float scale;
        readonly Kit k = new Kit();
        readonly Install ins;
        readonly Settings set;
        string page = "play";
        CampaignFacts facts;
        List<Check> checks;
        List<SaveFile> saves;
        Bitmap bgCache;
        float scrollY, scrollMax; string hoverDesc;

        // the start being watched
        Process game; DateTime startedAt; Timer watch;
        string status, lastStart, lastTail, message; Color statusCol = C.Body, lastCol = C.Muted;

        // A window with no border has no system menu, and Windows then may show a plain icon on the taskbar and won't
        // minimise it from there. Giving it the menu and the minimise style keeps the DLVA icon on the taskbar.
        protected override CreateParams CreateParams
        {
            get
            {
                var cp = base.CreateParams;
                cp.Style |= 0x00080000 | 0x00020000;   // WS_SYSMENU | WS_MINIMIZEBOX
                return cp;
            }
        }

        public MainForm(Install install, Settings settings)
        {
            ins = install; set = settings;
            using (var g = CreateGraphics()) scale = Math.Max(1f, g.DpiX / 96f);
            Text = "Deus Lo Vult: Ascendance";
            FormBorderStyle = FormBorderStyle.None;
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size((int)(W * scale), (int)(H * scale));
            DoubleBuffered = true;
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
            KeyPreview = true;
            ShowIcon = true; ShowInTaskbar = true;
            try { Icon = Art.AppIcon(); } catch { }
            lastStart = set.Get("last_start");
            if (set.Get("last_ok") == "0") lastCol = C.Bad; else if (lastStart != null) lastCol = C.Good;
            note = new TextBox { Multiline = true, ScrollBars = ScrollBars.Vertical, AcceptsReturn = true, Visible = false,
                                 BorderStyle = BorderStyle.None, BackColor = Color.FromArgb(32, 24, 16), ForeColor = C.Body,
                                 Font = new Font("Verdana", 12.5f * scale, FontStyle.Regular, GraphicsUnit.Pixel) };
            Controls.Add(note);
            Refresh2();
        }

        void Refresh2()
        {
            facts = CampaignFacts.Read(ins.HasMod ? ins.DescrStrat : null);
            checks = Launch.Checks(ins);
            saves = ins.HasMod ? SaveFile.List(ins.SavesDir) : new List<SaveFile>();
            if (game == null) { status = Summary(); statusCol = C.Body; }
            Invalidate();
        }

        string Summary()
        {
            var bits = new List<string>();
            bits.Add(set.On("windowed") ? "In a window" : "Full screen");
            bits.Add(set.On("skip_videos") ? "intro videos skipped" : "intro videos on");
            if (set.On("trace_log")) bits.Add("detailed game log on");
            return string.Join(", ", bits) + ". Change these in Settings.";
        }

        // ------------------------------------------------------------------ painting
        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            k.Begin(g);
            g.ScaleTransform(scale, scale);
            DrawBackground(g);
            DrawTopBar();
            DrawRail();
            var content = new RectangleF(280, 50, 804, 594);
            switch (page)
            {
                case "play": DrawPlay(content); break;
                case "settings": DrawSettings(content); break;
                case "saves": DrawSaves(content); break;
                case "logs": DrawLogs(content); break;
                case "options": DrawOptions(content); break;
                case "presets": DrawPresets(content); break;
                default: DrawAbout(content); break;
            }
            using (var p = new Pen(C.Edge, 1f)) g.DrawRectangle(p, 0, 0, W - 1, H - 1);
        }

        void DrawBackground(Graphics g)
        {
            if (bgCache == null)
            {
                var src = Art.Get("background.jpg");
                bgCache = new Bitmap((int)W, (int)H);
                using (var bg = Graphics.FromImage(bgCache))
                {
                    bg.InterpolationMode = InterpolationMode.HighQualityBicubic;
                    float s = Math.Max(W / src.Width, H / src.Height);
                    float w = src.Width * s, h = src.Height * s;
                    bg.DrawImage(src, (W - w) / 2, (H - h) / 2, w, h);
                }
            }
            g.DrawImage(bgCache, 0, 0, W, H);
        }

        void DrawTopBar()
        {
            k.Fill(new RectangleF(0, 0, W, 34), Color.FromArgb(205, 44, 30, 14), Color.Empty, 0);
            using (var p = new Pen(C.Edge)) k.G.DrawLine(p, 0, 34, W, 34);
            k.Image("tab_faiths.png", new RectangleF(10, 5, 24, 24));
            k.Text("Deus Lo Vult: Ascendance", Kit.Serif(16), C.Muted, new RectangleF(40, 8, 400, 22), 0, false, false);
            var min = new RectangleF(W - 92, 2, 44, 30); var cls = new RectangleF(W - 46, 2, 44, 30);
            if (k.IsHot("min")) k.Fill(min, Color.FromArgb(90, 246, 204, 131), Color.Empty, 3);
            if (k.IsHot("close")) k.Fill(cls, Color.FromArgb(170, 150, 40, 20), Color.Empty, 3);
            using (var p = new Pen(C.Muted, 1.5f))
            {
                k.G.DrawLine(p, min.X + 16, 21, min.X + 28, 21);
                k.G.DrawLine(p, cls.X + 16, 11, cls.X + 28, 23); k.G.DrawLine(p, cls.X + 28, 11, cls.X + 16, 23);
            }
            k.Area("min", min, () => WindowState = FormWindowState.Minimized);
            k.Area("close", cls, Close);
        }

        static readonly string[,] Tabs =
        {
            { "play", "Play", "Start the campaign", "tab_faiths.png" },
            { "options", "Options", "Switch systems on or off", "faith_orthodox.png" },
            { "presets", "AI presets", "Campaign and battle AI", "tab_realm.png" },
            { "settings", "Settings", "Window, videos, log", "tab_tech.png" },
            { "saves", "Saves", "Your campaigns", "tab_victories.png" },
            { "logs", "Logs and bug report", "When the game fails", "faith_judaism.png" },
            { "about", "Credits", "The mods DLVA draws on", "faith_catholic.png" },
        };

        void DrawRail()
        {
            var r = new RectangleF(16, 50, 250, 594);
            k.Panel(r);
            float x = r.X + 28, w = r.Width - 56, y = r.Y + 30;
            k.Image("title_small.png", new RectangleF(x + (w - 190) / 2, y, 190, 21));
            k.Image("subtitle.png", new RectangleF(x + (w - 120) / 2, y + 26, 120, 11));
            k.Rule(x, y + 44, w);
            y += 60;
            for (int i = 0; i < Tabs.GetLength(0); i++)
            {
                string id = Tabs[i, 0];
                var b = new RectangleF(x - 4, y, w + 8, 52);
                bool on = page == id, hot = k.IsHot("tab:" + id);
                if (on) k.Fill(b, Color.FromArgb(140, 120, 86, 40), C.Gold, 4);
                else if (hot) k.Fill(b, Color.FromArgb(90, 120, 86, 40), C.Edge, 4);
                k.Image(Tabs[i, 3], new RectangleF(b.X + 6, b.Y + 6, 40, 40));
                k.Text(Tabs[i, 1], Kit.Sans(13.5f), on ? C.Gold : C.Body, new RectangleF(b.X + 54, b.Y + 8, b.Width - 58, 20), 0, false, true);
                k.Text(Tabs[i, 2], Kit.Sans(11), C.Dim, new RectangleF(b.X + 54, b.Y + 28, b.Width - 58, 18), 0, false, true);
                var go = id;
                k.Area("tab:" + id, b, () => { page = go; message = null; scrollY = 0; PlaceNote(); if (go != "play") Refresh2(); Invalidate(); });
                y += 56;
            }
            k.Text(ins.ModLabel + (ins.HasExe ? " · M2EX " + ins.M2exVersion() : ""), Kit.Sans(10.5f), C.Dim, new RectangleF(x - 6, r.Bottom - 64, w + 12, 16), 1, false, true);
            k.Text("Launcher " + Program.Version + " · T!DEMARCH Studios", Kit.Sans(10.5f), C.Dim, new RectangleF(x - 6, r.Bottom - 48, w + 12, 16), 1, false, true);
        }

        // ------------------------------------------------------------------ Play
        void DrawPlay(RectangleF c)
        {
            float cx = c.X + c.Width / 2;
            var st = k.G.Save();
            k.G.SetClip(new RectangleF(0, 35, W, H - 35));
            k.Image("aureole.png", new RectangleF(cx - 260, c.Y - 150, 520, 520));
            k.G.Restore(st);
            k.Image("title.png", new RectangleF(cx - 299, c.Y + 22, 598, 54));
            k.Image("subtitle.png", new RectangleF(cx - 157.5f, c.Y + 86, 315, 29));
            k.Text("The world in the year of Our Lord 1180", Kit.SerifItalic(19), Color.FromArgb(255, 241, 207), new RectangleF(c.X, c.Y + 122, c.Width, 26), 1, false, true);
            k.Image("frieze.png", new RectangleF(c.X, c.Y + 156, c.Width, 50));

            var f = new[] { new[] { "Starts", facts.Start }, new[] { "Clock", facts.Clock }, new[] { "Map", facts.Settlements }, new[] { "Realms", facts.Playable } }
                .Where(a => a[1] != null).ToList();
            float y = c.Y + 218;
            if (f.Count > 0)
            {
                float cw = (c.Width - 8 * (f.Count - 1)) / f.Count;
                for (int i = 0; i < f.Count; i++)
                {
                    var r = new RectangleF(c.X + i * (cw + 8), y, cw, 54);
                    k.Fill(r, C.Glass, C.Edge, 5);
                    k.Text(f[i][0], Kit.Sans(11), C.Muted, new RectangleF(r.X + 10, r.Y + 7, r.Width - 20, 16), 0, false, false);
                    k.Text(f[i][1], Kit.Serif(19), C.Gold, new RectangleF(r.X + 10, r.Y + 23, r.Width - 20, 24), 0, false, true);
                }
                y += 66;
            }
            var box = new RectangleF(c.X, y, c.Width, 18 + checks.Count * 21);
            k.Fill(box, C.Glass, C.Edge, 5);
            for (int i = 0; i < checks.Count; i++)
            {
                var ch = checks[i];
                k.Dot(box.X + 12, box.Y + 13 + i * 21, ch.Level == 0 ? C.Good : ch.Level == 1 ? C.Warn : C.Bad);
                k.Text(ch.Text, Kit.Sans(13), C.Body, new RectangleF(box.X + 30, box.Y + 9 + i * 21, box.Width - 40, 19), 0, false, false);
            }

            // what differs from DLVA's own setup, with one button back to it (from AWiTW launcher 2.0)
            y = box.Bottom + 8;
            var ch2 = Changes();
            var sum = new RectangleF(c.X, y, c.Width, 50);
            k.Fill(sum, ch2.Count > 0 ? C.CardOn : C.Glass, ch2.Count > 0 ? C.Gold : C.Edge, 5);
            k.Text(ch2.Count == 0 ? "DLVA as it comes: every system on, DLVA's own campaign and battle AI, the usual settings."
                                  : "Changed from DLVA as it comes: " + string.Join("; ", ch2) + ".",
                   Kit.Sans(12.5f), ch2.Count > 0 ? C.Gold : C.Body, new RectangleF(sum.X + 12, sum.Y + 7, sum.Width - (ch2.Count > 0 ? 196 : 24), 38), 0, true, false);
            if (ch2.Count > 0) k.Button("reset", "Back to DLVA as it comes", new RectangleF(sum.Right - 182, sum.Y + 8, 174, 34), 0, ResetAll);

            bool can = checks.All(x => x.Level < 2) && game == null;
            var play = new RectangleF(c.X, c.Bottom - 72, 270, 72);
            k.Button("play", game != null ? "STARTING" : "PLAY", play, 2, () => { if (can) Play(); else Refresh2(); });
            if (!can && game == null)
                using (var b = new SolidBrush(Color.FromArgb(120, 30, 20, 10))) k.G.FillRectangle(b, play.X + 10, play.Y + 10, play.Width - 20, play.Height - 20);
            var sr = new RectangleF(play.Right + 16, play.Y + 10, c.Right - play.Right - 16, 52);
            k.Fill(sr, C.Glass, C.Edge, 5);
            bool lastFailed = game == null && can && statusCol == C.Body && set.Get("last_ok") == "0" && lastStart != null;
            string line = !can && game == null ? "Fix the red line above first. The checks run again when you press Play." :
                lastFailed ? "Last start, " + lastStart + " Logs and bug report shows why." : status;
            k.Text(line, Kit.Sans(12.5f), game == null && !can || lastFailed ? C.Bad : statusCol, new RectangleF(sr.X + 12, sr.Y + 8, sr.Width - 24, sr.Height - 12), 0, true, false);
        }

        List<string> Changes()
        {
            var r = new List<string>();
            if (Directory.Exists(Systems.OffDir(ins)))
            {
                var off = Systems.All.Where(x => Systems.State(ins, x) == 0).Select(x => x.Name).ToList();
                var op = off.Count > 0 ? OptionPresets.Current(ins) : null;
                if (op != null) r.Add("the " + op.Name + " options (" + off.Count + " systems off)");
                else if (off.Count > 0) r.Add(off.Count == 1 ? off[0] + " off" : off.Count + " systems off");
            }
            if (ins.HasMod)
                foreach (var kind in new[] { "cai", "bai" })
                {
                    var cur = Presets.Current(ins, kind);
                    if (cur == Presets.Older) r.Add("an older launcher preset for the " + (kind == "cai" ? "campaign AI" : "battle AI"));
                    else if (cur != null && cur != "own")
                    {
                        var p = (kind == "cai" ? Presets.Cai : Presets.Bai).First(x => x.Id == cur);
                        r.Add(p.Name + (kind == "cai" ? " campaign AI" : " battle AI"));
                    }
                }
            var sc = set.Changed();
            if (sc.Count > 0) r.Add(sc.Count == 1 ? "the setting \u201c" + sc[0] + "\u201d " + (Settings.Options.First(o => o.Name == sc[0]).Default ? "off" : "on") : sc.Count + " settings changed");
            return r;
        }

        void ResetAll()
        {
            if (Install.GameRunning()) { status = "Close the game first, then press it again."; statusCol = C.Bad; Invalidate(); return; }
            var notes = new List<string>();
            foreach (var x in Systems.All.Where(a => Systems.State(ins, a) == 0).ToList())
            {
                List<SystemInfo> also;
                if (Systems.State(ins, x) == 0) { var m = Systems.Flip(ins, x, out also); if (m.StartsWith("Could")) notes.Add(m); }
            }
            foreach (var kind in new[] { "cai", "bai" })
            {
                var cur = ins.HasMod ? Presets.Current(ins, kind) : null;
                if (cur != null && cur != "own")
                {
                    var m = Presets.Apply(ins, kind, (kind == "cai" ? Presets.Cai : Presets.Bai)[0]);
                    if (!m.StartsWith("Campaign AI") && !m.StartsWith("Battle AI")) notes.Add(m);
                }
            }
            set.ResetOptions();
            Log.Write("reset to DLVA as it comes" + (notes.Count > 0 ? ": " + string.Join(" ", notes) : ""));
            status = notes.Count == 0 ? "Back to DLVA as it comes: every system on, DLVA's own AI, the usual settings." : string.Join(" ", notes);
            statusCol = notes.Count == 0 ? C.Good : C.Bad;
            Invalidate();
        }

        void Play()
        {
            Refresh2();
            if (checks.Any(x => x.Level >= 2)) return;
            try
            {
                game = Launch.Start(ins, set);
                startedAt = DateTime.Now;
                if (game == null)
                {
                    Log.Write("M2EX started through the shell, which gave no process to watch");
                    status = "M2EX was asked to start. Windows gave the launcher no way to watch it this time.";
                    statusCol = C.Body;
                    Invalidate();
                    return;
                }
                status = "Starting M2EX. If the game closes in the first 20 seconds, the launcher shows why.";
                statusCol = C.Body;
                watch = new Timer { Interval = 250 };
                watch.Tick += Watch;
                watch.Start();
            }
            catch (Exception ex)
            {
                game = null;
                Log.Write("could not start M2EX: " + ex);
                status = "Windows could not start M2EX: " + ex.Message;
                statusCol = C.Bad;
            }
            Invalidate();
        }

        void Watch(object sender, EventArgs e)
        {
            double secs = (DateTime.Now - startedAt).TotalSeconds;
            bool exited;
            try { exited = game == null || game.HasExited; } catch { exited = false; }   // a shell start we may not see: treat as running
            if (exited)
            {
                watch.Stop();
                int code = 0; try { code = game.ExitCode; } catch { }
                lastTail = Launch.LogTail(ins, startedAt, 14);
                lastStart = startedAt.ToString("d MMM, h:mm tt", CultureInfo.InvariantCulture) + ": the game closed after " + (int)secs + " seconds (exit code " + code + ").";
                lastCol = C.Bad;
                Log.Write("M2EX closed after " + (int)secs + " s, exit code " + code + (lastTail != null ? "; system.log ends:\r\n" + lastTail : "; no new system.log"));
                set.Set("last_start", lastStart); set.Set("last_ok", "0"); set.Save();
                game = null;
                status = "The game closed after " + (int)secs + " seconds. See Logs and bug report for why.";
                statusCol = C.Bad;
                page = "logs";
                Refresh2();
                return;
            }
            if (secs >= 20)
            {
                watch.Stop();
                lastStart = startedAt.ToString("d MMM, h:mm tt", CultureInfo.InvariantCulture) + ": the game started and was still running after 20 seconds.";
                lastCol = C.Good;
                Log.Write("M2EX still running after 20 s" + (Launch.ReachedMenu(ins, startedAt) ? " (log reached the menu)" : ""));
                set.Set("last_start", lastStart); set.Set("last_ok", "1"); set.Save();
                game = null;
                status = "The game is running.";
                statusCol = C.Good;
                if (set.On("close_after")) { Close(); return; }
                Invalidate();
            }
        }

        // ------------------------------------------------------------------ section pages
        RectangleF Page(RectangleF c, string title, string intro, Color introCol)
        {
            k.Panel(c);
            var r = new RectangleF(c.X + 28, c.Y + 26, c.Width - 56, c.Height - 52);
            k.Text(title, Kit.Serif(32), C.Gold, new RectangleF(r.X, r.Y, r.Width, 40), 0, false, true);
            k.Text(intro, Kit.Sans(13), introCol, new RectangleF(r.X, r.Y + 44, r.Width, 36), 0, true, false);
            float iy = r.Y + 44 + Math.Min(36, k.Measure(intro, Kit.Sans(13), r.Width).Height) + 6;
            k.Rule(r.X, iy, r.Width);
            return new RectangleF(r.X, iy + 22, r.Width, r.Bottom - iy - 22);
        }

        void DrawSettings(RectangleF c)
        {
            var r = Page(c, "Settings", "Given to M2EX each time you play. Nothing inside the mod is changed.", C.Muted);
            float y = r.Y;
            foreach (var o in Settings.Options)
            {
                bool on = set.On(o.Id);
                float rh = Math.Min(54, (r.Height - 4 * (Settings.Options.Length - 1)) / Settings.Options.Length);
                var card = new RectangleF(r.X, y, r.Width, rh);
                k.Fill(card, on ? C.CardOn : C.Card, on ? C.Gold : C.EdgeDim, 4);
                k.Text(o.Name, Kit.Serif(16.5f), on ? C.Gold : C.Muted, new RectangleF(card.X + 14, card.Y + rh / 2 - 19, card.Width - 140, 21), 0, false, true);
                k.Text(o.Desc, Kit.Sans(11.5f), C.Body, new RectangleF(card.X + 14, card.Y + rh / 2 + 2, card.Width - 140, 17), 0, false, false);
                var id = o.Id;
                k.Button("opt:" + id, on ? "On" : "Off", new RectangleF(card.Right - 104, card.Y + (rh - 32) / 2, 92, 32), on ? 1 : 0,
                    () => { set.Flip(id); Log.Write("setting " + id + " -> " + (set.On(id) ? "on" : "off")); Refresh2(); });
                y += rh + 4;
            }
        }

        void DrawSaves(RectangleF c)
        {
            var r = Page(c, "Saves", saves.Count == 0 ? "No DLVA saves yet in mods\\" + ins.ModName + "\\saves." :
                "Your DLVA campaigns, newest first. A save keeps the clock it was started with.", C.Muted);
            float y = r.Y;
            int shown = 0;
            foreach (var s in saves)
            {
                if (y + 46 > r.Bottom - 58) break;
                var card = new RectangleF(r.X, y, r.Width, 44);
                k.Fill(card, C.Card, C.EdgeDim, 4);
                k.Image(shown % 2 == 0 ? "faith_catholic.png" : "faith_islam.png", new RectangleF(card.X + 8, card.Y + 6, 32, 32));
                k.Text(s.Name, Kit.Serif(17), C.Gold, new RectangleF(card.X + 50, card.Y + 12, card.Width - 330, 22), 0, false, true);
                k.Text(When(s.When), Kit.Sans(12.5f), C.Muted, new RectangleF(card.Right - 270, card.Y + 14, 180, 18), 0, false, false);
                k.Text(SizeText(s.Bytes), Kit.Sans(12.5f), C.Dim, new RectangleF(card.Right - 90, card.Y + 14, 78, 18), 2, false, false);
                y += 50; shown++;
            }
            if (saves.Count > shown) k.Text("and " + (saves.Count - shown) + " more in the saves folder", Kit.Sans(12), C.Dim, r.X, y, r.Width);
            float by = r.Bottom - 44;
            k.Button("opensaves", "Open the saves folder", new RectangleF(r.X, by, 190, 42), 0, () => Open(ins.SavesDir));
            k.Button("backup", "Back up all saves", new RectangleF(r.X + 200, by, 170, 42), 0, () => { message = Launch.BackupSaves(ins); Invalidate(); });
            if (message != null) k.Text(message, Kit.Sans(12), C.Good, new RectangleF(r.X + 384, by + 4, r.Width - 384, 36), 0, true, false);
        }

        void DrawLogs(RectangleF c)
        {
            var r = Page(c, "Logs and bug report", lastStart != null ? "Last start, " + lastStart : "No start from this launcher yet.", lastStart != null ? lastCol : C.Muted);
            string tail = lastTail ?? Launch.Tail(ins.SystemLog, 8);
            var well = new RectangleF(r.X, r.Y, r.Width, 140);
            k.Fill(well, C.Well, C.EdgeDim, 4);
            k.Text(tail != null ? "The game's log (system.log.txt) ends with:" : "There is no game log yet.", Kit.Sans(11.5f), C.Muted, new RectangleF(well.X + 10, well.Y + 7, well.Width - 20, 16), 0, false, false);
            if (tail != null) k.Text(tail, Kit.Mono(11.5f), C.Body, new RectangleF(well.X + 10, well.Y + 26, well.Width - 20, well.Height - 32), 0, false, false);
            float y = well.Bottom + 10;
            k.Text(message ?? "To report a bug, write what happened below: where (realm, turn, town or battle) and what you did just before. " +
                   "Make bug report zips it with the game's logs, the launcher's log and settings, the versions and your newest save, " +
                   "with your Windows user name taken out of the logs.", Kit.Sans(12), message != null ? (message.StartsWith("Could") ? C.Bad : C.Good) : C.Body,
                   new RectangleF(r.X, y, r.Width, 48), 0, true, false);
            y += 52;
            var nr = new RectangleF(r.X, y, r.Width, r.Bottom - y - 56);
            k.Fill(new RectangleF(nr.X - 1, nr.Y - 1, nr.Width + 2, nr.Height + 2), Color.Empty, C.Edge, 2);
            if (noteRect != nr) { noteRect = nr; BeginInvoke(new Action(PlaceNote)); }
            float by = r.Bottom - 46;
            k.Button("report", "Make bug report", new RectangleF(r.X, by - 4, 200, 50), 2, MakeReport);
            k.Button("openlogs", "Open the logs folder", new RectangleF(r.X + 212, by, 180, 42), 0, () => { try { Directory.CreateDirectory(ins.LogDir); } catch { } Open(ins.LogDir); });
            k.Button("rebuild", "Rebuild the map", new RectangleF(r.X + 402, by, 160, 42), 0, () => { message = Launch.RebuildMap(ins); Refresh2(); });
        }

        // the box for the player's own words is a real text box, placed where the Logs page draws its frame
        TextBox note; RectangleF noteRect;
        void PlaceNote()
        {
            bool show = page == "logs" && noteRect.Width > 0;
            if (show) note.Bounds = new Rectangle((int)(noteRect.X * scale), (int)(noteRect.Y * scale), (int)(noteRect.Width * scale), (int)(noteRect.Height * scale));
            if (note.Visible != show) note.Visible = show;
        }

        void MakeReport()
        {
            string err;
            var zip = BugReport.Make(ins, set, lastStart, note.Text, out err);
            if (zip == null) { message = "Could not make the bug report: " + err; Invalidate(); return; }
            message = "Saved " + Path.GetFileName(zip) + " on your Desktop. Send it with your report.";
            note.Text = "";
            Invalidate();
            try { Process.Start("explorer.exe", "/select,\"" + zip + "\""); } catch { }
        }

        static readonly string[][] Credits =
        {
            new[] { "Deus Lo Vult 6.0 and 6.2", "The original DLV team. Their mod is the base of DLVA, used with credit now that the team is inactive." },
            new[] { "DLV BB 4.36 (Battlefield Balanced)", "The Battle Balance sub-mod: its campaign systems, rebuilt as DLVA's Battle Balance module, and its walls and formations." },
            new[] { "M2EX", "The engine that runs the mod, its script system and its tools." },
            new[] { "Medieval II: Total War Kingdoms", "Creative Assembly and SEGA: campaign content and the official soundtrack by Richard Vaughan, Jeff van Dyck and Angela van Dyck." },
            new[] { "Vanilla Kingdoms Uncompromised", "110 units with their art and recruitment, and the Kingdoms music." },
            new[] { "Europa Barbarorum II", "The EB team: units for the minor peoples (Bedouin, Yemeni, Habesha, Saharan, Alan and others), and the ideas behind DLVA's climes, provinces and province offices." },
            new[] { "0 A.D. music", "Seven tracks by Omri Lahav, composed for 0 A.D. (Wildfire Games), under CC BY-SA, by way of Europa Barbarorum II." },
            new[] { "Rise of Quetzal", "Units for 12 Mesoamerican realms." },
            new[] { "Stainless Steel (Czech submod)", "Units for Bohemia." },
            new[] { "Shaoding", "Units for the Khitan and the Uyghurs." },
            new[] { "Tsardoms Total War", "Balkan units, with the team's leave, and ancillary pictures." },
            new[] { "ROCSS library", "Unit cards, faction buttons and music for several cultures." },
            new[] { "Broken Crescent and BCBuff", "WeekendGeneral and vsivak (Buff and Shine), and Aeranis's Broken Crescent soundtrack: the ideas, dates and pictures behind DLVA's 1180 stories, and music." },
            new[] { "Labels Redone 2.9", "The fonts of the campaign map's labels." },
            new[] { "Deceased Characters Sur-Nicknames", "The idea behind DLVA's family names." },
            new[] { "Divide and Conquer", "The ideas behind five of DLVA's systems: AI watch, rebel push, war watch, faction revival and unit upgrades. None of its files are used." },
            new[] { "Also drawn on", "WotNBalticEx, CRPFR, GR Release 1.0 and Roar of Conquest." },
        };

        void DrawAbout(RectangleF c)
        {
            var r = Page(c, "Credits", "Deus Lo Vult: Ascendance carries Deus Lo Vult 6.0 and 6.2 onto a full world map under M2EX, " +
                "with content from these mods and teams. A T!DEMARCH Studios revival project: no personal credit owed or desired.", C.Muted);
            var view = new RectangleF(r.X, r.Y, r.Width - 14, r.Height - 54);
            var st = k.G.Save();
            k.G.SetClip(new RectangleF(view.X, view.Y, view.Width + 4, view.Height));
            float y = view.Y - scrollY;
            foreach (var cr in Credits)
            {
                var dh = k.Measure(cr[1], Kit.Sans(12.5f), view.Width).Height;
                k.Text(cr[0], Kit.Serif(18), C.Gold, new RectangleF(view.X, y, view.Width, 23), 0, false, true);
                k.Text(cr[1], Kit.Sans(12.5f), C.Body, new RectangleF(view.X, y + 23, view.Width, dh + 4), 0, true, false);
                y += 23 + dh + 12;
            }
            k.G.Restore(st);
            scrollMax = Math.Max(0, y + scrollY - view.Y - view.Height);
            if (scrollMax > 0)
            {
                float th = view.Height * view.Height / (view.Height + scrollMax);
                float ty = view.Y + (view.Height - th) * (scrollY / scrollMax);
                k.Fill(new RectangleF(view.Right + 8, ty, 5, th), Color.FromArgb(180, 246, 204, 131), Color.Empty, 2);
            }
            float by = r.Bottom - 42;
            int bx = 0;
            foreach (var cf in new[] { "CREDITS-EBII.md", "CREDITS-MUSIC.md" })
            {
                var p = ins.ModDir == null ? null : Path.Combine(ins.ModDir, cf);
                if (p != null && File.Exists(p))
                {
                    var label = cf.Contains("MUSIC") ? "Music credits" : "EB II and 0 A.D. credits";
                    k.Button("cr:" + cf, label, new RectangleF(r.X + bx, by, 190, 40), 0, () => Open(p));
                    bx += 200;
                }
            }
            k.Button("opengame", "Game folder", new RectangleF(r.X + bx, by, 140, 40), 0, () => Open(ins.Game));
            k.Button("openmod", "Mod folder", new RectangleF(r.X + bx + 150, by, 130, 40), 0, () => Open(ins.ModDir));
        }

        // ------------------------------------------------------------------ Options: script systems on and off
        void DrawOptions(RectangleF c)
        {
            var r = Page(c, "Options", "DLVA's systems, switched on or off for the next start. Nine more switches are in the game itself, " +
                "under Ledger > Options, saved with each campaign.", C.Muted);
            // presets from the DLVA TWEX pass: one press sets every system
            var ops = OptionPresets.All;
            float top = r.Y;
            if (ops.Count > 0 && Systems.All.Any(x => Systems.State(ins, x) != -1))
            {
                var curOp = OptionPresets.Current(ins);
                k.Text("Presets", Kit.Serif(16), C.Gold, new RectangleF(r.X, r.Y + 8, 70, 22), 0, false, true);
                float bx = r.X + 74, bw = (r.Right - bx - 8 * (ops.Count - 1)) / ops.Count;
                foreach (var p in ops)
                {
                    var pr = p; bool on = curOp == p;
                    var b = new RectangleF(bx, r.Y, bw, 36);
                    k.Button("opre:" + p.Id, p.Name, b, on ? 1 : 0, () => { message = OptionPresets.Apply(ins, pr); Invalidate(); });
                    if (k.IsHot("opre:" + p.Id)) hoverDesc = p.Name + ": " + p.Desc;
                    bx += bw + 8;
                }
                top = r.Y + 46;
            }
            var view = new RectangleF(r.X, top, r.Width, r.Bottom - 40 - top);
            var st = k.G.Save();
            k.G.SetClip(new RectangleF(view.X - 4, view.Y, view.Width + 8, view.Height));
            float colW = (r.Width - 16) / 2, y = view.Y - scrollY;
            bool anyInstalled = false;
            foreach (var g in Systems.Groups)
            {
                var items = Systems.All.Where(x => x.Group == g && Systems.State(ins, x) != -1).ToList();
                if (items.Count == 0) continue;
                anyInstalled = true;
                k.Text(g, Kit.Serif(17), C.Gold, new RectangleF(view.X, y, view.Width, 22), 0, false, true);
                y += 26;
                for (int i = 0; i < items.Count; i++)
                {
                    var it = items[i];
                    float x = view.X + (i % 2) * (colW + 16), yy = y + (i / 2) * 36;
                    bool on = Systems.State(ins, it) == 1;
                    var row = new RectangleF(x, yy, colW, 32);
                    bool hot = k.IsHot("sys:" + it.File);
                    k.Fill(row, on ? C.CardOn : C.Card, hot ? C.Gold : on ? C.Edge : C.EdgeDim, 4);
                    k.Text(it.Name + (it.AllMods ? " *" : ""), Kit.Sans(12.5f), on ? C.Body : C.Dim, new RectangleF(x + 10, yy + 8, colW - 70, 18), 0, false, true);
                    var pill = new RectangleF(row.Right - 52, yy + 6, 44, 20);
                    k.Fill(pill, on ? Color.FromArgb(230, 196, 150, 66) : Color.FromArgb(200, 40, 30, 20), on ? C.Gold : C.EdgeDim, 10);
                    k.Text(on ? "On" : "Off", Kit.Sans(11), on ? C.Ink : C.Dim, new RectangleF(pill.X, pill.Y + 3, pill.Width, 16), 1, false, false);
                    if (hot) hoverDesc = it.Desc;
                    var sys = it;
                    if (view.Contains(row.X + 1, Math.Max(row.Y, view.Y) + 1) && row.Bottom > view.Y && row.Y < view.Bottom)
                        k.Area("sys:" + it.File, RectangleF.Intersect(row, view), () => { List<SystemInfo> also; message = Systems.Flip(ins, sys, out also); Invalidate(); });
                }
                y += ((items.Count + 1) / 2) * 36 + 8;
            }
            k.G.Restore(st);
            scrollMax = Math.Max(0, y + scrollY - view.Y - view.Height);
            if (scrollMax > 0)
            {
                float th = view.Height * view.Height / (view.Height + scrollMax);
                float ty = view.Y + (view.Height - th) * (scrollY / scrollMax);
                k.Fill(new RectangleF(view.Right + 6, ty, 5, th), Color.FromArgb(180, 246, 204, 131), Color.Empty, 2);
            }
            string foot = !anyInstalled ? "No DLVA systems found in " + Systems.OnDir(ins) + "." :
                message ?? hoverDesc ?? "Point at a preset or a system to read what it does. * also runs in your other M2EX mods. The mouse wheel scrolls.";
            k.Text(foot, Kit.Sans(12), message != null ? (message.StartsWith("Could") || message.StartsWith("Close") ? C.Bad : C.Good) : C.Muted,
                new RectangleF(r.X, r.Bottom - 34, r.Width, 34), 0, true, false);
            hoverDesc = null;
        }

        // ------------------------------------------------------------------ AI presets
        void DrawPresets(RectangleF c)
        {
            var r = Page(c, "AI presets", "Pick how the campaign AI and the battle AI behave. The game reads them when it starts.", C.Muted);
            float colW = (r.Width - 24) / 2;
            DrawPresetList("cai", "Campaign AI", Presets.Cai, new RectangleF(r.X, r.Y, colW, r.Height - 56));
            DrawPresetList("bai", "Battle AI", Presets.Bai, new RectangleF(r.X + colW + 24, r.Y, colW, r.Height - 56));
            string foot = message ?? hoverDesc ?? "The presets other than DLVA's own were built with TWEX 0.8.1 from DLVA's own AI, keeping every realm's personality, and haven't been played yet. DLVA's own stays kept, so you can always go back.";
            k.Text(foot, Kit.Sans(12), message != null ? (message.StartsWith("Could") || message.StartsWith("Close") || message.StartsWith("The mod") ? C.Bad : C.Good) : C.Muted,
                new RectangleF(r.X, r.Bottom - 48, r.Width, 48), 0, true, false);
            hoverDesc = null;
        }

        void DrawPresetList(string kind, string title, Preset[] list, RectangleF r)
        {
            k.Text(title, Kit.Serif(19), C.Gold, new RectangleF(r.X, r.Y, r.Width, 24), 0, false, true);
            string cur = ins.HasMod ? Presets.Current(ins, kind) : null;
            float y = r.Y + 30, h = Math.Min(38, (r.Bottom - y) / list.Length - 4);
            foreach (var p in list)
            {
                bool on = cur == p.Id, hot = k.IsHot("pre:" + kind + p.Id);
                var row = new RectangleF(r.X, y, r.Width, h);
                k.Fill(row, on ? C.CardOn : C.Card, on ? C.Gold : hot ? C.Edge : C.EdgeDim, 4);
                using (var pen = new Pen(on ? C.Gold : C.Dim, 1.5f)) k.G.DrawEllipse(pen, row.X + 10, row.Y + h / 2 - 7, 14, 14);
                if (on) using (var b = new SolidBrush(C.Gold)) k.G.FillEllipse(b, row.X + 13.5f, row.Y + h / 2 - 3.5f, 7, 7);
                k.Text(p.Name, Kit.Serif(16), on ? C.Gold : C.Body, new RectangleF(row.X + 34, row.Y + h / 2 - 10, row.Width - 40, 20), 0, false, true);
                if (hot) hoverDesc = p.Desc;
                var pr = p;
                if (cur != null) k.Area("pre:" + kind + p.Id, row, () => { message = Presets.Apply(ins, kind, pr); Invalidate(); });
                y += h + 4;
            }
            if (cur == null) k.Text("The mod's " + (kind == "cai" ? Presets.CaiFile : Presets.BaiFile) + " was not found.", Kit.Sans(12), C.Bad, r.X, y, r.Width);
            else if (cur == Presets.Older) k.Text("A preset from an earlier launcher is in use. Pick one above, or DLVA's own to put the mod's file back.",
                Kit.Sans(12), C.Gold, new RectangleF(r.X, y, r.Width, 34), 0, true, false);
        }

        protected override void OnMouseWheel(MouseEventArgs e)
        {
            if ((page != "options" && page != "about") || scrollMax <= 0) return;
            scrollY = Math.Max(0, Math.Min(scrollMax, scrollY - e.Delta / 120f * 60));
            Invalidate();
        }

        static string When(DateTime t)
        {
            if (t.Date == DateTime.Today) return "Today, " + t.ToString("h:mm tt", CultureInfo.InvariantCulture);
            if (t.Date == DateTime.Today.AddDays(-1)) return "Yesterday, " + t.ToString("h:mm tt", CultureInfo.InvariantCulture);
            return t.ToString("d MMM yyyy, h:mm tt", CultureInfo.InvariantCulture);
        }
        static string SizeText(long b) { return b >= 1 << 20 ? (b / (double)(1 << 20)).ToString(b >= 10 << 20 ? "0" : "0.0", CultureInfo.InvariantCulture) + " MB" : Math.Max(1, b / 1024) + " KB"; }

        void Open(string path)
        {
            try
            {
                if (path == null) return;
                if (!File.Exists(path) && !Directory.Exists(path)) { message = "Not found: " + path; Invalidate(); return; }
                Process.Start(new ProcessStartInfo(path) { UseShellExecute = true });
            }
            catch (Exception e) { message = "Could not open it: " + e.Message; Invalidate(); }
        }

        // ------------------------------------------------------------------ mouse and keys
        PointF Logical(Point p) { return new PointF(p.X / scale, p.Y / scale); }

        protected override void OnMouseMove(MouseEventArgs e)
        {
            var h = k.HitAt(Logical(e.Location));
            var id = h == null ? null : h.Id;
            Cursor = h != null ? Cursors.Hand : Cursors.Default;
            if (id != k.Hot) { if (id != null && (page == "options" || page == "presets")) message = null; k.Hot = id; Invalidate(); }
        }

        protected override void OnMouseLeave(EventArgs e) { if (k.Hot != null) { k.Hot = null; Invalidate(); } }

        [DllImport("user32.dll")] static extern bool ReleaseCapture();
        [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h, int msg, IntPtr w, IntPtr l);

        protected override void OnMouseDown(MouseEventArgs e)
        {
            var p = Logical(e.Location);
            var h = k.HitAt(p);
            if (h != null) { k.Down = h.Id; Invalidate(); return; }
            if (e.Button == MouseButtons.Left && p.Y < 34)
            {
                try { ReleaseCapture(); SendMessage(Handle, 0xA1, (IntPtr)2, IntPtr.Zero); } catch { }   // drag the window by its bar
            }
        }

        protected override void OnMouseUp(MouseEventArgs e)
        {
            var h = k.HitAt(Logical(e.Location));
            var was = k.Down; k.Down = null;
            if (h != null && h.Id == was && e.Button == MouseButtons.Left && h.Act != null) h.Act();
            Invalidate();
        }

        protected override void OnKeyDown(KeyEventArgs e)
        {
            if (note != null && note.Focused) return;
            var ids = Enumerable.Range(0, Tabs.GetLength(0)).Select(i => Tabs[i, 0]).ToList();
            int at = ids.IndexOf(page);
            if (e.KeyCode == Keys.Down || e.KeyCode == Keys.PageDown) { page = ids[(at + 1) % ids.Count]; message = null; PlaceNote(); Refresh2(); }
            else if (e.KeyCode == Keys.Up || e.KeyCode == Keys.PageUp) { page = ids[(at + ids.Count - 1) % ids.Count]; message = null; PlaceNote(); Refresh2(); }
            else if (e.KeyCode == Keys.Enter && page == "play" && game == null) Play();
            else if (e.KeyCode == Keys.Escape) Close();
            else return;
            e.Handled = true;
        }

        protected override void OnFormClosed(FormClosedEventArgs e)
        {
            if (watch != null) watch.Stop();
            base.OnFormClosed(e);
        }
    }
}
