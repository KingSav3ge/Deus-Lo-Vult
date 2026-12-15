"""Build the technology-diffusion stage on live DLVA data.
usage: python build_tech.py OUTDIR [--runs N]
Reads tech/tech-1180.txt, the live EDU, descr_sm_factions, descr_strat, map_regions.tga, map_ground_types.tga,
descr_regions and settlements-live.csv. Writes:
  OUTDIR/game-script/modules/dlva_tech.nut   the M2EX module (template tech/dlva_tech.template.nut + data)
  OUTDIR/data/.../campaign_script.txt         the world 1326 gunpowder block removed (gunpowder becomes per faction)
  OUTDIR/BASE.json                            live hashes this stage was built on
  OUTDIR/REPORT.txt                           validation, sphere census, unit expansion, pacing simulation
  OUTDIR/HANDOFF-builds-and-units.md          missing American / content-pending items
Fails (exit 1) on any unknown unit name, sphere, macro-region or chain."""
import sys, os, re, csv, json, hashlib, random, fnmatch, collections
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
D = os.path.join(GAME, r"mods\Deus_Lo_Vult_Ascendance_Beta_1180\data")
CAMP = os.path.join(D, r"world\maps\campaign\imperial_campaign")
OUT = sys.argv[1]
RUNS = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 100
def argf(k, d): return float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
ORIGIN_P = argf("--origin", 0.01)   # chance per turn for a faction holding land in a tech's origin macro-region
SPREAD_K = argf("--spread", 0.25)    # multiplier on the neighbour, war and port bonuses from the table
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def rd(p):
    b = open(p, "rb").read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"): return b.decode("utf-16")
    try: return b.decode("utf-8-sig")
    except UnicodeDecodeError: return b.decode("latin-1")
err, rep = [], []
def R(s=""): rep.append(s)

# ------------------------------------------------------------------ table
SPHERES = ["europe", "mena", "africa_west", "africa_east", "africa_central", "woodland", "meso", "andes"]
CULT_SPHERE = {"northern_european": "europe", "southern_european": "europe", "eastern_european": "europe", "greek": "europe",
               "middle_eastern": "mena", "steppe": "mena", "african": "africa_central", "east_african": "africa_east", "north_african": "mena",
               "nativeindian": "woodland", "mesoamerican": "meso"}
SPHERE_OVERRIDE = {  # by faction id: northern Andes peoples use the Andean sphere; Amazonian chiefdoms the woodland one
    "cundiboyacense_communities": "andes", "sierra_nevada_communities": "andes", "sinu_san_jorge_chiefdoms": "andes",
    "marajoara_chiefdoms": "woodland", "santarem": "woodland",
    # Africa (Ian 12-04): the Arabized north is already middle_eastern culture, so mena. West coast + Sahel, east coast + Horn + Nubia
    # are their own spheres; everyone else African (jungle interior and the south) defaults to africa_central.
    **{f: "africa_west" for f in ("ghana", "soso", "manden", "gao", "djenne", "kanem", "kano", "daju", "benin", "ife")},
    **{f: "africa_east" for f in ("kilwa", "zagwe", "shewa", "damot", "makuria")}}
# Africa reaches these spheres' techs only by contact (base chance 0, neighbour/war bonuses apply)
# West: trans-Saharan caravans to the Maghreb, later Portuguese ships on the Guinea coast. East: Red Sea and Indian Ocean trade.
# Interior: only what trickles in from neighbours who already have it.
CONTACT_ACCESS = {"africa_west": ["mena", "europe"], "africa_east": ["mena"], "africa_central": ["mena", "europe"]}
edu = [l.split(None, 1)[1].strip() for l in rd(os.path.join(D, "export_descr_unit.txt")).splitlines() if re.match(r"type\s", l)]
EDU = set(edu)
macros = {}
for l in open(os.path.join(ROOT, "victories", "macro-regions.txt"), encoding="utf-8"):
    if l.startswith("#") or not l.strip(): continue
    k, n, t, b = l.strip().split("|"); macros[k] = (n, [tuple(map(float, x.split(","))) for x in b.split(";")])
edb = rd(os.path.join(D, "export_descr_buildings.txt"))
CHAINS = {}
for m in re.finditer(r"^building\s+(\w+)\s*$.*?levels\s+([^\n]+)", edb, re.M | re.S): CHAINS[m.group(1)] = m.group(2).split()
techs = []
for ln, l in enumerate(open(os.path.join(ROOT, "tech", "tech-1180.txt"), encoding="utf-8"), 1):
    if l.startswith("#") or not l.strip(): continue
    f = [x.strip() for x in l.rstrip("\n").split("|")]
    if len(f) != 10: err.append(f"line {ln}: {len(f)} fields"); continue
    tid, name, year, sph, orig, ch, gate, unl, ret, desc = f
    ch = [float(x) for x in ch.split(",")]
    sph = sph.split()
    for s in sph:
        if s not in SPHERES: err.append(f"{tid}: unknown sphere {s}")
    orig = orig.split()
    for o in orig:
        if o not in macros: err.append(f"{tid}: unknown macro-region {o}")
    gates, contact = [], 0
    for g in gate.split():
        c, lv = g.split(":")
        if c == "contact": contact = int(lv); continue
        if c not in CHAINS: err.append(f"{tid}: unknown building chain {c}")
        elif int(lv) >= len(CHAINS[c]): err.append(f"{tid}: {c} has no level {lv}")
        gates.append([c, int(lv)])
    def expand(spec, what):
        out = []
        for p in [x.strip() for x in spec.split(";") if x.strip()]:
            hit = [u for u in edu if fnmatch.fnmatchcase(u, p)]
            if not hit: err.append(f"{tid}: {what} '{p}' matches no EDU unit")
            out += [u for u in hit if u not in out]
        return out
    techs.append(dict(id=tid, name=name, year=int(year), spheres=sph, origins=orig, base=ch[0], neigh=ch[1], war=ch[2], port=ch[3],
                      gates=gates, contact=contact, unlocks=expand(unl, "unlock"), retires=expand(ret, "retire"), desc=desc))
ids = [t["id"] for t in techs]
if len(set(ids)) != len(ids): err.append("duplicate tech ids")

# ------------------------------------------------------------------ factions, regions, map
sm = rd(os.path.join(D, "descr_sm_factions.txt"))
culture, cur = {}, None
for l in sm.splitlines():
    m = re.match(r"\s*faction\s+(\w+)", l)
    if m: cur = m.group(1)
    m = re.match(r"\s*culture\s+(\w+)", l)
    if m and cur: culture[cur] = m.group(1)
sphere_of = {}
for fn, c in culture.items():
    if fn == "slave": continue
    s = SPHERE_OVERRIDE.get(fn, CULT_SPHERE.get(c))
    if s is None: err.append(f"faction {fn}: culture {c} has no sphere")
    else: sphere_of[fn] = s
rows = list(csv.DictReader(open(os.path.join(ROOT, "settlements-live.csv"), encoding="utf-8")))
POS = {r["region"]: (float(r["lon"]), float(r["lat"])) for r in rows}
TILE = {r["region"]: (int(r["x"]), int(r["y"])) for r in rows}
OWNER = {r["region"]: r["owner"] for r in rows}
def macro_of(r):
    x, y = POS[r]
    for k, (n, bs) in macros.items():
        if any(a <= x <= b and c <= y <= d for a, b, c, d in bs): return k
    return None
MAC = {r: macro_of(r) for r in POS}
need_macros = {o for t in techs for o in t["origins"]}
origin_regions = {k: sorted(r for r in POS if MAC[r] == k) for k in need_macros}
# tile <-> lon/lat (least squares, same registration as the victories builder)
A = np.array([[TILE[r][0], 1] for r in POS]); lon = np.array([POS[r][0] for r in POS])
B = np.array([[TILE[r][1], 1] for r in POS]); lat = np.array([POS[r][1] for r in POS])
kx, cx = np.linalg.lstsq(A, lon, rcond=None)[0]; ky, cy = np.linalg.lstsq(B, lat, rcond=None)[0]
def x_of_lon(L): return int(round((L - cx) / kx))
def y_of_lat(L): return int(round((L - cy) / ky))
R(f"registration: lon = {kx:.5f}*x + {cx:.2f}, lat = {ky:.5f}*y + {cy:.2f}")
# region adjacency + coast from map_regions.tga
dr = rd(os.path.join(D, r"world\maps\base\descr_regions.txt")).splitlines()
col2reg, curreg = {}, None
for l in dr:
    t = l.split(";")[0]
    if not t.strip(): continue
    if not t[0].isspace(): curreg = t.strip(); continue
    if curreg and re.match(r"^\s*\d+\s+\d+\s+\d+\s*$", t): col2reg[tuple(map(int, t.split()))] = curreg; curreg = None
im = np.array(Image.open(os.path.join(D, r"world\maps\base\map_regions.tga")).convert("RGB"))[::-1]  # row 0 = y 0
H, W, _ = im.shape
code = (im[:, :, 0].astype(np.int64) << 16) | (im[:, :, 1].astype(np.int64) << 8) | im[:, :, 2]
SEA = (41 << 16) | (140 << 8) | 233
c2r = {(a << 16) | (b << 8) | c: r for (a, b, c), r in col2reg.items()}
adj, coast = collections.defaultdict(set), set()
for a, b in ((code[:, :-1], code[:, 1:]), (code[:-1, :], code[1:, :])):
    d = a != b
    for p, q in set(zip(a[d].tolist(), b[d].tolist())):
        rp, rq = c2r.get(p), c2r.get(q)
        if rp and rq: adj[rp].add(rq); adj[rq].add(rp)
        elif rp and q == SEA: coast.add(rp)
        elif rq and p == SEA: coast.add(rq)
land_regions = set(POS)
ADJ = {r: sorted(x for x in adj[r] if x in land_regions) for r in land_regions}
COAST = sorted(r for r in coast if r in land_regions)
R(f"regions {len(land_regions)}, coastal {len(COAST)}, adjacency pairs {sum(len(v) for v in ADJ.values()) // 2}")
# ocean gate: deep sea / ocean tiles of the open Atlantic at least 3 tiles from land
g = np.array(Image.open(os.path.join(D, r"world\maps\base\map_ground_types.tga")).convert("RGB"))[::-1][1::2, 1::2][:H, :W]
gcode = (g[:, :, 0].astype(np.int64) << 16) | (g[:, :, 1].astype(np.int64) << 8) | g[:, :, 2]
deep = (gcode == (128 << 16)) | (gcode == (64 << 16))
sea = code == SEA
near = np.zeros_like(sea)
landm = ~sea
for dy in range(-3, 4):
    for dx in range(-3, 4):
        near |= np.roll(np.roll(landm, dy, 0), dx, 1)
X0, X1 = x_of_lon(-72.0), x_of_lon(-12.0)
Y0, Y1 = y_of_lat(5.0), y_of_lat(62.0)
mask = deep & sea & ~near
band = np.zeros_like(mask); band[max(0, Y0):min(H, Y1 + 1), max(0, X0):min(W, X1 + 1)] = True
mask &= band
ocean_rows = {}
for y in range(H):
    row = mask[y]
    if not row.any(): continue
    idx = np.flatnonzero(np.diff(np.concatenate(([0], row.view(np.int8), [0]))))
    ocean_rows[y] = idx.tolist()  # start,end pairs
R(f"ocean gate tiles: {int(mask.sum())} in {len(ocean_rows)} rows (x {X0}..{X1}, y {Y0}..{Y1})")
NORSE_Y = y_of_lat(58.0); CONTACT_X = x_of_lon(-30.0); REFORM_Y = y_of_lat(47.0)
# colonial landing regions: coastal American regions
LANDING = {}
for key, (lo, la) in {"hispaniola": (-71.0, 19.0), "veracruz": (-96.5, 19.2), "chesapeake": (-76.5, 38.0), "bahia": (-38.5, -12.9), "florida": (-81.5, 28.0), "yucatan": (-89.0, 21.0)}.items():
    best = min((r for r in COAST), key=lambda r: (POS[r][0] - lo) ** 2 + (POS[r][1] - la) ** 2)
    LANDING[key] = best
R("landing regions: " + ", ".join(f"{k}={v}" for k, v in LANDING.items()))
AMERICAS = sorted(r for r in POS if POS[r][0] < -30)
if err: print("\n".join("ERROR " + e for e in err)); sys.exit(1)

# ------------------------------------------------------------------ pacing simulation (gates ignored: an upper bound on speed)
fac = sorted({OWNER[r] for r in POS} - {"slave"} & set(sphere_of))
owned = collections.defaultdict(set)
for r in POS: owned[OWNER[r]].add(r)
nb = {f: set() for f in fac}
for f in fac:
    for r in owned[f]:
        for q in ADJ[r]:
            o = OWNER.get(q)
            if o in nb and o != f: nb[f].add(o)
port = {f: any(r in COAST for r in owned[f]) for f in fac}
orig_f = {t["id"]: {f for f in fac if any(MAC[r] in t["origins"] for r in owned[f])} for t in techs}
def eligible(t, f):
    s = sphere_of[f]
    if s in t["spheres"]: return "full"
    if any(x in t["spheres"] for x in CONTACT_ACCESS.get(s, [])): return "contact"
    return None
TURNS = (1550 - 1180) * 4
res = collections.defaultdict(list)
rng = random.Random(1180)
for run in range(RUNS):
    has = {f: {} for f in fac}; contact = {}
    for turn in range(TURNS):
        year = 1180 + turn // 4
        if "at" not in contact and any("tech_oceanic_navigation" in has[f] for f in fac if sphere_of[f] in ("europe", "mena")):
            contact["at"] = turn + rng.randint(8, 60)
        for t in techs:
            if year < t["year"]: continue
            for f in fac:
                if t["id"] in has[f]: continue
                e = eligible(t, f)
                if not e: continue
                if t["contact"]:
                    if "at" not in contact or turn < contact["at"] + t["contact"]: continue
                p = t["base"] if e == "full" else 0.0
                if f in orig_f[t["id"]]: p = max(p, ORIGIN_P)
                if any(t["id"] in has[n] for n in nb[f]): p += SPREAD_K * (t["neigh"] + t["war"] * 0.25)  # war: assume a quarter of borders at war
                if port[f]: p += SPREAD_K * t["port"]
                if p > 0 and rng.random() < p: has[f][t["id"]] = year
    for f in fac:
        for tid, y in has[f].items(): res[(tid, sphere_of[f])].append(y)
    for t in techs:
        for s in SPHERES:
            n = sum(1 for f in fac if sphere_of[f] == s and eligible(t, f))
            got = sum(1 for f in fac if sphere_of[f] == s and t["id"] in has[f])
            if n: res[("cover", t["id"], s)].append(got / n)
R(""); R(f"PACING (origin {ORIGIN_P}/turn, spread x{SPREAD_K}; {RUNS} runs, 4 turns a year, {len(fac)} factions, building gates ignored):")
R(f"{'tech':34s} {'sphere':9s} {'earliest':>8s} {'first':>6s} {'median':>6s} {'last':>6s} {'by 1550':>8s}")
for t in techs:
    for s in SPHERES:
        ys = sorted(res.get((t["id"], s), []))
        cov = res.get(("cover", t["id"], s), [])
        if not cov: continue
        if not ys: R(f"{t['id']:34s} {s:9s} {t['year']:8d} {'-':>6s} {'-':>6s} {'-':>6s} {0:7.0%}"); continue
        R(f"{t['id']:34s} {s:9s} {t['year']:8d} {ys[0]:6d} {ys[len(ys)//2]:6d} {ys[-1]:6d} {sum(cov)/len(cov):7.0%}")

# ------------------------------------------------------------------ emit module
def sq(s): return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
def sql(xs): return "[" + ", ".join(sq(x) for x in xs) + "]"
data = ["// ---------------------------------------------------------------- data (generated by tools/build_tech.py)",
        f"local GEO = {{ contactX = {CONTACT_X}, norseY = {NORSE_Y}, reformY = {REFORM_Y} }}",
        f"local PACE = {{ origin = {ORIGIN_P}, spread = {SPREAD_K} }}",
        "local TECHS = ["]
for t in techs:
    data.append("    { id = %s, name = %s, year = %d, spheres = %s, origins = %s, base = %s, neigh = %s, war = %s, port = %s, gates = [%s], contact = %d, unlocks = %s, retires = %s, desc = %s }," % (
        sq(t["id"]), sq(t["name"]), t["year"], sql(t["spheres"]), sql(t["origins"]), t["base"], t["neigh"], t["war"], t["port"],
        ", ".join("[%s, %d]" % (sq(c), l) for c, l in t["gates"]), t["contact"], sql(t["unlocks"]), sql(t["retires"]), sq(t["desc"])))
data.append("]")
data.append("local SPHERE_OF = {")
for f in sorted(sphere_of): data.append(f"    {f} = {sq(sphere_of[f])},")
data.append("}")
data.append("local CONTACT_ACCESS = { " + ", ".join(f"{k} = {sql(v)}" for k, v in CONTACT_ACCESS.items()) + " }")
data.append("local MACRO_OF = {")
for r in sorted(POS):
    if MAC[r] in need_macros: data.append(f"    [{sq(r)}] = {sq(MAC[r])},")
data.append("}")
data.append("local ADJ = {")
for r in sorted(ADJ): data.append(f"    [{sq(r)}] = {sql(ADJ[r])},")
data.append("}")
data.append("local COAST = {" + ", ".join(f"[{sq(r)}] = true" for r in COAST) + "}")
data.append("local AMERICAS = {" + ", ".join(f"[{sq(r)}] = true" for r in AMERICAS) + "}")
data.append("local RTILE = {")
for r in sorted(TILE): data.append(f"    [{sq(r)}] = [{TILE[r][0]}, {TILE[r][1]}],")
data.append("}")
data.append("local LANDING = " + sql(list(dict.fromkeys(LANDING.values()))))
data.append("local OCEAN = {")
for y, runs in ocean_rows.items(): data.append(f"    [{y}] = [{', '.join(map(str, runs))}],")
data.append("}")
tpl = open(os.path.join(ROOT, "tech", "dlva_tech.template.nut"), encoding="utf-8").read()
assert "/*DATA*/" in tpl
os.makedirs(os.path.join(OUT, "game-script", "modules"), exist_ok=True)
open(os.path.join(OUT, "game-script", "modules", "dlva_tech.nut"), "w", encoding="utf-8", newline="\n").write(tpl.replace("/*DATA*/", "\n".join(data)))

# ------------------------------------------------------------------ campaign_script: drop the world 1326 gunpowder block
base = {}
cs_rel = "/world/maps/campaign/imperial_campaign/campaign_script.txt"
cs_src = D + cs_rel.replace("/", "\\")
base[cs_rel] = sha(cs_src)
cs = open(cs_src, "rb").read().decode("latin-1")
blk = re.search(r"monitor_event FactionTurnStart FactionIsLocal\r?\n(?:(?!monitor_event).)*?set_event_counter gunpowder_discovered 1.*?end_monitor\r?\n", cs, re.S)
if not blk:
    # already removed by the installed tech module (live carries the replacement comment): nothing to change
    if "gunpowder_discovered is now set by the dlva_tech module" in cs: base.pop(cs_rel); R(""); R("campaign_script: 1326 gunpowder block already removed on live; no campaign_script staged.")
    else: err.append("1326 gunpowder block not found in live campaign_script")
else:
    nl = "\r\n" if "\r\n" in cs else "\n"
    cs = cs[:blk.start()] + "; gunpowder_discovered is now set by the dlva_tech module when the first faction learns gunpowder." + nl + cs[blk.end():]
    p = os.path.join(OUT, "data", *cs_rel.strip("/").split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(cs.encode("latin-1"))
    R(""); R("campaign_script: removed block:"); R(blk.group(0).strip())
if err: print("\n".join("ERROR " + e for e in err)); sys.exit(1)
json.dump({"base": base, "new_game_files": ["/script/modules/dlva_tech.nut"]}, open(os.path.join(OUT, "BASE.json"), "w"), indent=1)

# ------------------------------------------------------------------ report + handoff
cen = collections.Counter(sphere_of.values())
head = ["DLVA technology stage report", "", "spheres: " + ", ".join(f"{s} {cen[s]}" for s in SPHERES), ""]
for t in techs:
    head.append(f"{t['id']} ({t['year']}, {' '.join(t['spheres'])}): unlocks {len(t['unlocks'])} [{', '.join(t['unlocks'])}]; retires {len(t['retires'])} [{', '.join(t['retires'])}]"
                + (f"; origins {' '.join(t['origins'])} ({sum(len(origin_regions[o]) for o in t['origins'])} regions)" if t["origins"] else ""))
open(os.path.join(OUT, "REPORT.txt"), "w", encoding="utf-8").write("\n".join(head + [""] + rep) + "\n")
print("\n".join(head + [""] + rep))
