"""Build descr_win_conditions.txt for every faction from wincond-1180.txt on a live (or staged) data tree.
usage: python build_wincond.py OUTFILE DATADIR [OVERLAY_DATADIR]
  DATADIR = mod data dir (live). OVERLAY = a stage data dir whose files win over DATADIR (e.g. batch-2 stage).
Fails (exit 1) on any unknown region, faction or display name."""
import sys, os, re, csv, math, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT, D = sys.argv[1], sys.argv[2]; OV = sys.argv[3] if len(sys.argv) > 3 else None
def path(rel):
    if rel.startswith("text"+os.sep) and not os.path.exists(os.path.join(D, rel)): rel = os.path.join("text", "english", rel[5:])
    if OV and os.path.exists(os.path.join(OV, rel)): return os.path.join(OV, rel)
    return os.path.join(D, rel)
def rd(p):
    b = open(p, "rb").read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"): return b.decode("utf-16")
    try: return b.decode("utf-8-sig")
    except UnicodeDecodeError: return b.decode("latin-1")
def nocom(t): return "\n".join(l.split(";")[0] for l in t.splitlines())
CAMP = r"world\maps\campaign\imperial_campaign"
err = []
SMF = re.findall(r"^faction\s+(\w+)", nocom(rd(path("descr_sm_factions.txt"))), re.M)
strat = nocom(rd(path(CAMP + r"\descr_strat.txt")))
LISTS = {n: b.split() for n, b in re.findall(r"^(playable|unlockable|nonplayable)\s*\n(.*?)^end", strat, re.M | re.S)}
ONMAP = set(sum(LISTS.values(), []))
parts = re.split(r"^(faction\s+\w+.*)$", strat, flags=re.M)
OWN = collections.OrderedDict(); LVL = {}
for i in range(1, len(parts), 2):
    fid = parts[i].split()[1].rstrip(",")
    OWN[fid] = []
    for m in re.finditer(r"^settlement[^\n]*\n\{(.*?)^\}", parts[i + 1], re.M | re.S):
        r = re.search(r"^\s*region\s+(\S+)", m.group(1), re.M).group(1)
        OWN[fid].append(r); LVL[r] = re.search(r"^\s*level\s+(\S+)", m.group(1), re.M).group(1)
OWNER = {r: f for f, rs in OWN.items() for r in rs}
ALIVE = {f for f, rs in OWN.items() if rs and f != "slave"}   # on map with land at start
txt = rd(path(r"text\imperial_campaign_regions_and_settlement_names.txt"))
RNAME = dict(re.findall(r"^\{([^}]+)\}\s*(.*?)\s*$", txt, re.M))
POS = {}
for r in csv.DictReader(open(os.path.join(ROOT, "settlements-live.csv"), encoding="utf-8")):
    POS[r["region"]] = (float(r["lon"]), float(r["lat"]))
LAND = set(POS)
def dist(a, b):
    (x1, y1), (x2, y2) = POS[a], POS[b]
    return math.hypot((x1 - x2) * math.cos(math.radians((y1 + y2) / 2)), y1 - y2)
def nearest(lon, lat):
    return min(LAND, key=lambda r: math.hypot((POS[r][0] - lon) * math.cos(math.radians(lat)), POS[r][1] - lat))
# registry tiers for slots not in the table
REGT = {}
regf = os.path.join(ROOT, "..", "claude-faction-placement-20261203", "gazetteer", "new-factions-1180.txt")
for l in open(regf, encoding="utf-8"):
    if l.startswith("#") or "|" not in l: continue
    f = l.split("|"); REGT[f[0].strip()] = {"Major": "major", "Strong Minor": "strong", "Minor": "minor", "Minor3": "minor"}.get(f[2].strip(), "minor")
AMERICAS_COMM = re.compile(r"_(communities|chiefdoms)$")
TABLE = {}
for l in open(os.path.join(ROOT, "wincond-1180.txt"), encoding="utf-8"):
    l = l.strip()
    if not l or l.startswith("#"): continue
    f = [x.strip() for x in l.split("|")] + [""] * 6
    TABLE[f[0]] = dict(tier=f[1], sh=f[2], lh=f[3], so=f[4], lo=f[5])
NUM = dict(great=(60, 140, 4, 10, 2), major=(40, 90, 3, 8, 2), strong=(25, 50, 2, 6, 1), minor=(15, 30, 2, 5, 1),
           am_comm=(12, 25, 2, 4, 1), am_state=(25, 50, 3, 5, 1))
def toks(s, fid):
    out = []
    s = re.sub(r"@(-?[\d.]+),(-?[\d.]+)", lambda m: nearest(float(m.group(1)), float(m.group(2))), s)
    for t in [x.strip() for x in s.split(",") if x.strip()]:
        if t not in LAND: err.append(f"{fid}: region {t} not on map")
        elif RNAME.get(t, "") == "": err.append(f"{fid}: region {t} has no display name")
        elif t not in out: out.append(t)
    return out
def capitals():
    return {f: rs[0] for f, rs in OWN.items() if rs and f != "slave"}
CAP = capitals()
RANGE = 12.0   # degrees; rivals further than this are not auto targets
# starting vassals (vassals/vassals-1180.txt): a vassal never gets its master or a fellow vassal as an auto target
MASTER = {}
_vt = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vassals", "vassals-1180.txt")
if os.path.exists(_vt):
    for _l in open(_vt, encoding="utf-8"):
        if _l.strip() and not _l.startswith("#"): _k, _v, _m, *_ = _l.split("|"); MASTER[_v] = _m
def friendly(a, b):
    return MASTER.get(a) == b or (a in MASTER and MASTER.get(a) == MASTER.get(b))
blocks = []; report = []
for fid in SMF:
    if fid == "slave": continue
    row = TABLE.get(fid, {})
    tier = row.get("tier") or REGT.get(fid) or ("am_comm" if AMERICAS_COMM.search(fid) else "minor")
    if tier not in NUM: err.append(f"{fid}: bad tier {tier}"); continue
    ts, tl, nsh, nlh, nlo = NUM[tier]
    own = OWN.get(fid, [])
    start = len(own)
    rank = {"huge_city": 0, "large_city": 1, "city": 2, "large_town": 3, "town": 4, "village": 5}
    core = own[:1] + sorted(own[1:], key=lambda r: (rank.get(LVL.get(r), 9), dist(r, own[0])))
    sh = toks(row["sh"], fid) if row.get("sh") else core[:nsh]
    if row.get("lh"): lh = toks(row["lh"], fid)
    else:
        lh = list(sh) + [r for r in core if r not in sh][:max(0, nlh // 2 - len(sh))]
        if own:
            # nearby rival capitals first (within RANGE degrees), then the nearest non-village land not yet ours
            FRIENDLAND = {r for f, rs in OWN.items() if f != fid and friendly(fid, f) for r in rs}
            rivals = [f for f in sorted((f for f in CAP if f != fid and not friendly(fid, f)), key=lambda f: dist(CAP[f], own[0])) if dist(CAP[f], own[0]) <= RANGE]
            for f in rivals[:max(1, nlh // 3)]:
                if len(lh) < nlh and CAP[f] not in lh: lh.append(CAP[f])
            near = sorted((r for r in LAND if r not in own and r not in lh and r not in FRIENDLAND), key=lambda r: (dist(r, own[0]) * (1.0 if LVL.get(r, "village") != "village" else 1.6)))
            for r in near:
                if len(lh) >= nlh: break
                lh.append(r)
    if not sh and not own: err.append(f"{fid}: dormant with no hold regions in table")
    def outl(s, auto_n):
        if s == "-": L = []
        elif s: L = [x.strip() for x in s.split(",") if x.strip()]
        elif auto_n and own:
            L = [f for f in sorted((f for f in CAP if f != fid and not friendly(fid, f)), key=lambda f: dist(CAP[f], own[0])) if dist(CAP[f], own[0]) <= RANGE][:auto_n]
        else: L = []
        for x in L:
            if x not in SMF: err.append(f"{fid}: outlive {x} not a faction")
        return [x for x in L if x in ALIVE and not friendly(fid, x)]   # on the map with land at start; never a vassal's master or fellow vassal
    so = outl(row.get("so", ""), 0)
    lo = outl(row.get("lo", ""), 1)
    s_take = max(ts, start + 10); l_take = max(tl, 3 * start, s_take + 10)
    b = [fid, "hold_regions " + " ".join(lh), f"take_regions {l_take}"]
    if lo: b.append("outlive " + " ".join(lo))
    b += ["short_campaign hold_regions " + " ".join(sh), f"take_regions {s_take}"]
    if so: b.append("outlive " + " ".join(so))
    blocks.append("\r\n".join(b))
    report.append(f"{fid}|{tier}|{start}|S {s_take}: {', '.join(RNAME[r] for r in sh)}" + (f"; outlive {', '.join(so)}" if so else "") +
                  f"|L {l_take}: {', '.join(RNAME[r] for r in lh)}" + (f"; outlive {', '.join(lo)}" if lo else ""))
for f in TABLE:
    if f not in SMF: print(f"note: table row {f} not in this tree's sm_factions (skipped)")
if err:
    print("\n".join("ERROR " + e for e in err)); sys.exit(1)
open(OUT, "wb").write(("\r\n\r\n".join(blocks) + "\r\n").encode("ascii"))
open(OUT + ".report.txt", "w", encoding="utf-8").write("\n".join(report) + "\n")
print(f"wrote {OUT}: {len(blocks)} factions")
