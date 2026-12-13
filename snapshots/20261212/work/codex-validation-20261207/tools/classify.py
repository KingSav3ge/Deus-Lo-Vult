"""Classify every file in the DLVA mod changed or added since 2026-12-05 21:00Z (read-only).
Writes ../FILES.csv and ../GROUPS.json. Never writes to the install."""
import os, re, csv, json, hashlib, collections, datetime, struct
G = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
MOD = os.path.join(G, "mods", "Deus_Lo_Vult_Ascendance_Beta_1180")
MD, BD = os.path.join(MOD, "data"), os.path.join(G, "data")
W = r"C:\Users\ian_c\Documents\DLVA\work"
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUT = datetime.datetime(2026, 12, 5, 21, tzinfo=datetime.timezone.utc).timestamp()

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()
def rd(p):
    b = open(p, "rb").read()
    if b[:2] == b"\xff\xfe": return b[2:].decode("utf-16-le", "replace")
    if b[:3] == b"\xef\xbb\xbf": b = b[3:]
    try: return b.decode("utf-8")
    except UnicodeDecodeError: return b.decode("cp1252", "replace")
def nocom(t): return "\n".join(l.split(";")[0] for l in t.splitlines())
norm = lambda p: p.replace("\\", "/").lower()

# ---- changed files (live scan, excluding backup/rollback folders)
changed = {}
for dp, dn, fn in os.walk(MOD):
    dn[:] = [d for d in dn if not re.search(r"backup|rollback", d, re.I)]
    for f in fn:
        p = os.path.join(dp, f); st = os.stat(p)
        if st.st_mtime > CUT:
            changed[norm(os.path.relpath(p, MOD))] = (p, st.st_size, st.st_mtime)

# ---- attribution from Codex receipts
attr, before = {}, {}
def mark(rel, who, b=None):
    k = norm(rel if rel.lower().startswith(("data/", "data\\", "saves", "preferences")) else "data/" + rel)
    attr.setdefault(k, who)
    if b is not None: before[k] = b
for f in ("codex-dependency-closure-20261207/INSTALLED-FILES.jsonl", "codex-dependency-closure-20261207/compressed-companions/INSTALLED-FILES.jsonl"):
    for l in open(os.path.join(W, f), encoding="utf-8"):
        j = json.loads(l); mark(j["path"], "closure:" + j["donor"], None)
art = json.load(open(os.path.join(W, "codex-art-text-install-20261206/ART-INSTALL-RECEIPT.json"), encoding="utf-8-sig"))
for x in art["files"]: mark(x["path"], "art-pass", x.get("before"))
for r in ("COMMUNITY-INSTALL-RECEIPT.json", "COMMUNITY-WAVE2-INSTALL-RECEIPT.json"):
    j = json.load(open(os.path.join(W, "codex-faction-expansion-1180-20261206", r), encoding="utf-8-sig"))
    for k, v in j.get("installed_file_digests", {}).items(): mark(k, "community-factions", v.get("before"))
TEXTPASS = {"data/text/english/campaign_descriptions.txt", "data/text/english/expanded.txt", "data/text/english/export_buildings.txt", "data/text/english/export_units.txt"}
for k in TEXTPASS: attr.setdefault(k, "text-pass")
for k in ("data/world/maps/campaign/imperial_campaign/descr_strat.txt", "data/export_descr_buildings.txt", "data/export_descr_unit.txt", "data/descr_campaign_ai_db_ex.xml"):
    attr.setdefault(k, "codex-data-passes")
NONCODEX = {"data/descr_caps_ex.txt": "claude faction-placement 12-05 21:03",
            "data/descr_campaign_db.xml": "campaign editor 12-05 21:44", "data/campaigneditor_upkeep.json": "campaign editor 12-05 21:45",
            "data/menu/mtw2.lnt": "Claude picker fix 12-07 21:43 (editor 12-06 before)",
            "data/world/maps/campaign/imperial_campaign/unlocked.txt": "campaign editor/game 12-06 16:56",
            "data/menu/ce_ui/_m2_single_player2.tga": "campaign editor 12-06"}

# ---- base-game (fallback) index: case-insensitive rel path -> abs path
base = {}
for dp, dn, fn in os.walk(BD):
    for f in fn:
        p = os.path.join(dp, f); base[norm("data/" + os.path.relpath(p, BD))] = p

# ---- DLVA reference corpus
edu = rd(os.path.join(MD, "export_descr_unit.txt"))
dicts, owners = {}, {}
cur = None
for l in nocom(edu).splitlines():
    s = l.strip()
    m = re.match(r"type\s+(.+)", s)
    if m: cur = m.group(1).strip()
    m = re.match(r"dictionary\s+(\S+)", s)
    if m and cur: dicts[m.group(1).lower()] = cur
    m = re.match(r"ownership\s+(.+)", s)
    if m and cur: owners[cur] = {x.strip().lower() for x in m.group(1).split(",")}
sm = nocom(rd(os.path.join(MD, "descr_sm_factions.txt")))
factions = {f.lower() for f in re.findall(r"^faction\s+(\w+)", sm, re.M)}
cultures = {c.lower() for c in re.findall(r"^culture\s+(\w+)", sm, re.M)}
edb = nocom(rd(os.path.join(MD, "export_descr_buildings.txt")))
levels = set()
for m in re.finditer(r"^\s*levels\s+(.+)$", edb, re.M): levels |= {x.lower() for x in m.group(1).split()}
corpus_files = [os.path.join(MD, f) for f in os.listdir(MD) if f.lower().endswith((".txt", ".xml", ".json"))]
corpus_files += [os.path.join(MD, "unit_models", "battle_models.modeldb")]
for sub in ("ui", "menu", "world/maps/campaign/imperial_campaign", "world/maps/base", "sounds"):
    d = os.path.join(MD, sub)
    if os.path.isdir(d):
        for f in os.listdir(d):
            if f.lower().endswith((".txt", ".xml", ".lnt")): corpus_files.append(os.path.join(d, f))
for dp, dn, fn in os.walk(os.path.join(G, "script")):
    for f in fn:
        if f.endswith(".nut"): corpus_files.append(os.path.join(dp, f))
corpus = "\n".join(rd(p).lower().replace("\\", "/") for p in corpus_files if os.path.isfile(p))
corpus_names = set(re.findall(r"[\w#\-\.]+\.(?:cas|mesh|texture|tga|dds|spr|bik|wav|mp3|anim)", corpus))

def referenced(rel):
    r = rel[5:] if rel.startswith("data/") else rel
    name = r.rsplit("/", 1)[-1]
    parts = r.split("/")
    if r in corpus or name in corpus_names: return True, "explicit"
    if parts[0] == "unit_sprites":
        m = re.match(r"(\w+?)_(.+?)_sprite(?:_[a-z0-9]+)?\.spr$|(\w+?)_(.+?)_sprite\.(?:tga|texture)$", name)
        for f in sorted(factions, key=len, reverse=True):
            if name.startswith(f + "_"):
                d = re.sub(r"_sprite.*$", "", name[len(f) + 1:])
                if d in dicts: return (f in owners.get(dicts[d], set()) or f == "slave"), "sprite:" + ("owned" if f in owners.get(dicts[d], set()) else "not-owned")
                return False, "sprite:unknown-dictionary"
        return False, "sprite:unknown-faction"
    if parts[:2] in (["ui", "units"], ["ui", "unit_info"]) and len(parts) == 4:
        d = parts[3].lstrip("#").rsplit(".", 1)[0].replace("_info", "").lower()
        return (parts[2] in factions or parts[2] in ("merc", "mercs")) and d in dicts, "unitcard"
    if parts[0] == "ui" and len(parts) >= 4 and parts[2] in ("buildings", "construction"):
        n = name.lstrip("#").rsplit(".", 1)[0]
        n = re.sub(r"^" + parts[1] + "_", "", n.lower()); n = re.sub(r"_constructed$", "", n)
        return n in levels, "building-icon"
    if "symbols" in parts:
        n = re.sub(r"^symbol\d+_|(_grey|_roll|_select)?\.tga$", "", name)
        return n in factions, "faction-symbol"
    return False, "no-reference-found"

def tga_ok(p):
    try:
        b = open(p, "rb").read(18)
        idl, cmt, it = b[0], b[1], b[2]
        w, h, bpp = struct.unpack("<HHB", b[12:17])
        return it in (1, 2, 3, 9, 10, 11) and 0 < w <= 8192 and 0 < h <= 8192 and bpp in (8, 15, 16, 24, 32)
    except Exception: return False

rows = []
for k, (p, size, mt) in sorted(changed.items()):
    who = NONCODEX.get(k) or attr.get(k) or ("game/user" if k.startswith(("saves/", "preferences/")) else "UNATTRIBUTED")
    bp = base.get(k)
    same = bool(bp) and os.path.getsize(bp) == size and sha(bp) == sha(p)
    ref, how = referenced(k) if k.startswith("data/") else (None, "")
    ext = k.rsplit(".", 1)[-1]
    fmt = tga_ok(p) if ext == "tga" else None
    pre = before.get(k)
    rows.append(dict(path=k, bytes=size, mtime=datetime.datetime.utcfromtimestamp(mt).strftime("%m-%dT%H:%M"),
                     who=who, base_identical=same, base_exists=bool(bp), overwrote_dlva=bool(pre),
                     referenced=ref, ref_how=how, tga_ok=fmt))
with open(os.path.join(OUT, "FILES.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def group(k):
    p = k.split("/")
    if p[0] != "data": return p[0]
    if p[1] in ("ui",) and len(p) > 3: return "/".join(p[:3]) if p[2] in ("units", "unit_info") else "data/ui/<culture>/" + p[3] if len(p) > 4 else "/".join(p[:3])
    if p[1] in ("unit_models",) and len(p) > 3: return "/".join(p[:3])
    if len(p) > 3: return "/".join(p[:3])
    return "/".join(p[:2]) if len(p) > 2 else "data/<root files>"
G2 = collections.OrderedDict()
for r in rows:
    g = (group(r["path"]), r["who"].split(" ")[0])
    x = G2.setdefault("|".join(g), dict(files=0, bytes=0, base_identical=0, base_identical_bytes=0, overwrote_dlva=0, referenced=0, unreferenced=0, bad_tga=0, examples=[]))
    x["files"] += 1; x["bytes"] += r["bytes"]
    if r["base_identical"]: x["base_identical"] += 1; x["base_identical_bytes"] += r["bytes"]
    if r["overwrote_dlva"]: x["overwrote_dlva"] += 1
    if r["referenced"] is True: x["referenced"] += 1
    elif r["referenced"] is False: x["unreferenced"] += 1
    if r["tga_ok"] is False: x["bad_tga"] += 1
    if len(x["examples"]) < 3: x["examples"].append(r["path"])
json.dump(G2, open(os.path.join(OUT, "GROUPS.json"), "w"), indent=1)
tot = collections.Counter()
for r in rows:
    tot["files"] += 1; tot["bytes"] += r["bytes"]
    if r["base_identical"]: tot["base_identical"] += 1; tot["bi_bytes"] += r["bytes"]
print(dict(tot), "unattributed:", sum(1 for r in rows if r["who"] == "UNATTRIBUTED"))
