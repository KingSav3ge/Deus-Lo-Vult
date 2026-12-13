"""Read-only cross-file consistency audit of the live DLVA install.
usage: python audit_live.py [MODROOT] > report.txt
"""
import re, sys, os, hashlib, collections
from PIL import Image
import numpy as np

GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
MOD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(GAME, r"mods\Deus_Lo_Vult_Ascendance_Beta_1180")
D = os.path.join(MOD, "data")
CAMP = os.path.join(D, r"world\maps\campaign\imperial_campaign")
BASE = os.path.join(D, r"world\maps\base")

issues = collections.defaultdict(list)   # severity -> list
def bad(sev, area, msg): issues[(sev, area)].append(msg)

def rd(p):
    if not os.path.exists(p) and "\\text\\" in p and "\\english\\" not in p: p = p.replace("\\text\\", "\\text\\english\\")
    b = open(p, "rb").read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"): return b.decode("utf-16")
    try: return b.decode("utf-8-sig")
    except UnicodeDecodeError: return b.decode("latin-1")
def nocom(t): return "\n".join(l.split(";")[0] for l in t.splitlines())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()[:8] if os.path.exists(p) else "MISSING"

HASH = {}
for rel in [r"world\maps\campaign\imperial_campaign\descr_strat.txt", r"world\maps\base\map_regions.tga",
            r"world\maps\base\descr_regions.txt", r"world\maps\base\map_ground_types.tga",
            r"world\maps\campaign\imperial_campaign\campaign_script.txt", "export_descr_buildings.txt",
            "export_descr_unit.txt", "descr_sm_factions.txt", "descr_names.txt", "export_descr_character_traits.txt",
            r"text\expanded.txt", r"text\english\expanded.txt", "descr_ex.txt"]:
    HASH[rel] = sha(os.path.join(D, rel))

# ---------- factions
smf = nocom(rd(os.path.join(D, "descr_sm_factions.txt")))
SMF = re.findall(r"^faction\s+(\w+)", smf, re.M)
smf_blocks = re.split(r"^faction\s+", smf, flags=re.M)[1:]
SMF_INFO = {}
for b in smf_blocks:
    fid = b.split()[0]
    def g(k):
        m = re.search(r"^\s*%s\s+(.+)$" % k, b, re.M); return m.group(1).strip() if m else None
    SMF_INFO[fid] = dict(culture=g("culture"), religion=g("religion"), symbol=g("symbol"),
                         loading_logo=g("loading_logo"), horde=re.findall(r"^\s*horde_unit\s+(.+?)\s*$", b, re.M))
dup = [f for f, c in collections.Counter(SMF).items() if c > 1]
if dup: bad("FAIL", "factions", f"duplicate sm_factions ids {dup}")
ex = rd(os.path.join(D, "descr_ex.txt"))
mf = re.search(r"^max_factions\s+(\d+)", ex, re.M)
mfv = int(mf.group(1)) if mf else None
if mfv is None or mfv < len(SMF): bad("FAIL", "factions", f"max_factions {mfv} < sm_factions {len(SMF)}")
for f, i in SMF_INFO.items():
    for k in ("symbol", "loading_logo"):
        if i[k] and not os.path.exists(os.path.join(D, i[k].replace("/", "\\"))) and not os.path.exists(os.path.join(GAME, "data", i[k])):
            bad("WARN", "factions", f"{f} {k} file missing in mod (may be packed): {i[k]}")

# ---------- strat
strat_raw = rd(os.path.join(CAMP, "descr_strat.txt"))
strat = nocom(strat_raw)
LISTS = {}
for n, b in re.findall(r"^(playable|unlockable|nonplayable)\s*\n(.*?)^end", strat, re.M | re.S): LISTS[n] = b.split()
LISTED = set(sum(LISTS.values(), []))
fparts = re.split(r"^(faction\s+\w+.*)$", strat, flags=re.M)
FBLOCK = {}
for i in range(1, len(fparts), 2):
    fid = fparts[i].split()[1].rstrip(",")
    body = fparts[i + 1]
    if fid in FBLOCK: bad("FAIL", "strat", f"faction block {fid} twice")
    FBLOCK[fid] = body
# cut last faction body at regions section
STRAT_F = list(FBLOCK)
for f in STRAT_F:
    if f not in SMF: bad("FAIL", "strat", f"strat faction {f} not in descr_sm_factions")
    if f not in LISTED: bad("FAIL", "strat", f"strat faction {f} not in playable/unlockable/nonplayable lists")
for f in LISTED:
    if f not in SMF: bad("FAIL", "strat", f"listed faction {f} not in descr_sm_factions")
    if f not in FBLOCK: bad("WARN", "strat", f"listed faction {f} has no faction block")
for f in SMF:
    if f not in FBLOCK: bad("INFO", "strat", f"sm_faction {f} has no strat block (dormant)")

SETTLE = []   # (faction, region, level, buildings)
CHARS = []    # dict
for f, body in FBLOCK.items():
    for m in re.finditer(r"^settlement[^\n]*\n\{(.*?)^\}", body, re.M | re.S):
        s = m.group(1)
        reg = re.search(r"^\s*region\s+(\S+)", s, re.M).group(1)
        lvl = re.search(r"^\s*level\s+(\S+)", s, re.M).group(1)
        fc = re.search(r"^\s*faction_creator\s+(\S+)", s, re.M)
        blds = re.findall(r"^\s*type\s+(\S+)\s+(\S+)", s, re.M)
        SETTLE.append((f, reg, lvl, blds, fc.group(1) if fc else None))
    cur = None
    for line in body.splitlines():
        l = line.strip()
        if l.startswith("character") and not l.startswith("character_record"):
            parts = [p.strip() for p in l[len("character"):].split(",")]
            ch = dict(faction=f, name=parts[0], kind=parts[1], raw=l, units=[])
            for p in parts[2:]:
                if p.startswith("age"): ch["age"] = int(p.split()[1])
                if p.startswith("x "): ch["x"] = int(p.split()[1])
                if p.startswith("y "): ch["y"] = int(p.split()[1])
                if p in ("male", "female"): ch["sex"] = p
            CHARS.append(ch); cur = ch
        elif l.startswith("unit") and cur is not None:
            u = re.match(r"unit\s+(.+?)\s+exp\b", l)
            if u: cur["units"].append(u.group(1).strip())
            else: bad("FAIL", "strat", f"{f}: bad unit line '{l}'")
        elif l.startswith("character_record"):
            parts = [p.strip() for p in l[len("character_record"):].split(",")]
            ch = dict(faction=f, name=parts[0], kind="record", raw=l, units=[])
            for p in parts[1:]:
                if p.startswith("age"): ch["age"] = int(p.split()[1])
                if p in ("male", "female"): ch["sex"] = p
            CHARS.append(ch)

regions_sec = strat.split(">>>> start of regions section")[-1] if ">>>> start of regions section" in strat_raw else ""
TOWERS = [tuple(map(int, m)) for m in re.findall(r"^watchtower\s+(\d+)\s+(\d+)", strat, re.M)]
FORTS = re.findall(r"^fort\s+(\d+)\s+(\d+)\s+(\S+)\s+culture\s+(\S+)", strat, re.M)
RES = re.findall(r"^resource\s+(\w+),\s*(\d+),\s*(\d+)", strat, re.M)

# ---------- descr_regions
dr = nocom(rd(os.path.join(BASE, "descr_regions.txt")))
lines = [l.strip() for l in dr.splitlines() if l.strip()]
REG = {}
for i, l in enumerate(lines):
    if not re.match(r"^\d+\s+\d+\s+\d+$", l): continue
    col = tuple(map(int, l.split()))
    if not (i + 4 < len(lines) and lines[i + 4].startswith("religions")):
        REG.setdefault(lines[i - 1], dict(settlement=None, color=col, res=[], rebel=None, creator=None)); continue
    rebel, creator, settl = lines[i - 1], lines[i - 2], lines[i - 3]
    k = i - 4
    if lines[k].startswith("legion"): k -= 1
    name = lines[k]
    rec = dict(settlement=settl, creator=creator, rebel=rebel, color=col,
               res=[r.strip() for r in lines[i + 1].split(",")], triumph=lines[i + 2], farm=lines[i + 3], rel=lines[i + 4])
    if name in REG: bad("WARN", "regions", f"descr_regions duplicate entry {name}")
    REG[name] = rec
rebels = set(re.findall(r"^rebel_type\s+(\S+)", rd(os.path.join(D, "descr_rebel_factions.txt")), re.M))
smres = set(re.findall(r"^type\s+(\S+)", rd(os.path.join(D, "descr_sm_resources.txt")), re.M))
edb = nocom(rd(os.path.join(D, "export_descr_buildings.txt")))
hidden = set(re.search(r"^hidden_resources\s+(.+)$", edb, re.M).group(1).split())
colors = collections.Counter(r["color"] for r in REG.values())
for c, n in colors.items():
    if n > 1: bad("FAIL", "regions", f"colour {c} used by {n} regions: {[k for k,v in REG.items() if v['color']==c]}")
for name, r in REG.items():
    if r.get("settlement") is None: continue
    if r["rebel"] not in rebels: bad("FAIL", "regions", f"{name}: rebel type {r['rebel']} not in descr_rebel_factions")
    if r["creator"] not in SMF: bad("FAIL", "regions", f"{name}: creator {r['creator']} not a faction")
    for t in r["res"]:
        if t and t != "none" and t not in hidden and t not in smres:
            bad("FAIL", "regions", f"{name}: resource tag {t} not in hidden_resources")
    if not r["rel"].startswith("religions"): bad("FAIL", "regions", f"{name}: religions line malformed")
    else:
        vals = re.findall(r"(\w+)\s+(\d+)", r["rel"])
        tot = sum(int(v) for _, v in vals)
        if tot != 100: bad("WARN", "regions", f"{name}: religions sum {tot}")

# ---------- map_regions.tga
img = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB"))
H, W, _ = img.shape
SEA = (41, 140, 233)
flat = img.reshape(-1, 3)
key = flat[:, 0].astype(np.int32) << 16 | flat[:, 1].astype(np.int32) << 8 | flat[:, 2]
cnt = collections.Counter(key.tolist())
col2reg = {(c[0] << 16 | c[1] << 8 | c[2]): n for n, r in REG.items() for c in [r["color"]]}
special = {0x000000, 0xFFFFFF}
for k, n in cnt.items():
    if k in special: continue
    if k not in col2reg: bad("FAIL", "map_regions", f"pixel colour {(k>>16, (k>>8)&255, k&255)} x{n} has no descr_regions entry")
land_regs = {n for n, r in REG.items() if r.get("settlement")}
present = {col2reg[k] for k in cnt if k in col2reg}
for n in land_regs:
    if n not in present: bad("WARN", "map_regions", f"descr_regions land entry {n} not painted on map (orphan)")
# settlement markers: black pixels, map to region via 4-neighbour
def tile(x, y):  # strat coords -> pixel
    return img[H - 1 - y, x]
blk = np.argwhere((img == 0).all(axis=2))
marker_reg = collections.defaultdict(list)
for r_, c_ in blk:
    regs = set()
    for dr_, dc_ in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        rr, cc = r_ + dr_, c_ + dc_
        if 0 <= rr < H and 0 <= cc < W:
            p = img[rr, cc]; k = int(p[0]) << 16 | int(p[1]) << 8 | int(p[2])
            if k in col2reg and col2reg[k] != "Sea" and tuple(p) != SEA: regs.add(col2reg[k])
    if len(regs) != 1: bad("FAIL", "map_regions", f"settlement marker at x{c_} y{H-1-r_} touches regions {sorted(regs)}")
    else: marker_reg[regs.pop()].append((c_, H - 1 - r_))
for n, ms in marker_reg.items():
    if len(ms) > 1: bad("FAIL", "map_regions", f"{n} has {len(ms)} settlement markers {ms}")
strat_regs = collections.Counter(s[1] for s in SETTLE)
for n, c in strat_regs.items():
    if c > 1: bad("FAIL", "strat", f"region {n} has {c} settlement blocks")
    if n not in REG: bad("FAIL", "strat", f"settlement region {n} not in descr_regions")
    elif n not in marker_reg: bad("FAIL", "strat", f"settlement region {n} has no marker on map_regions")
for n in marker_reg:
    if n not in strat_regs: bad("INFO", "strat", f"region {n} painted with marker but no settlement in strat")

def is_land(x, y):
    if not (0 <= x < W and 0 <= y < H): return None
    p = tuple(int(v) for v in tile(x, y)); return p != SEA and p != (255, 255, 255) or p == (0, 0, 0)
mk = {}
for n, ms in marker_reg.items():
    for m in ms: mk[m] = n

CULTS = set(i["culture"] for i in SMF_INFO.values())
# ---------- EDU / modeldb
edu = nocom(rd(os.path.join(D, "export_descr_unit.txt")))
EDU = {}
for b in re.split(r"^(?=type\s)", edu, flags=re.M)[1:]:
    t = re.match(r"type\s+(.+?)\s*$", b, re.M).group(1)
    own = re.search(r"^ownership\s+(.+)$", b, re.M)
    sold = re.search(r"^soldier\s+([^,\s]+)", b, re.M)
    offs = re.findall(r"^officer\s+(\S+)", b, re.M)
    dic = re.search(r"^dictionary\s+(\S+)", b, re.M)
    mounts = re.search(r"^mount\s+(.+)$", b, re.M)
    EDU[t.lower()] = dict(name=t, own=[o.strip() for o in own.group(1).split(",")] if own else [],
                          soldier=sold.group(1) if sold else None, officers=offs, dic=dic.group(1) if dic else None)
dupt = [t for t, c in collections.Counter(re.findall(r"^type\s+(.+?)\s*$", edu, re.M)).items() if c > 1]
if dupt: bad("FAIL", "EDU", f"duplicate EDU types {dupt[:20]}")
if len(EDU) > 500: bad("WARN", "EDU", f"{len(EDU)} unit types (engine limit 500 without M2EX; M2EX raises it)")
mdb_lines = rd(os.path.join(D, r"unit_models/battle_models.modeldb")).splitlines()
strings = []
for ln_ in mdb_lines:
    m_ = re.match(r"^\s*(\d+) (.*)$", ln_)
    if not m_: continue
    n_, rest = int(m_.group(1)), m_.group(2)
    if n_ and len(rest) >= n_ and re.search(r"[A-Za-z]", rest[:n_]) and (len(rest) == n_ or rest[n_] in " 	"):
        strings.append((0, rest[:n_]))
MODELS = {}
cur = None
for idx, (pos, st) in enumerate(strings):
    nx = strings[idx + 1][1] if idx + 1 < len(strings) else ""
    if nx.lower().endswith(".mesh") and not st.lower().endswith(".mesh"):
        cur = st.lower(); MODELS[cur] = set(); continue
    if cur and nx.lower().endswith(".texture") and not st.lower().endswith((".texture", ".mesh", ".tga", ".dds")):
        MODELS[cur].add(st.lower().strip())
for t, u in EDU.items():
    if u["soldier"] and u["soldier"].lower() not in MODELS: bad("FAIL", "EDU", f"{u['name']}: soldier model {u['soldier']} not in modeldb")
    for o in u["officers"]:
        if o.lower() not in MODELS: bad("FAIL", "EDU", f"{u['name']}: officer {o} not in modeldb")
    for f in u["own"]:
        if f not in SMF and f not in ("all", "slave") and f not in CULTS: bad("WARN", "EDU", f"{u['name']}: ownership {f} not a faction")
    if u["soldier"] and u["soldier"].lower() in MODELS:
        tex = MODELS[u["soldier"].lower()]
        for f in u["own"]:
            if f in SMF and f.lower() not in tex and "merc" not in tex and "slave" not in tex and f != "slave":
                bad("WARN", "EDU-tex", f"{u['name']}: owner {f} has no texture in model {u['soldier']}")
eu_text = rd(os.path.join(D, r"text\export_units.txt"))
eu_keys = set(k.lower() for k in re.findall(r"^\{([^}]+)\}", eu_text, re.M))
for t, u in EDU.items():
    if u["dic"] and u["dic"].lower() not in eu_keys: bad("FAIL", "EDU-text", f"{u['name']}: dictionary {u['dic']} has no export_units.txt entry")

# ---------- strat units / chars
for ch in CHARS:
    f = ch["faction"]
    for un in ch["units"]:
        u = EDU.get(un.lower())
        if not u: bad("FAIL", "strat-units", f"{f} {ch['name']}: unit '{un}' not in EDU")
        elif f not in u["own"] and "all" not in u["own"]:
            bad("WARN", "strat-units", f"{f} {ch['name']}: unit '{un}' not owned by {f}")
    if ch.get("age", 0) > 90: bad("FAIL", "strat-chars", f"{f} {ch['name']} age {ch['age']} > 90")
    if "x" in ch:
        land = is_land(ch["x"], ch["y"])
        if ch["kind"] != "admiral" and land is False: bad("FAIL", "strat-chars", f"{f} {ch['name']} ({ch['kind']}) at sea {ch['x']},{ch['y']}")
        if ch["kind"] == "admiral" and land:
            if (ch["x"], ch["y"]) not in mk: bad("WARN", "strat-chars", f"{f} admiral {ch['name']} on land {ch['x']},{ch['y']}")
        if land is None: bad("FAIL", "strat-chars", f"{f} {ch['name']} off map")
pos = collections.defaultdict(set)
for ch in CHARS:
    if "x" in ch: pos[(ch["x"], ch["y"])].add(ch["faction"])
for p, fs in pos.items():
    if len(fs) > 1: bad("FAIL", "strat-chars", f"tile {p} shared by factions {sorted(fs)}")
# character on another faction's settlement
setl_owner = {s[1]: s[0] for s in SETTLE}
for ch in CHARS:
    if "x" in ch and (ch["x"], ch["y"]) in mk:
        r = mk[(ch["x"], ch["y"])]
        o = setl_owner.get(r)
        if o and o != ch["faction"]: bad("FAIL", "strat-chars", f"{ch['faction']} {ch['name']} stands in {o}'s settlement {r}")
leaders = collections.Counter(ch["faction"] for ch in CHARS if ", leader" in ch["raw"] or ch["raw"].split(",")[2:3] == [" leader"])
for f in STRAT_F:
    if f == "slave": continue
    has_set = any(s[0] == f for s in SETTLE)
    has_char = any(c["faction"] == f and c["kind"] != "record" for c in CHARS)
    if not has_set and not has_char: bad("WARN", "strat", f"{f}: no settlement and no character (dies turn 1?)")
    nl = sum(1 for c in CHARS if c["faction"] == f and re.search(r",\s*leader\b", c["raw"]))
    if (has_set or has_char) and nl != 1 and SMF_INFO.get(f, {}).get("culture") is not None:
        bad("WARN", "strat", f"{f}: {nl} leaders")

# ---------- descr_names
dn = rd(os.path.join(D, "descr_names.txt"))
NAMES = {}
for b in re.split(r"^faction:\s*", nocom(dn), flags=re.M)[1:]:
    fid = b.split()[0]
    secs = {}
    cs = None
    for l in b.splitlines()[1:]:
        s = l.strip()
        if s in ("characters", "surnames", "women"): cs = s; secs[cs] = set(); continue
        if s and cs: secs[cs].add(s)
    NAMES[fid] = secs
for f in STRAT_F + [f for f in SMF if f not in STRAT_F]:
    if f not in NAMES: bad("FAIL" if f in FBLOCK else "WARN", "names", f"{f} missing in descr_names")
    else:
        for s in ("characters", "surnames", "women"):
            if not NAMES[f].get(s): bad("WARN", "names", f"{f} has empty {s} list")
names_txt = rd(os.path.join(D, r"text\names.txt"))
NAMEKEYS = set(re.findall(r"^\{([^}]+)\}", names_txt, re.M))
allnames = set()
for f, secs in NAMES.items():
    for s, v in secs.items(): allnames |= v
missing_nk = sorted(n for n in allnames if n not in NAMEKEYS)
if missing_nk: bad("WARN", "names", f"{len(missing_nk)} descr_names entries lack names.txt key, e.g. {missing_nk[:15]}")
for ch in CHARS:
    f = ch["faction"]
    if f not in NAMES or f == "slave": continue
    parts = ch["name"].split()
    first = parts[0]; sur = parts[1] if len(parts) > 1 else None
    pool = NAMES[f].get("women" if ch.get("sex") == "female" else "characters", set())
    if first not in pool: bad("FAIL", "names-strat", f"{f}: '{first}' ({ch.get('sex')}) not in descr_names {f}")
    if sur and sur not in NAMES[f].get("surnames", set()): bad("FAIL", "names-strat", f"{f}: surname '{sur}' not in descr_names {f}")
# relatives reference
for f, body in FBLOCK.items():
    recnames = set(c["name"] for c in CHARS if c["faction"] == f)
    for m in re.finditer(r"^relative\s+(.+)$", body, re.M):
        ppl = [p.strip() for p in m.group(1).split(",") if p.strip() and p.strip() != "end"]
        for p in ppl:
            if p not in recnames: bad("FAIL", "strat-family", f"{f}: relative line names '{p}' not defined")

# ---------- other faction files
win = nocom(rd(os.path.join(CAMP, "descr_win_conditions.txt")))
WIN = set(l.strip() for l in win.splitlines() if re.match(r"^[a-z_0-9]+\s*$", l))
for f in LISTED:
    if f not in WIN and f != "slave": bad("FAIL", "win", f"{f} missing in descr_win_conditions")
dc = nocom(rd(os.path.join(D, "descr_character.txt")))
types = re.split(r"^type\s+", dc, flags=re.M)[1:]
msd = nocom(rd(os.path.join(D, "descr_model_strat.txt")))
MS = set(re.findall(r"^type\s+(\S+)", msd, re.M))
for b in types:
    tname = b.splitlines()[0].strip()
    fs = re.findall(r"^faction\s+(\w+)", b, re.M)
    for f in fs:
        if f not in SMF: bad("WARN", "descr_character", f"{tname}: faction {f} not in sm_factions")
    for m in re.findall(r"^\s*strat_model\s+(\S+)", b, re.M):
        if m not in MS: bad("FAIL", "descr_character", f"{tname}: strat_model {m} not in descr_model_strat")
    for f in STRAT_F:
        if f not in fs and tname in ("named character", "general", "spy", "assassin", "diplomat", "admiral", "merchant", "princess", "priest", "heretic", "witch", "inquisitor"):
            if not (tname in ("heretic", "witch", "inquisitor", "priest") and f == "slave"):
                bad("FAIL" if tname in ("named character", "general", "admiral", "diplomat", "spy") else "WARN",
                    "descr_character", f"type '{tname}' has no entry for {f}")
ban = rd(os.path.join(D, "descr_banners_new.xml"))
BANF = set(re.findall(r'Faction="(\w+)"', ban))
for f in SMF:
    if f not in BANF: bad("WARN", "banners", f"{f} not in descr_banners_new.xml")
# text faction keys
for rel in (r"text\expanded.txt", r"text\english\expanded.txt"):
    t = rd(os.path.join(D, rel))
    keys = set(re.findall(r"^\{([^}]+)\}", t, re.M))
    for f in SMF:
        if f.upper() not in keys: bad("FAIL", "text", f"{rel}: no {{{f.upper()}}} key")
    if rel.endswith(r"text\expanded.txt"): K1 = keys
    else: K2 = keys
if K1 != K2:
    bad("WARN", "text", f"expanded mirrors differ in keys: only text\\ {len(K1-K2)} {sorted(K1-K2)[:8]}, only english\\ {len(K2-K1)} {sorted(K2-K1)[:8]}")
sbins = [f for f in os.listdir(os.path.join(D, "text")) if f.endswith(".strings.bin")]
if sbins: bad("INFO", "text", f"stale .strings.bin present: {sbins[:10]}")

# ---------- EDB
EDB_B = {}
for m in re.finditer(r"^building\s+(\S+)\s*\n\{(.*?)^\}", edb, re.M | re.S):
    name = m.group(1); body = m.group(2)
    lv = re.search(r"^\s*levels\s+(.+)$", body, re.M)
    EDB_B[name] = lv.group(1).split() if lv else []
    for u in re.findall(r'recruit_pool\s+"([^"]+)"', body):
        if u.lower() not in EDU: bad("FAIL", "EDB", f"{name}: recruit_pool unit '{u}' not in EDU")
    for fl in re.findall(r"factions\s*\{([^}]*)\}", body):
        for f in re.split(r"[,\s]+", fl.strip()):
            if f and f not in SMF and f not in ("all", "slave") and f not in set(i["culture"] for i in SMF_INFO.values()):
                bad("WARN", "EDB", f"{name}: factions{{}} entry '{f}' not a faction/culture")
    for hr in re.findall(r"hidden_resource\s+(\w+)", body):
        if hr not in hidden: bad("FAIL", "EDB", f"{name}: hidden_resource {hr} undeclared")
    for r in re.findall(r"\bresource\s+(\w+)", body):
        if r not in smres and r not in hidden: bad("WARN", "EDB", f"{name}: resource {r} not in descr_sm_resources")
if len(EDB_B) > 128: bad("WARN", "EDB", f"{len(EDB_B)} building trees (vanilla cap 128)")
for f, reg, lvl, blds, fc in SETTLE:
    if fc and fc not in SMF: bad("FAIL", "strat", f"{reg}: faction_creator {fc} unknown")
    for t, l in blds:
        if t not in EDB_B: bad("FAIL", "strat-bld", f"{reg}: building tree {t} not in EDB")
        elif l not in EDB_B[t]: bad("FAIL", "strat-bld", f"{reg}: level {t} {l} not in EDB")
for r_, x, y in RES:
    if r_ not in smres: bad("FAIL", "strat-res", f"resource {r_} at {x},{y} not in descr_sm_resources")
    x, y = int(x), int(y)
    if not is_land(x, y): bad("FAIL", "strat-res", f"resource {r_} at {x},{y} on sea/off-map")
    if (x, y) in mk: bad("FAIL", "strat-res", f"resource {r_} at {x},{y} on settlement")
tw = collections.Counter(TOWERS)
for p, c in tw.items():
    if c > 1: bad("WARN", "towers", f"duplicate watchtower {p}")
    if not is_land(*p): bad("FAIL", "towers", f"watchtower {p} on sea/off-map")
    if p in mk: bad("FAIL", "towers", f"watchtower {p} on settlement {mk[p]}")
rpos = set((int(x), int(y)) for _, x, y in RES)
for p in tw:
    if p in rpos: bad("WARN", "towers", f"watchtower {p} on a resource")
cpos = set((c["x"], c["y"]) for c in CHARS if "x" in c)
for x, y, plan, cul in FORTS:
    p = (int(x), int(y))
    if not is_land(*p): bad("FAIL", "forts", f"fort {p} on sea")
    if p in mk or p in tw: bad("FAIL", "forts", f"fort {p} collides with settlement/tower")
    if not os.path.isdir(os.path.join(D, "settlements")) : pass
for p in tw:
    if p in cpos: bad("WARN", "towers", f"watchtower {p} under a character")

# ---------- lookup / campaign_script
look = rd(os.path.join(CAMP, "descr_regions_and_settlement_name_lookup.txt"))
LK = set(l.strip() for l in nocom(look).splitlines() if l.strip())
for n, r in REG.items():
    if r.get("settlement") and n in present:
        if n not in LK: bad("FAIL", "lookup", f"region {n} not in name lookup")
        if r["settlement"] not in LK: bad("FAIL", "lookup", f"settlement {r['settlement']} not in name lookup")
rsn = rd(os.path.join(D, r"text\imperial_campaign_regions_and_settlement_names.txt"))
RSK = set(re.findall(r"^\{([^}]+)\}", rsn, re.M))
for n, r in REG.items():
    if r.get("settlement") and n in present:
        for k in (n, r["settlement"]):
            if k not in RSK: bad("FAIL", "lookup-text", f"{k} missing in imperial_campaign_regions_and_settlement_names.txt")
cs = nocom(rd(os.path.join(CAMP, "campaign_script.txt")))
setnames = set(r["settlement"] for r in REG.values() if r.get("settlement"))
for tok in sorted(set(re.findall(r"\b(\w+_Province)\b", cs))):
    if tok not in REG: bad("FAIL", "campaign_script", f"region token {tok} not in descr_regions")
    elif tok not in present: bad("WARN", "campaign_script", f"region {tok} not painted on map")
for m in re.finditer(r"\b(?:I_SettlementOwner|SettlementName|I_SettlementLevel|set_settlement|console_command\s+give_building|I_SettlementUnderSiege)\s*\(?\s*(\w+)", cs):
    if m.group(1) not in setnames and m.group(1) not in REG: bad("FAIL", "campaign_script", f"settlement token {m.group(1)} unknown")
for m in re.finditer(r"\b(?:I_LocalFaction|FactionType|I_IsFactionAIControlled|I_FactionLeaderAge|faction_emerge|I_NumberOfSettlements|I_FactionBesieging|set_faction_banner|I_CompareCounter)\s+(\w+)", cs):
    tok = m.group(1)
    if tok.islower() and tok not in SMF and not tok.startswith(("dlva", "no_")) and m.group(0).split()[0] != "I_CompareCounter":
        bad("FAIL", "campaign_script", f"faction token {tok} unknown ({m.group(0)})")
open_ = cs.count("monitor_event") + cs.count("monitor_conditions"); close = len(re.findall(r"^\s*end_monitor", cs, re.M))
if open_ != close: bad("FAIL", "campaign_script", f"monitor opens {open_} != end_monitor {close}")
ifs = len(re.findall(r"^\s*if\s", cs, re.M)); eifs = len(re.findall(r"^\s*end_if", cs, re.M))
if ifs != eifs: bad("FAIL", "campaign_script", f"if {ifs} != end_if {eifs}")

# ---------- squirrel modules
sdir = os.path.join(GAME, "script")
for root, _, fs in os.walk(sdir):
    for fn in fs:
        if not fn.endswith(".nut"): continue
        t = rd(os.path.join(root, fn))
        code = re.sub(r'"(?:\\.|[^"\\])*"', '""', t)
        code = re.sub(r"//[^\n]*|/\*.*?\*/", "", code, flags=re.S)
        for kw in ("base",):
            for m in re.finditer(r"(?<![\w.])%s(?!\w)" % kw, code):
                ln = code[:m.start()].count("\n") + 1
                ctx = code[max(0, m.start()-40):m.end()+10].replace("\n", " ")
                if not re.search(r"base\s*\.", code[m.start():m.end()+3]):
                    bad("FAIL", "squirrel", f"{fn}:{ln} reserved word `base` used: ...{ctx}...")
        if t.count("{") != t.count("}"): bad("WARN", "squirrel", f"{fn}: brace count {t.count('{')} vs {t.count('}')}")
main = rd(os.path.join(sdir, "main.nut"))

# ---------- report
print("LIVE HASHES"); [print(f"  {k}: {v}") for k, v in HASH.items()]
print(f"\nfactions: sm {len(SMF)}  max_factions {mfv}  strat blocks {len(FBLOCK)}  listed {len(LISTED)} (playable {len(LISTS.get('playable',[]))}, nonplayable {len(LISTS.get('nonplayable',[]))})")
print(f"settlements {len(SETTLE)}  descr_regions land {len(land_regs)} painted {len(present)} markers {len(marker_reg)}  chars {sum(1 for c in CHARS if c['kind']!='record')} records {sum(1 for c in CHARS if c['kind']=='record')}")
print(f"towers {len(TOWERS)}  forts {len(FORTS)}  resources {len(RES)}  EDU {len(EDU)}  modeldb models {len(MODELS)}  EDB trees {len(EDB_B)}  map {W}x{H}\n")
order = {"FAIL": 0, "WARN": 1, "INFO": 2}
for (sev, area), msgs in sorted(issues.items(), key=lambda kv: (order[kv[0][0]], kv[0][1])):
    print(f"== {sev} {area}: {len(msgs)}")
    for m in msgs[:25]: print("   ", m)
    if len(msgs) > 25: print(f"    ... +{len(msgs)-25} more")
