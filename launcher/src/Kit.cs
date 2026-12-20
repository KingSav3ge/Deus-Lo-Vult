// Deus Lo Vult: Ascendance launcher - the drawing kit: the mod's own Religious War art (9-slice frames, plaques,
// frieze, medallions), drawn each frame, with clickable areas registered as they are drawn (like the in-game kit).
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.IO;
using System.Reflection;

namespace DlvaLauncher
{
    public static class Art
    {
        static readonly Dictionary<string, Bitmap> cache = new Dictionary<string, Bitmap>();
        public static Bitmap Get(string name)
        {
            Bitmap b;
            if (cache.TryGetValue(name, out b)) return b;
            using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("art." + name))
            {
                if (s == null) throw new FileNotFoundException("missing art: " + name);
                using (var tmp = new Bitmap(s)) b = new Bitmap(tmp);   // own copy, so the stream can close
            }
            cache[name] = b;
            return b;
        }
        public static Icon AppIcon()
        {
            using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("art.dlva.ico"))
                return s == null ? null : new Icon(s);
        }
    }

    public static class C
    {
        public static readonly Color Body = Color.FromArgb(245, 230, 200);
        public static readonly Color Gold = Color.FromArgb(246, 204, 131);
        public static readonly Color Muted = Color.FromArgb(227, 207, 166);
        public static readonly Color Dim = Color.FromArgb(200, 178, 138);
        public static readonly Color Good = Color.FromArgb(185, 221, 141);
        public static readonly Color Bad = Color.FromArgb(245, 153, 127);
        public static readonly Color Warn = Color.FromArgb(249, 195, 115);
        public static readonly Color Ink = Color.FromArgb(58, 36, 8);
        public static readonly Color Edge = Color.FromArgb(204, 158, 96);
        public static readonly Color EdgeDim = Color.FromArgb(168, 130, 76);
        public static readonly Color Glass = Color.FromArgb(184, 58, 40, 20);
        public static readonly Color Card = Color.FromArgb(150, 40, 28, 16);
        public static readonly Color CardOn = Color.FromArgb(140, 130, 92, 40);
        public static readonly Color Well = Color.FromArgb(200, 24, 16, 8);
    }

    public class Hit { public RectangleF R; public string Id; public Action Act; }

    public class Kit
    {
        public Graphics G;
        public PointF Mouse = new PointF(-1, -1);
        public string Hot, Down;
        public readonly List<Hit> Hits = new List<Hit>();

        static readonly Dictionary<string, Font> fonts = new Dictionary<string, Font>();
        public static Font Font(string family, float px, FontStyle st)
        {
            var k = family + px + st;
            Font f;
            if (!fonts.TryGetValue(k, out f))
            {
                try { f = new Font(family, px, st, GraphicsUnit.Pixel); }
                catch { f = new Font(FontFamily.GenericSerif, px, st, GraphicsUnit.Pixel); }
                fonts[k] = f;
            }
            return f;
        }
        public static Font Serif(float px) { return Font("Times New Roman", px, FontStyle.Regular); }
        public static Font SerifBold(float px) { return Font("Times New Roman", px, FontStyle.Bold); }
        public static Font SerifItalic(float px) { return Font("Times New Roman", px, FontStyle.Italic); }
        public static Font Sans(float px) { return Font("Verdana", px, FontStyle.Regular); }
        public static Font Mono(float px) { return Font("Consolas", px, FontStyle.Regular); }

        public void Begin(Graphics g)
        {
            G = g; Hits.Clear();
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.InterpolationMode = InterpolationMode.HighQualityBicubic;
            g.PixelOffsetMode = PixelOffsetMode.HighQuality;
            g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
            g.CompositingQuality = CompositingQuality.HighQuality;
        }

        public bool IsHot(string id) { return Hot == id; }

        public void Area(string id, RectangleF r, Action act) { Hits.Add(new Hit { R = r, Id = id, Act = act }); }

        public Hit HitAt(PointF p)
        {
            for (int i = Hits.Count - 1; i >= 0; i--) if (Hits[i].R.Contains(p)) return Hits[i];
            return null;
        }

        // A 9-slice image: srcB pixels of the source border drawn dstB wide. The nine pieces are cut once and cached,
        // and each is drawn whole (no source offsets), with tile-flip wrapping so no fringe shows at the joins.
        static readonly Dictionary<string, Bitmap[]> slices = new Dictionary<string, Bitmap[]>();
        static Bitmap[] Slices(Bitmap b, int srcB)
        {
            var key = b.GetHashCode() + ":" + srcB;
            Bitmap[] s;
            if (slices.TryGetValue(key, out s)) return s;
            int W = b.Width, H = b.Height;
            int[] sx = { 0, srcB, W - srcB, W }, sy = { 0, srcB, H - srcB, H };
            s = new Bitmap[9];
            for (int j = 0; j < 3; j++)
                for (int i = 0; i < 3; i++)
                    s[j * 3 + i] = b.Clone(new Rectangle(sx[i], sy[j], sx[i + 1] - sx[i], sy[j + 1] - sy[j]), PixelFormat.Format32bppArgb);
            slices[key] = s;
            return s;
        }

        public void Nine(Bitmap b, int srcB, RectangleF d, float dstB)
        {
            var s = Slices(b, srcB);
            int[] dx = { R(d.X), R(d.X + dstB), R(d.Right - dstB), R(d.Right) }, dy = { R(d.Y), R(d.Y + dstB), R(d.Bottom - dstB), R(d.Bottom) };
            using (var ia = new ImageAttributes())
            {
                ia.SetWrapMode(WrapMode.TileFlipXY);
                for (int j = 0; j < 3; j++)
                    for (int i = 0; i < 3; i++)
                    {
                        var dr = new Rectangle(dx[i], dy[j], dx[i + 1] - dx[i], dy[j + 1] - dy[j]);
                        if (dr.Width <= 0 || dr.Height <= 0) continue;
                        var p = s[j * 3 + i];
                        // TileFlipXY keeps GDI+ from blending a slice's edge with empty pixels
                        G.DrawImage(p, dr, 0, 0, p.Width, p.Height, GraphicsUnit.Pixel, ia);
                    }
            }
        }

        static int R(float v) { return (int)Math.Round(v); }

        public void Panel(RectangleF r) { Nine(Art.Get("panel9.png"), 56, r, 28); }

        public void Image(string name, RectangleF r) { G.DrawImage(Art.Get(name), r); }

        public void Fill(RectangleF r, Color fill, Color edge, float radius)
        {
            using (var p = Round(r, radius))
            {
                using (var b = new SolidBrush(fill)) G.FillPath(b, p);
                if (edge.A > 0) using (var pen = new Pen(edge, 1f)) G.DrawPath(pen, p);
            }
        }

        public static GraphicsPath Round(RectangleF r, float rad)
        {
            var p = new GraphicsPath();
            if (rad <= 0) { p.AddRectangle(r); return p; }
            float d = rad * 2;
            p.AddArc(r.X, r.Y, d, d, 180, 90); p.AddArc(r.Right - d, r.Y, d, d, 270, 90);
            p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90); p.AddArc(r.X, r.Bottom - d, d, d, 90, 90);
            p.CloseFigure();
            return p;
        }

        public void Rule(float x, float y, float w) { G.DrawImage(Art.Get("rule.png"), new RectangleF(x, y, w, 14)); }

        // Text in a box. align: 0 left, 1 centre, 2 right. shadow: a soft dark drop under light text.
        public void Text(string t, Font f, Color c, RectangleF r, int align, bool wrap, bool shadow)
        {
            if (string.IsNullOrEmpty(t)) return;
            using (var sf = new StringFormat())
            {
                sf.Alignment = align == 1 ? StringAlignment.Center : align == 2 ? StringAlignment.Far : StringAlignment.Near;
                sf.LineAlignment = StringAlignment.Near;
                sf.Trimming = StringTrimming.EllipsisCharacter;
                if (!wrap) sf.FormatFlags |= StringFormatFlags.NoWrap;
                if (shadow)
                    using (var sb = new SolidBrush(Color.FromArgb(170, 20, 12, 4)))
                        G.DrawString(t, f, sb, new RectangleF(r.X + 1, r.Y + 1.5f, r.Width, r.Height), sf);
                using (var b = new SolidBrush(c)) G.DrawString(t, f, b, r, sf);
            }
        }
        public void Text(string t, Font f, Color c, float x, float y, float w) { Text(t, f, c, new RectangleF(x, y, w, f.Size * 1.6f), 0, false, false); }

        public SizeF Measure(string t, Font f, float w)
        {
            using (var sf = new StringFormat()) return G.MeasureString(t, f, (int)w, sf);
        }

        // A plaque button from the panel kit. style: 0 plain, 1 on (lit), 2 gold (the main action).
        public bool Button(string id, string label, RectangleF r, int style, Action act)
        {
            bool hot = IsHot(id), down = Down == id && hot;
            if (style == 2)
                Nine(Art.Get(hot ? "plaque9_gold_hot.png" : "plaque9_gold.png"), 14, r, 14);
            else
                Nine(Art.Get(style == 1 ? "plaque9_on.png" : hot ? "plaque9_hot.png" : "plaque9.png"), 10, r, 10);
            var f = style == 2 ? SerifBold(r.Height > 60 ? 30 : 17) : Sans(13);
            // the label always fits its plaque: the letter spacing goes first, then the size steps down
            float room = r.Width - Math.Min(28f, r.Width * 0.2f);
            bool wide = style == 2 && r.Height > 60;
            if (wide && G.MeasureString(Spaced(label, true), f).Width > room) wide = false;
            while (G.MeasureString(Spaced(label, wide), f).Width > room && f.Size > 9)
                f = style == 2 ? SerifBold(f.Size - 1) : Sans(f.Size - 1);
            var col = style == 2 ? C.Ink : style == 1 ? Color.White : C.Body;
            var off = down ? 1f : 0f;
            var tr = new RectangleF(r.X, r.Y + (r.Height - f.GetHeight(G)) / 2 + off, r.Width, f.GetHeight(G) + 2);
            if (style == 2)
            {
                using (var sb = new SolidBrush(Color.FromArgb(150, 255, 244, 210)))
                using (var sf = new StringFormat { Alignment = StringAlignment.Center })
                    G.DrawString(Spaced(label, wide), f, sb, new RectangleF(tr.X, tr.Y + 1, tr.Width, tr.Height), sf);
                using (var b = new SolidBrush(col))
                using (var sf = new StringFormat { Alignment = StringAlignment.Center })
                    G.DrawString(Spaced(label, wide), f, b, tr, sf);
            }
            else Text(label, f, col, tr, 1, false, true);
            Area(id, r, act);
            return hot;
        }

        static string Spaced(string s, bool wide)
        {
            if (!wide) return s;
            var c = s.ToCharArray(); return string.Join("\u2009\u2009", Array.ConvertAll(c, x => x.ToString()));
        }

        public void Dot(float x, float y, Color c)
        {
            using (var b = new SolidBrush(c)) G.FillEllipse(b, x, y, 9, 9);
            using (var p = new Pen(Color.FromArgb(120, 0, 0, 0))) G.DrawEllipse(p, x, y, 9, 9);
        }
    }
}
