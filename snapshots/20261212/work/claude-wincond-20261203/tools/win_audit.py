"""Read-only audit of descr_win_conditions against live strat/regions/text.
usage: python win_audit.py [MODROOT] [WINFILE] > report"""
import re, sys, os, collections, json, hashlib
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
MOD = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "-" else os.path.join(GAME, r"mods\Deus_Lo_Vult_Ascendance_Beta_1180")
D = os.path.join(MOD, "data"); CAMP = os.path.join(D, r"world\maps\campaign\imperial_campaign")
WINF = sys.argv[2] if len(sys.argv) > 2 else os.path.join(CAMP, "descr_win_conditions.txt")
def rd(p):
    b = open(p, "rb").read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"): return b.decode("utf-16")
    try: return b.decode("utf-8-sig")
    except UnicodeDecodeError: return b.decode("latin-1")
def nocom(t): return "\n".join(l.split(";")[0] for l in t.splitlines())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()[:8]

smf = nocom(rd(os.path.join(D, "descr_sm_factions.txt")))
SMF = re.findall(r"^faction\s+(\w+)", smf, re.M)
CULT = {}; REL = {}
for b in re.split(r"^faction\s+", smf, flags=re.M)[1:]:
    fid = b.split()[0]
    m = re.search(r"^\s*culture\s+(\S+)", b, re.M); CULT[fid] = m.group(1) if m else "?"
    m = re.search(r"^\s*religion\s+(\S+)", b, re.M); REL[fid] = m.group(1) if m else "?"
strat = nocom(rd(os.path.join(CAMP, "descr_strat.txt")))
LISTS = {n: b.split() for n, b in re.findall(r"^(playable|unlockable|nonplayable)\s*\n(.*?)^end", strat, re.M | re.S)}
STATUS = {f: n for n, fs in LISTS.items() for f in fs}
parts = re.split(r"^(faction\s+\w+.*)$", strat, flags=re.M)
OWN = collections.defaultdict(list); OWNER = {}
for i in range(1, len(parts), 2):
    fid = parts[i].split()[1].rstrip(",")
    for m in re.finditer(r"^settlement[^\n]*\n\{(.*?)^\}", parts[i + 1], re.M | re.S):
        r = re.search(r"^\s*region\s+(\S+)", m.group(1), re.M).group(1)
        OWN[fid].append(r); OWNER[r] = fid
dr = nocom(rd(os.path.join(D, r"world\maps\base\descr_regions.txt")))
lines = [l.strip() for l in dr.splitlines() if l.strip()]
REG = {}
for i, l in enumerate(lines):
    if re.match(r"^\d+\s+\d+\s+\d+$", l) and i + 4 < len(lines) and lines[i + 4].startswith("religions"):
        k = i - 4
        if lines[k].startswith("legion"): k -= 1
        REG[lines[k]] = dict(settlement=lines[i - 3], rel=lines[i + 4])
NREG = len(REG)
txt = rd(os.path.join(D, r"text\imperial_campaign_regions_and_settlement_names.txt"))
RNAME = dict(re.findall(r"^\{([^}]+)\}\s*(.*?)\s*$", txt, re.M))
ex = rd(os.path.join(D, r"text\expanded.txt"))
FNAME = dict(re.findall(r"^\{([^}]+)\}\s*(.*?)\s*$", ex, re.M))
def fname(f): return FNAME.get(f.upper(), "??")
def rname(r): return RNAME.get(r, "??")

# parse win conditions
win = nocom(rd(WINF))
WIN = collections.OrderedDict(); cur = None; probs = []
for ln, raw in enumerate(win.splitlines(), 1):
    l = raw.strip()
    if not l: continue
    toks = l.split()
    if len(toks) == 1 and re.match(r"^[a-z_0-9]+$", toks[0]) and toks[0] not in ("short_campaign",):
        cur = toks[0]
        if cur in WIN: probs.append(f"FAIL dup block {cur} line {ln}")
        WIN[cur] = dict(long=collections.defaultdict(list), short=collections.defaultdict(list)); continue
    if cur is None: probs.append(f"FAIL line {ln} before any faction: {l}"); continue
    mode = "long"
    if toks[0] == "short_campaign": mode = "short"; toks = toks[1:]
    elif WIN[cur]["short"]: mode = "short"   # lines after short_campaign belong to short
    kw, args = toks[0], toks[1:]
    if kw not in ("hold_regions", "take_regions", "outlive"): probs.append(f"FAIL {cur} line {ln}: unknown keyword {kw}")
    WIN[cur][mode][kw] += args

rows = []
for f in SMF:
    if f == "slave": continue
    st = STATUS.get(f, "dormant/none")
    w = WIN.get(f)
    row = dict(faction=f, name=fname(f), status=st, culture=CULT.get(f,"?"), religion=REL.get(f,"?"), start=len(OWN.get(f, [])), issues=[])
    if not w:
        row["issues"].append("NO WIN CONDITIONS" + (" (listed!)" if f in STATUS else ""))
    else:
        for mode in ("long", "short"):
            c = w[mode]
            for r in c["hold_regions"]:
                if r not in REG: row["issues"].append(f"{mode}: hold region {r} DOES NOT EXIST")
                else:
                    o = OWNER.get(r, "none")
                    if o != f: row["issues"].append(f"{mode}: hold {r} ({rname(r)}) owned at start by {o}")
            for t in c["outlive"]:
                if t not in SMF: row["issues"].append(f"{mode}: outlive {t} not a faction")
                elif t not in STATUS: row["issues"].append(f"{mode}: outlive {t} not on map (dormant)")
            tr = c["take_regions"]
            if not tr: row["issues"].append(f"{mode}: no take_regions")
            else:
                n = int(tr[0])
                if n > NREG: row["issues"].append(f"{mode}: take_regions {n} > {NREG} regions")
                if n <= row["start"]: row["issues"].append(f"{mode}: take_regions {n} <= starting {row['start']} (instant/near-instant win)")
            row[mode] = {k: v for k, v in c.items()}
    rows.append(row)
for f in WIN:
    if f not in SMF: probs.append(f"FAIL win block {f} not in descr_sm_factions")
print(f"win file {WINF} sha {sha(WINF)}; strat {sha(os.path.join(CAMP,'descr_strat.txt'))}; regions {NREG}; factions {len(SMF)}; win blocks {len(WIN)}")
for p in probs: print(p)
for r in rows:
    if r["issues"]:
        print(f"{r['faction']} [{r['name']}] {r['status']} start={r['start']}: " + "; ".join(r["issues"]))
json.dump(dict(rows=rows, regions_total=NREG, own={k: v for k, v in OWN.items()}, rname={r: rname(r) for r in REG}), open(os.path.join(os.path.dirname(__file__), "..", "audit.json"), "w"), indent=1)
