"""Build the formable-nations stage on live.
usage: python build_formables.py OUTDIR [DATADIR]
OUTDIR gets game-script/modules/dlva_formables.nut, BASE.json, REPORT.txt. Fails on unknown regions/factions."""
import sys, os, re, json, unicodedata
# names go to the engine as literal text: keep them ASCII (accents may not survive the literal path)
def asc(t): return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); F = os.path.join(ROOT, "formables")
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
OUT = sys.argv[1]; D = sys.argv[2] if len(sys.argv) > 2 else os.path.join(GAME, r"mods\Deus_Lo_Vult_Ascendance_Beta_1180\data")
def rd(p):
    b = open(p, "rb").read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"): return b.decode("utf-16")
    try: return b.decode("utf-8-sig")
    except UnicodeDecodeError: return b.decode("latin-1")
strat = rd(os.path.join(D, r"world\maps\campaign\imperial_campaign\descr_strat.txt"))
owner, cur = {}, None
for l in strat.splitlines():
    if "start of regions section" in l: break
    m = re.match(r"^faction\s+(\w+)", l)
    if m: cur = m.group(1)
    m = re.match(r"^\s*region\s+(\S+)", l)
    if m and cur: owner[m.group(1)] = cur
SMF = set(re.findall(r"(?m)^faction\s+(\w+)", rd(os.path.join(D, "descr_sm_factions.txt"))))
RNAME = dict(re.findall(r"^\{([^}]+)\}\s*(.*?)\s*$", rd(os.path.join(D, r"text\imperial_campaign_regions_and_settlement_names.txt")), re.M))
err, rows = [], []
def sq(s): return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
def sql(xs): return "[" + ", ".join(sq(x) for x in xs) + "]"
for l in open(os.path.join(F, "formables-1180.txt"), encoding="utf-8"):
    if l.startswith("#") or not l.strip(): continue
    fid, name, short, formers, after, req, absorb, amax, money, desc = [x.strip() for x in l.rstrip("\n").split("|")]
    formers = [x.strip() for x in formers.split(",") if x.strip()]; absorb = [x.strip() for x in absorb.split(",") if x.strip()]
    groups = []
    for g in req.split(";"):
        lab, rs = g.split(":", 1); rs = [r.strip() for r in rs.split(",") if r.strip()]
        for r in rs:
            if r not in owner: err.append(f"{fid}: region {r} not a settled region on the live map")
        groups.append((asc(lab.strip()), rs))
    for x in formers + absorb:
        if not x.startswith("@") and x != "*" and x not in SMF: err.append(f"{fid}: faction {x} not in descr_sm_factions")
    rows.append(dict(id=fid, name=asc(name), short=asc(short), formers=formers, after=after, groups=groups, absorb=absorb, amax=int(amax), money=int(money), desc=asc(desc)))
ids = {r["id"] for r in rows}
for r in rows:
    if r["after"] and r["after"] not in ids: err.append(f"{r['id']}: after {r['after']} unknown")
    for x in r["formers"]:
        if x.startswith("@") and x[1:] not in ids: err.append(f"{r['id']}: former {x} unknown")
if err: print("\n".join("ERROR " + e for e in err)); sys.exit(1)
data = ["// ---------------------------------------------------------------- data (generated)", "local FORMABLES = ["]
for r in rows:
    gs = ", ".join("{ label = %s, regions = %s }" % (sq(a), sql(b)) for a, b in r["groups"])
    data.append("    { id = %s, name = %s, short = %s, formers = %s, after = %s, groups = [%s], absorb = %s, absorbMax = %d, money = %d, desc = %s }," % (
        sq(r["id"]), sq(r["name"]), sq(r["short"]), sql(r["formers"]), sq(r["after"]), gs, sql(r["absorb"]), r["amax"], r["money"], sq(r["desc"])))
data.append("]")
tpl = open(os.path.join(F, "dlva_formables.template.nut"), encoding="utf-8").read(); assert "/*DATA*/" in tpl
os.makedirs(os.path.join(OUT, "game-script", "modules"), exist_ok=True)
open(os.path.join(OUT, "game-script", "modules", "dlva_formables.nut"), "w", encoding="utf-8", newline="\n").write(tpl.replace("/*DATA*/", "\n".join(data)))
json.dump({"base": {}, "new_game_files": ["/script/modules/dlva_formables.nut"]}, open(os.path.join(OUT, "BASE.json"), "w"), indent=1)
with open(os.path.join(OUT, "REPORT.txt"), "w", encoding="utf-8") as fo:
    for r in rows:
        fo.write(f"{r['name']} ({r['id']}): formed by {', '.join(r['formers'])}" + (f" after {r['after']}" if r['after'] else "") + f"; absorbs {', '.join(r['absorb'])} (<= {r['amax']} settlements); {r['money']} florins\n")
        for lab, rs in r["groups"]: fo.write(f"  {lab}: " + ", ".join(f"{RNAME.get(x, x)} [{owner[x]}]" for x in rs) + "\n")
print(f"stage written to {OUT}: {len(rows)} formables")
