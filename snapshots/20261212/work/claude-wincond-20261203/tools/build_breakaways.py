"""Build the colonial-breakaways stage on live.
usage: python build_breakaways.py OUTDIR [DATADIR]
OUTDIR gets game-script/modules/dlva_breakaways.nut, BASE.json, REPORT.txt.
Zones are lon/lat boxes; regions are placed by settlements-live.csv (refresh it with the placement audit.py first).
Slots missing from descr_sm_factions are reported and their rows skipped (rerun once Factions installs them)."""
import sys, os, re, json, csv, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); B = os.path.join(ROOT, "breakaways")
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = ARGS[0]; D = ARGS[1] if len(ARGS) > 1 else os.path.join(GAME, r"mods\Deus_Lo_Vult_Ascendance_Beta_1180\data")
def asc(t): return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
def rd(p):
    b = open(p, "rb").read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"): return b.decode("utf-16")
    try: return b.decode("utf-8-sig")
    except UnicodeDecodeError: return b.decode("latin-1")
SMF = set(re.findall(r"(?m)^faction\s+(\w+)", rd(os.path.join(D, "descr_sm_factions.txt"))))
EDU = {l.split(None, 1)[1].strip() for l in rd(os.path.join(D, "export_descr_unit.txt")).splitlines() if re.match(r"type\s", l)}
rows = list(csv.DictReader(open(os.path.join(ROOT, "settlements-live.csv"), encoding="utf-8")))
POS = {r["region"]: (float(r["lon"]), float(r["lat"])) for r in rows}
OWN = {r["region"]: r["owner"] for r in rows}
# native peoples of the Americas: factions whose start capital (first listed settlement) is west of lon -30
first = {}
for r in rows:
    if r["owner"] != "slave" and r["owner"] not in first: first[r["owner"]] = POS[r["region"]]
NATIVE = {f for f, (lon, lat) in first.items() if lon < -30}
cur = None   # plus every faction of an American culture, landless or not
for l in rd(os.path.join(D, "descr_sm_factions.txt")).splitlines():
    m = re.match(r"^faction\s+(\w+)", l)
    if m: cur = m.group(1)
    m = re.match(r"^\s*culture\s+(\w+)", l)
    if m and cur and m.group(1) in ("nativeindian", "mesoamerican", "andean"): NATIVE.add(cur)
NATIVE = sorted(NATIVE)
PREVIEW = "--preview" in sys.argv   # build rows even when their slot is not installed yet (for linting only)
def tile(lon, lat): return (lon + 168.32) / 0.07062, (lat + 13.00) / 0.05742   # registration, see tech REPORT
err, warn, out = [], [], []
def sq(s): return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
def sql(xs): return "[" + ", ".join(sq(x) for x in xs) + "]"
for l in open(os.path.join(B, "breakaways-1180.txt"), encoding="utf-8"):
    if l.startswith("#") or not l.strip(): continue
    bid, fac, name, kind, zone, year, held, chance, ai, units, desc, gen, names = [x.strip() for x in l.rstrip("\n").split("|")]
    nm = dict(kv.split("=", 1) for kv in names.split(";") if "=" in kv)
    if kind not in ("colony", "revolt"): err.append(f"{bid}: bad kind {kind}")
    boxes = [tuple(map(float, z.split(","))) for z in zone.split(";")]
    regs = sorted(r for r, (x, y) in POS.items() if any(a <= x <= b and c <= y <= d for a, b, c, d in boxes))
    us = [u.strip() for u in units.split(";") if u.strip()]
    for u in us:
        if u not in EDU: err.append(f"{bid}: unit {u} not in EDU")
    if len(gen.split()) < 2: err.append(f"{bid}: general needs first and last name")
    if not regs: err.append(f"{bid}: zone holds no settled region")
    if fac not in SMF and not PREVIEW: warn.append(f"{bid}: slot {fac} not in descr_sm_factions yet - row skipped"); continue
    tiles = []
    for a, b, c, d in boxes:
        x1, y1 = tile(a, c); x2, y2 = tile(b, d); tiles.append([int(x1), int(x2 + 1), int(y1), int(y2 + 1)])
    out.append(dict(id=bid, fac=fac, name=asc(name), kind=kind, regs=regs, year=int(year), held=int(held), chance=int(chance), ai=ai == "1", units=us, desc=asc(desc), gen=asc(gen), tiles=tiles, names={asc(k.strip()): asc(v.strip()) for k, v in nm.items()}))
if err: print("\n".join("ERROR " + e for e in err)); sys.exit(1)
data = ["// ---------------------------------------------------------------- data (generated)",
        "local NATIVE = {" + ", ".join(f"{f} = true" for f in NATIVE) + "}", "local BREAKAWAYS = ["]
for r in out:
    data.append("    { id = %s, faction = %s, name = %s, kind = %s, minYear = %d, minHeld = %d, chance = %d, aiOnly = %s, units = %s, general = %s, desc = %s,\n      tiles = %s,\n      regions = %s }," % (
        sq(r["id"]), sq(r["fac"]), sq(r["name"]), sq(r["kind"]), r["year"], r["held"], r["chance"], "true" if r["ai"] else "false",
        sql(r["units"]), sq(r["gen"]), sq(r["desc"]), json.dumps(r["tiles"]), sql(r["regs"])))
    data[-1] = data[-1][:-3] + ",\n      names = {" +", ".join("[%s] = %s" % (sq(k), sq(v)) for k, v in r["names"].items()) + "} },"
data.append("]")
tpl = open(os.path.join(B, "dlva_breakaways.template.nut"), encoding="utf-8").read(); assert "/*DATA*/" in tpl
os.makedirs(os.path.join(OUT, "game-script", "modules"), exist_ok=True)
open(os.path.join(OUT, "game-script", "modules", "dlva_breakaways.nut"), "w", encoding="utf-8", newline="\n").write(tpl.replace("/*DATA*/", "\n".join(data)))
json.dump({"base": {}, "new_game_files": ["/script/modules/dlva_breakaways.nut"]}, open(os.path.join(OUT, "BASE.json"), "w"), indent=1)
with open(os.path.join(OUT, "REPORT.txt"), "w", encoding="utf-8") as fo:
    fo.write(f"native factions ({len(NATIVE)}): {' '.join(NATIVE)}\n")
    for w in warn: fo.write("WARN " + w + "\n")
    for r in out:
        own = {}
        for x in r["regs"]: own[OWN[x]] = own.get(OWN[x], 0) + 1
        fo.write(f"{r['name']} ({r['id']} -> {r['fac']}, {r['kind']}, from {r['year']}, holder needs {r['held']}, {r['chance']}%/turn{', AI only' if r['ai'] else ''}): {len(r['regs'])} regions, now held by {own}\n")
print(f"stage written to {OUT}: {len(out)} breakaways, {len(warn)} skipped")
for w in warn: print("WARN", w)
