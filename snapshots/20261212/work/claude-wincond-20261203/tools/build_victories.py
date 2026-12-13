"""Build the prestige-victories stage on live: script module + traits + trait text.
usage: python build_victories.py OUTDIR [DATADIR]
OUTDIR gets data/export_descr_character_traits.txt, data/text/export_VnVs.txt, game-script/modules/dlva_victories.nut, BASE.json, REGIONS.txt.
Fails on any region id not on the live map."""
import sys, os, re, csv, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); V = os.path.join(ROOT, "victories")
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
OUT = sys.argv[1]; D = sys.argv[2] if len(sys.argv) > 2 else os.path.join(GAME, r"mods\Deus_Lo_Vult_Ascendance_Beta_1180\data")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def rd(p):
    b = open(p, "rb").read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"): return b.decode("utf-16")
    try: return b.decode("utf-8-sig")
    except UnicodeDecodeError: return b.decode("latin-1")
err = []
# live land regions + positions
txt = rd(os.path.join(D, r"text\imperial_campaign_regions_and_settlement_names.txt"))
RNAME = dict(re.findall(r"^\{([^}]+)\}\s*(.*?)\s*$", txt, re.M))
POS = {r["region"]: (float(r["lon"]), float(r["lat"])) for r in csv.DictReader(open(os.path.join(ROOT, "settlements-live.csv"), encoding="utf-8"))}
strat = rd(os.path.join(D, r"world\maps\campaign\imperial_campaign\descr_strat.txt"))
LAND = set(re.findall(r"^\s*region\s+(\S+)", strat, re.M)) & set(POS)
if len(LAND) < 900: err.append(f"only {len(LAND)} settled regions found")
def check(r, where):
    if r not in LAND: err.append(f"{where}: region {r} not a settled region on the live map")
    return r
def sqstr(s): return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
def sqlist(xs): return "[" + ", ".join(sqstr(x) for x in xs) + "]"
# macro regions
macros = []
for l in open(os.path.join(V, "macro-regions.txt"), encoding="utf-8"):
    if l.startswith("#") or not l.strip(): continue
    k, n, t, b = l.strip().split("|"); macros.append((k, n, t, [tuple(map(float, x.split(","))) for x in b.split(";")]))
members = {k: [] for k, *_ in macros}
for r in sorted(LAND):
    x, y = POS[r]
    for k, n, t, bs in macros:
        if any(a <= x <= b and c <= y <= d for a, b, c, d in bs): members[k].append(r); break
    else: err.append(f"region {r} in no macro-region")
# crowns + hubs
crowns, hubs = [], None
for l in open(os.path.join(V, "crowns-hubs.txt"), encoding="utf-8"):
    if l.startswith("#") or not l.strip(): continue
    f = l.strip().split("|")
    if f[0] == "crown": crowns.append((f[1], f[2], [check(r, "crown " + f[1]) for r in f[3].split(",")]))
    elif f[0] == "hubs": hubs = dict(min=int(f[1]), money=int(f[2]), turns=int(f[3]), regions=[check(r, "hubs") for r in f[4].split(",")])
# holy cities from the live faiths module
fm = os.path.join(GAME, r"script\modules\dlva_faiths.nut")
holy = {}
if os.path.exists(fm):
    for faith, lst in re.findall(r"^\s*(\w+)\s*=\s*\{[^{}]*?holy\s*=\s*\[([^\]]*)\]", rd(fm), re.M | re.S):
        holy[faith] = [r for r in re.findall(r'"([^"]+)"', lst)]
        for r in holy[faith]: check(r, "holy " + faith)
else: err.append("dlva_faiths.nut not installed: holy cities unknown")
if err: print("\n".join("ERROR " + e for e in err)); sys.exit(1)
data = ["// ---------------------------------------------------------------- data (generated)",
        "local HEG = { share = 0.75, min = 4 }",
        "local MACRO = {"]
for k, n, t, _ in macros:
    data.append(f"    {k} = {{ name = {sqstr(n)}, title = {sqstr(t)}, regions = {sqlist(members[k])} }},")
data += ["}", "local CROWNS = {"]
for k, t, rs in crowns: data.append(f"    {k} = {{ title = {sqstr(t)}, regions = {sqlist(rs)} }},")
data += ["}", f"local HUBS = {{ min = {hubs['min']}, money = {hubs['money']}, turns = {hubs['turns']}, regions = {sqlist(hubs['regions'])} }}", "local HOLY = {"]
for f, rs in holy.items(): data.append(f"    {f} = {sqlist(rs)},")
data.append("}")
tpl = open(os.path.join(V, "dlva_victories.template.nut"), encoding="utf-8").read()
assert "/*DATA*/" in tpl
nut = tpl.replace("/*DATA*/", "\n".join(data))
os.makedirs(os.path.join(OUT, "game-script", "modules"), exist_ok=True)
open(os.path.join(OUT, "game-script", "modules", "dlva_victories.nut"), "w", encoding="utf-8", newline="\n").write(nut)
base = {}
# traits
rel = "export_descr_character_traits.txt"; src = os.path.join(D, rel); base["/" + rel] = sha(src)
t = open(src, encoding="utf-8", errors="surrogateescape", newline="").read()
if "Trait DLVA_Hegemon" not in t:
    nl = "\r\n" if "\r\n" in t else "\n"
    block = open(os.path.join(V, "victory-traits.txt"), encoding="utf-8").read().replace("\n", nl)
    m = re.search(r"(?m)^Trigger\s", t); t = t[:m.start()] + block + nl + t[m.start():]
os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
open(os.path.join(OUT, "data", rel), "w", encoding="utf-8", errors="surrogateescape", newline="").write(t)
for relv in ("text/export_VnVs.txt", "text/english/export_VnVs.txt"):
    src = os.path.join(D, *relv.split("/"))
    if not os.path.exists(src): continue
    base["/" + relv] = sha(src)
    raw = open(src, "rb").read(); assert raw[:2] == b"\xff\xfe", relv
    vt = raw[2:].decode("utf-16-le")
    if "{DLVA_Hegemon_1}" not in vt:
        vt = vt.rstrip() + "\r\n" + open(os.path.join(V, "victory-traits-text.txt"), encoding="utf-8").read().replace("\n", "\r\n")
    dst = os.path.join(OUT, "data", *relv.split("/")); os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "wb").write(b"\xff\xfe" + vt.encode("utf-16-le"))
json.dump({"base": base, "new_game_files": ["/script/modules/dlva_victories.nut"]}, open(os.path.join(OUT, "BASE.json"), "w"), indent=1)
with open(os.path.join(OUT, "REGIONS.txt"), "w", encoding="utf-8") as fo:
    for k, n, t, _ in macros:
        need = max(4, -(-len(members[k]) * 3 // 4)); need = min(need, len(members[k]))
        fo.write(f"{n} ({t}): {len(members[k])} settlements, need {need}: {', '.join(RNAME.get(r, r) for r in members[k])}\n")
    for k, t, rs in crowns: fo.write(f"CROWN {t}: {', '.join(RNAME.get(r, r) for r in rs)}\n")
    fo.write(f"TRADE: {hubs['min']} of {', '.join(RNAME.get(r, r) for r in hubs['regions'])}; {hubs['money']} florins for {hubs['turns']} turns\n")
    for f, rs in holy.items(): fo.write(f"HOLY {f}: {', '.join(RNAME.get(r, r) for r in rs)}\n")
print(f"stage written to {OUT}: {len(macros)} macro-regions, {len(crowns)} crowns, {len(holy)} faiths")
