"""Draw before/after previews of the picker crest strip from the two layouts and the installed crest art.
Illustrative only: real in-game scaling and the engine's own paging arrows are not reproduced."""
import os, re, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
D = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
SYM = os.path.join(D, r"menu\symbols\fe_buttons_48")
def nocom(t): return "\n".join(l.split(";")[0] for l in t.splitlines())
sm = open(os.path.join(D, "descr_sm_factions.txt"), encoding="latin-1").read()
order = re.findall(r"^faction\s+(\w+)", nocom(sm), re.M)
st = nocom(open(os.path.join(D, r"world\maps\campaign\imperial_campaign\descr_strat.txt"), encoding="utf-8").read())
play = re.search(r"^playable\s*\n(.*?)^end", st, re.M | re.S).group(1).split()
facs = [f for f in order if f in play]
def slots(path):
    s = open(path, "rb").read().decode("latin1").replace("\r\n", "\n")
    p = re.search(r"(?ms)^[ \t]*<lpage>ImpCam_choose_faction[ \t]*\n.*?^[ \t]*</lpage>", s).group(0)
    out = []
    for m in re.finditer(r"(?ms)<UI piece>CFP_symbol48_(\d+).*?</UI piece>", p):
        g = lambda f: int(re.search(rf"<{f}>(-?\d+)</{f}>", m.group(0)).group(1))
        out.append((g("x"), g("y"), g("width"), g("height")))
    return out
def render(rects, title, path):
    S = 2
    im = Image.new("RGB", (1024 * S, 200 * S), (74, 66, 50))
    dr = ImageDraw.Draw(im)
    dr.rectangle((0, 190 * S, 1024 * S, 200 * S), fill=(40, 34, 26))
    dr.text((440 * S, 16 * S), "Select Faction", fill=(230, 140, 70))
    dr.text((8, 4), title, fill=(255, 255, 255))
    for i, (x, y, w, h) in enumerate(rects):
        if i >= len(facs): break
        p = os.path.join(SYM, f"symbol48_{facs[i]}.tga")
        if not os.path.exists(p): dr.rectangle((x*S, y*S, (x+w)*S, (y+h)*S), outline=(255,0,0)); continue
        c = Image.open(p).convert("RGBA").resize((w * S, h * S))
        im.paste(c, (x * S, y * S), c)
    im.save(path)
render(slots(os.path.join(HERE, r"baseline\data\menu\mtw2.lnt")), "BEFORE (live): 156 slots, page 1", os.path.join(HERE, "preview-before.png"))
render(slots(os.path.join(HERE, r"stage\data\menu\mtw2.lnt")), "AFTER (staged): 32 slots per page, 6 pages", os.path.join(HERE, "preview-after.png"))
print(len(facs), "playable factions; first:", facs[:6])
