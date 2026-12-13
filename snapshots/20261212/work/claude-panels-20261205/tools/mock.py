"""Mock-up of the Religious War panels with sample data (layout check; mirrors the kit in dlva_00_ui_compat.nut)."""
import pathlib
from PIL import Image, ImageDraw, ImageFont
ROOT = pathlib.Path(__file__).resolve().parents[1]; ART = ROOT / "stage/data/ui_hd/dlva_panels"
C = dict(body=(228,214,180), gold=(226,186,112), muted=(168,150,118), dim=(118,104,84), good=(156,196,104), bad=(222,104,78), warn=(230,170,80), ink=(24,18,12))
W, H = 1920, 1080
FT = lambda s, title=False: ImageFont.truetype("C:/Windows/Fonts/" + ("timesbd.ttf" if title else "verdana.ttf"), s)
_cache = {}
def art(n):
    if n not in _cache: _cache[n] = Image.open(ART / (n + ".png")).convert("RGBA")
    return _cache[n]
class Kit:
    def __init__(s, bg):
        s.im = bg.copy().convert("RGBA"); s.d = ImageDraw.Draw(s.im, "RGBA")
    def image(s, n, x, y, w, h, tint=None):
        i = art(n).resize((max(1,int(w)), max(1,int(h))), Image.LANCZOS)
        if tint: i = Image.blend(i, Image.new("RGBA", i.size, (0,0,0,i.getpixel((0,0))[3])), 0.25) if False else i
        s.im.alpha_composite(i, (int(x), int(y))); s.d = ImageDraw.Draw(s.im, "RGBA")
    def nine(s, base, x, y, w, h, b):
        xs, ws = [x, x+b, x+w-b], [b, w-2*b, b]; ys, hs = [y, y+b, y+h-b], [b, h-2*b, b]
        for j, r in enumerate("tmb"):
            for i, c in enumerate("lcr"):
                if ws[i] > 0 and hs[j] > 0: s.image(f"{base}_{r}{c}", xs[i], ys[j], ws[i], hs[j])
    def label(s, t, x, y, w, h, size=15, col=None, align=0, title=False):
        f = FT(size, title); col = col or C["body"]
        bb = s.d.textbbox((0,0), t, font=f); tw, th = bb[2]-bb[0], bb[3]-bb[1]
        if align < 0 or w <= 0: px = x; py = y + (max(h,0) - th)/2 - bb[1] if h > 0 else y
        else: px = x + (w-tw)/2 if align == 0 else x + w - tw; py = y + (h-th)/2 - bb[1]
        s.d.text((px, py), t, font=f, fill=col)
    def text(s, t, x, y, size=15, col=None, title=False): s.label(t, x, y, 0, 0, size, col, -1, title)
    def para(s, t, x, y, w, h, size=14, col=None):
        f = FT(size); words = t.split(); line = ""; yy = y
        for wd in words:
            if s.d.textlength(line + " " + wd, font=f) > w and line: s.d.text((x, yy), line, font=f, fill=col or C["body"]); yy += size + 5; line = wd
            else: line = (line + " " + wd).strip()
        if line: s.d.text((x, yy), line, font=f, fill=col or C["body"])
    def card(s, x, y, w, h, hot=False):
        s.d.rounded_rectangle([x, y, x+w, y+h], 4, fill=(58,44,30,235) if hot else (20,16,12,200), outline=(214,172,104) if hot else (112,84,48))
    def rule(s, x, y, w): s.image("rule", x, y, w, 14)
    def bar(s, x, y, w, h, frac, col=None):
        frac = max(0, min(1, frac)); s.nine("bar9", x, y, w, h, min(6, h//2)); c = col or C["gold"]
        fw = int((w-6)*frac)
        if fw > 0: s.d.rounded_rectangle([x+3, y+3, x+3+fw, y+h-3], 2, fill=c + (230,))
    def button(s, l, x, y, w, h, enabled=True, active=False, hot=False):
        s.nine("plaque9_off" if not enabled else ("plaque9_on" if active else ("plaque9_hot" if hot else "plaque9")), x, y, w, h, 10)
        s.label(l, x, y, w, h, 16 if h >= 30 else 14, C["dim"] if not enabled else (C["ink"] if active else C["body"]), 0)
    def tabs(s, ls, x, y, act, w=200, h=34):
        for i, l in enumerate(ls): s.button(l, x + i*(w+8), y, w, h, True, i == act)
    def window(s, title, icons, openi):
        lx, ly = W - 78, 64
        for i, n in enumerate(icons):
            if i == openi: s.d.ellipse([lx-2, ly-2, lx+66, ly+66], outline=(240,214,156), width=2)
            s.image(n, lx, ly, 64, 64); ly += 72
        w, h = 1060, 740; x, y = (W-w)//2 - 30, (H-h)//2
        s.nine("panel9", x, y, w, h, 56); s.label(title, x, y+26, w, 40, 30, C["gold"], 0, True)
        s.image("frieze", x + (w-640)/2, y+70, 640, 40); s.button("Close", x+w-128, y+30, 92, 32)
        return dict(x=x+44, y=y+120, w=w-88, h=h-160)
def bg():
    im = Image.new("RGB", (W, H), (70, 88, 60)); d = ImageDraw.Draw(im)
    import random; random.seed(3)
    for _ in range(400):
        x, y, r = random.randint(0, W), random.randint(0, H), random.randint(20, 90)
        d.ellipse([x-r, y-r, x+r, y+r], fill=(random.randint(60,110), random.randint(80,120), random.randint(50,80)))
    return im
ICONS = ["tab_faiths", "tab_victories", "tab_tech", "tab_realm"]
def faiths():
    k = Kit(bg()); a = k.window("Faiths of the World", ICONS, 0)
    k.tabs(["Your Faith", "Holy Wars", "World"], a["x"], a["y"], 0)
    x, y, w, h = a["x"], a["y"]+50, a["w"], a["h"]-50
    k.card(x, y, 300, h); k.image("faith_orthodox", x+86, y+18, 128, 128)
    k.label("Orthodox Christianity", x, y+152, 300, 34, 24, C["gold"], 0, True)
    k.label("Ecumenical Patriarch", x, y+188, 300, 24, 16); k.label("byzantium, at Constantinople", x, y+210, 300, 22, 14, C["muted"])
    k.rule(x+30, y+240, 240); k.label("Favour with the Ecumenical Patriarch", x, y+258, 300, 22, 14, C["muted"])
    k.bar(x+30, y+284, 240, 22, 0.7, C["good"]); k.label("7 / 10  Favoured", x, y+310, 300, 26, 17, C["good"], 0, True)
    k.button("Send gifts  (1000 florins)", x+30, y+350, 240, 34)
    rx, rw = x+320, w-320
    k.text("Seats of the Ecumenical Patriarch", rx, y, 17, C["gold"], True)
    cx, cy = rx, y+28
    for r, o, held in [("Constantinople","byzantium",1),("Antioch","Principality of Antioch",0),("Vicus Venedae","kievan_rus",1)]:
        k.card(cx, cy, 200, 50); k.label(r, cx+10, cy+4, 180, 24, 15, C["body"] if held else C["muted"], -1)
        k.label(o, cx+10, cy+26, 180, 20, 12, C["good"] if held else C["bad"], -1); cx += 210
        if cx + 200 > rx + rw: cx, cy = rx, cy+58
    if cx != rx: cy += 58
    k.text("Holy cities", rx, cy+6, 17, C["gold"], True); cx, cy = rx, cy+34
    for r, o, held in [("Constantinople","byzantium",1),("Jerusalem","Kingdom of Jerusalem (Catholic)",0),("Antioch","Antioch (Catholic)",0),("Alexandria","Egypt (Islam)",0)]:
        k.card(cx, cy, 200, 50); k.label(r, cx+10, cy+4, 180, 24, 15, C["body"] if held else C["muted"], -1)
        k.label(o, cx+10, cy+26, 180, 20, 12, C["good"] if held else C["bad"], -1); cx += 210
        if cx + 200 > rx + rw: cx, cy = rx, cy+58
    if cx != rx: cy += 58
    cy += 10; k.rule(rx, cy, rw); cy += 22
    k.para("Only the Ecumenical Patriarch may call a holy war. When one is called, you may join it from the Holy Wars page.", rx, cy, rw, 60, 14, C["muted"])
    return k.im
def tech():
    k = Kit(bg()); a = k.window("Technology", ICONS, 2)
    k.tabs(["Techniques", "Chronicle"], a["x"], a["y"], 0)
    k.label("The year 1214   Sphere: europe", a["x"]+420, a["y"], a["w"]-420, 34, 14, C["muted"], 1)
    x, y, w, h = a["x"], a["y"]+50, a["w"], a["h"]-50; gap = 14; cw = (w - 2*gap)//3; cardH = 74
    eras = [("High Middle Ages","to 1250", [("Post and Vertical Windmills","Learned 1196",0,0),("Counterweight Trebuchet","2.8% a turn",1,0.028),("Stern-Post Rudder and Cog Hulls","Needs a port building",1,0),("Spinning Wheel and Horizontal Loom","1.1% a turn",1,0.011),("Heavy Wheeled Plough","Learned 1203",0,0)]),
            ("Late Middle Ages","1250 - 1400", [("Trip Hammers and Blast Furnaces","Not before 1275",2,0),("Pot-de-Fer and Early Bombards","Not before 1310",2,0),("Articulated Full Plate","Not before 1360",2,0)]),
            ("Age of Discovery","from 1400", [("Corned Powder and Field Culverins","Not before 1415",2,0),("Movable-Type Printing Press","Not before 1450",2,0),("Ocean-Going Carracks","Not before 1455",2,0),("Matchlock Arquebus","Not before 1475",2,0)])]
    for ei, (en, rng, lst) in enumerate(eras):
        cx = x + ei*(cw+gap); n = sum(1 for r in lst if r[2] == 0)
        k.label(en, cx, y, cw, 28, 18, C["gold"], 0, True); k.label(f"{rng}   {n} / {len(lst)} learned", cx, y+28, cw, 20, 12, C["muted"], 0)
        k.rule(cx+20, y+50, cw-40); top = y+70
        for i, (nm, val, st, p) in enumerate(lst):
            cy = top + i*cardH; k.card(cx, cy, cw, cardH-8, ei == 0 and i == 1)
            if st == 0: k.image("tab_tech", cx+cw-30, cy+8, 22, 22)
            k.label(nm, cx+10, cy+4, cw-44, 26, 14, C["gold"] if st == 0 else (C["dim"] if st == 2 else C["body"]), -1, True)
            col = C["good"] if st == 0 else (C["dim"] if st == 2 else (C["bad"] if p <= 0 else C["muted"]))
            k.label(val, cx+10, cy+30, cw-20, 20, 12, col, -1)
            k.bar(cx+10, cy+50, cw-20, 12, 1.0 if st == 0 else p*10, C["good"] if st == 0 else C["gold"])
    return k.im
def victories():
    k = Kit(bg()); a = k.window("Victories of the Age", ICONS, 1)
    k.tabs(["Your Realm", "The World"], a["x"], a["y"], 0)
    x, y, w, h = a["x"], a["y"]+50, a["w"], a["h"]-50
    k.label("1 of 7 in reach won", x+w-360, y-46, 360, 34, 15, C["good"], 1)
    rows = [(1,"tab_victories","King of the Isles","Hold most of British Isles","",1.0),(0,"tab_victories","Lord of the Northern Seas","Hold most of North Atlantic","6 / 9 settlements",0.66),
            (0,"faith_catholic","Keeper of the Holy Cities","Hold every holy city of your faith","1 / 4 cities, 0 / 8 turns",0.12),(0,"faith_catholic","Steward of the Faith","Lead your faith for ten years","0 / 40 turns as faith leader",0),
            (0,"tab_realm","Master of the Trade Routes","Hold the great markets with a full treasury","2 / 5 hubs, 12400 / 50000 florins, 0 / 8 turns",0.22),(0,"tab_victories","Survivor of the Age","Still stand in the year 1300","turn 136 / 480",0.28)]
    for i, (won, ic, l, sub, val, f) in enumerate(rows):
        ry = y + i*76; rw = w - 34; k.card(x, ry, rw, 68, i == 1); k.image(ic, x+8, ry+6, 56, 56)
        k.label(l, x+76, ry+6, 420, 28, 18, C["gold"] if won else C["body"], -1, True); k.label(sub, x+76, ry+36, 420, 22, 13, C["muted"], -1)
        if won: k.label("WON", x+rw-380, ry+6, 360, 28, 18, C["good"], 1, True); k.bar(x+rw-380, ry+38, 360, 18, 1, C["good"])
        else: k.label(val, x+rw-380, ry+8, 360, 24, 13, C["body"], 1); k.bar(x+rw-380, ry+38, 360, 18, f, C["warn"] if f >= .75 else C["gold"])
    return k.im
if __name__ == "__main__":
    out = ROOT / "preview"
    for n, fn in [("faiths", faiths), ("tech", tech), ("victories", victories)]:
        fn().convert("RGB").save(out / f"mock_{n}.png"); print("wrote", n)
