"""Stage a picker-only fix for the overlapping faction crests on the 1180 faction picker.

Cause: the live ImpCam_choose_faction page of data/menu/mtw2.lnt has 156 CFP_symbol48 slots.
Slots 37-156 sit in groups of 12 on the same x positions, each group 2 px higher than the last,
so the engine draws them as piles of crests under the second row. M2EX pages the picker with its
faction-select controller, so the page only needs one clean grid of slots.

Fix (only this page of mtw2.lnt changes):
  * keep CFP_symbol48_1..32 and place them on a 2 x 16 grid (59 x 59, 62 px apart, rows at y 44 and 108);
  * remove CFP_symbol48_33..156 from this page (the controller pages through all 165 factions: 6 pages);
  * leave every other piece, page and file byte-for-byte unchanged (CRLF and latin-1 kept).

usage: python build_stage.py   -> writes stage/data/menu/mtw2.lnt, baseline/data/menu/mtw2.lnt, MANIFEST.json
"""
import hashlib, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180"
REL = r"data\menu\mtw2.lnt"
EXPECTED_LIVE = "cf558a2ccfcdc4ce0d89e0cc25724b479326a1a77346562d905e757f838bb559"
PAGE = "ImpCam_choose_faction"
COLS, ROWS = 16, 2
X0, DX, Y0, DY, SIZE = 16, 62, 44, 64, 59
KEEP = COLS * ROWS

def sha(b): return hashlib.sha256(b).hexdigest()

raw = open(os.path.join(MOD, REL), "rb").read()
if sha(raw) != EXPECTED_LIVE:
    raise SystemExit("live mtw2.lnt changed since this fix was written; re-inspect before staging")
src = raw.decode("latin1")
assert "\n" not in src.replace("\r\n", ""), "expected CRLF-only layout"
s = src.replace("\r\n", "\n")

pages = list(re.finditer(rf"(?ms)^[ \t]*<lpage>{PAGE}[ \t]*\n.*?^[ \t]*</lpage>[ \t]*\n", s))
assert len(pages) == 1, "expected exactly one picker page"
page = pages[0].group(0)

pieces = list(re.finditer(r"(?ms)^([ \t]*)<UI piece>(CFP_symbol48_(\d+))[ \t]*\n.*?^\1</UI piece>[ \t]*\n", page))
nums = [int(m.group(3)) for m in pieces]
assert nums == list(range(1, len(nums) + 1)) and len(nums) >= KEEP, nums[:5]

def place(piece, x, y):
    for field, value in (("x", x), ("y", y), ("width", SIZE), ("height", SIZE)):
        piece, n = re.subn(rf"<{field}>-?\d+</{field}>", f"<{field}>{value}</{field}>", piece)
        assert n == 1, (field, piece[:60])
    return piece

out, last = [], 0
for m in pieces:
    out.append(page[last:m.start()])
    i = int(m.group(3))
    if i <= KEEP:
        r, c = divmod(i - 1, COLS)
        out.append(place(m.group(0), X0 + DX * c, Y0 + DY * r))
    last = m.end()
out.append(page[last:])
new_page = "".join(out)

new = s[:pages[0].start()] + new_page + s[pages[0].end():]
new_raw = new.replace("\n", "\r\n").encode("latin1")

# self-checks: only the picker page differs; no overlaps; all slots on screen above the panels (y 190)
assert new[:pages[0].start()] == s[:pages[0].start()] and new.endswith(s[pages[0].end():])
rects = []
for m in re.finditer(r"(?ms)<UI piece>CFP_symbol48_\d+.*?</UI piece>", new_page):
    g = lambda f: int(re.search(rf"<{f}>(-?\d+)</{f}>", m.group(0)).group(1))
    rects.append((g("x"), g("y"), g("width"), g("height")))
assert len(rects) == KEEP
for a in range(len(rects)):
    ax, ay, aw, ah = rects[a]
    assert 0 <= ax and ax + aw <= 1024 and 0 <= ay and ay + ah <= 190
    for b in range(a + 1, len(rects)):
        bx, by, bw, bh = rects[b]
        assert ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay, (a + 1, b + 1)
# title "Select Faction" (x 419-609, y 13-39) must stay clear of the crests
for x, y, w, h in rects:
    assert y >= 39 or x + w <= 419 or x >= 609

for sub, data in (("stage", new_raw), ("baseline", raw)):
    p = os.path.join(HERE, sub, REL)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(data)
json.dump({"file": REL.replace("\\", "/"), "before": sha(raw), "after": sha(new_raw),
           "slots_before": len(nums), "slots_after": KEEP, "grid": f"{ROWS}x{COLS}",
           "pages_for_165_playable": -(-165 // KEEP)},
          open(os.path.join(HERE, "MANIFEST.json"), "w"), indent=2)
print("staged", sha(new_raw)[:8], "from", sha(raw)[:8], f"slots {len(nums)} -> {KEEP}")
