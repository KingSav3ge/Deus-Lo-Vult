"""Read-only analysis of live DLVA inputs for AI personalities v7-4 (steps 4-5)."""
import json, re, sys, collections
from pathlib import Path

G = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War")
M = G / "mods" / "Deus_Lo_Vult_Ascendance_Beta_1180"
C = M / "data/world/maps/campaign/imperial_campaign"
SRC = Path(__file__).parent / "src" / "Ascendance_AI" / "design-1180-v7"

def rd(p):
    return p.read_text(encoding="utf-8", errors="replace")

# --- descr_strat factions
strat = rd(C / "descr_strat.txt").splitlines()
facs = []  # dict(name, econ, mil, label, first_region, line)
cur = None
for i, ln in enumerate(strat, 1):
    s = ln.split(";")[0].strip()
    m = re.match(r"^faction\s+([\w-]+)\s*,\s*(\w+)\s+(\w+)", s)
    if m:
        cur = dict(name=m.group(1), econ=m.group(2), mil=m.group(3), label=None, region=None, line=i)
        facs.append(cur); continue
    if re.match(r"^faction\s+\w+\s*$", s):
        cur = dict(name=s.split()[1], econ=None, mil=None, label=None, region=None, line=i)
        facs.append(cur); continue
    if cur is None: continue
    m = re.match(r"^ai_label\s+(\S+)", s)
    if m and cur["label"] is None: cur["label"] = m.group(1)
    m = re.match(r"^region\s+(\S+)", s)
    if m and cur["region"] is None: cur["region"] = m.group(1)

# --- AI db labels
db = rd(M / "data/descr_campaign_ai_db_ex.xml")
db_labels = set(re.findall(r'<faction_ai_label\s+name="([^"]+)"', db))

# --- sm_factions culture/religion
sm = rd(M / "data/descr_sm_factions.txt").splitlines()
smf = {}; cf = None
for ln in sm:
    s = ln.split(";")[0].strip()
    m = re.match(r"^faction\s+([\w-]+)", s)
    if m: cf = m.group(1); smf[cf] = {}; continue
    m = re.match(r"^(culture|religion)\s+(\S+)", s)
    if m and cf: smf[cf][m.group(1)] = m.group(2)

# --- nut DATA
nut = rd(G / "script/modules/dlva_ai_reigns.nut").splitlines()
start = next(i for i, l in enumerate(nut) if l.startswith("local DATA = {"))
end = next(i for i in range(start, len(nut)) if nut[i] == "}")
data = json.loads("{" + "\n".join(nut[start + 1:end + 1]))
dfac = data.get("factions", {})

out = []
P = out.append
P(f"## Step 4 - descr_strat coverage (live 781833e0)\n")
P(f"(a) faction blocks: {len(facs)}  (AI db labels: {len(db_labels)}; nut DATA factions: {len(dfac)})\n")
P("| # | faction | econ | mil | ai_label | label in db |\n|---|---|---|---|---|---|")
for n, f in enumerate(facs, 1):
    P(f"| {n} | {f['name']} | {f['econ']} | {f['mil']} | {f['label']} | {'yes' if f['label'] in db_labels else 'NO'} |")
bad = [f for f in facs if not f["label"] or f["label"] not in db_labels]
P(f"\n(b) missing/unknown ai_label: {len(bad)}")
for f in bad: P(f"- {f['name']}: {f['label']}")
byname = {f["name"]: f for f in facs}

w2 = json.loads(rd(SRC / "design-wave2.json"))
w2 = {k: v for k, v in w2.items() if not k.startswith("_")}
P(f"\n(c) wave-2 design: {len(w2)} realms")
ok = 0; c_bad = []
for k, v in w2.items():
    f = byname.get(k)
    want = f"asc_type_{v['type']}"
    if f is None: c_bad.append(f"- {k}: NOT IN descr_strat (want {want})")
    elif f["label"] != want: c_bad.append(f"- {k}: live {f['label']} != {want}")
    else: ok += 1
P(f"match asc_type_<type>: {ok}/{len(w2)}")
out.extend(c_bad)

wk = json.loads(rd(SRC / "design-wake.json"))
wk = {k: v for k, v in wk.items() if not k.startswith("_")}
P(f"\n(d) waking factions ({len(wk)}): design native_ai vs live header")
for k, v in wk.items():
    cands = [f for f in facs if f["label"] == f"asc_{k}"] or ([byname[k]] if k in byname else [])
    if not cands: P(f"- {k}: no descr_strat faction with asc_{k}"); continue
    for f in cands:
        live = f"{f['econ']} {f['mil']}"
        P(f"- {k} -> {f['name']} ({f['label']}): design '{v.get('native_ai')}' live '{live}' {'OK' if live == v.get('native_ai') else 'MISMATCH'}")

miss = [f for f in facs if f["name"] not in dfac and f["name"] != "slave"]
P(f"\n(e) descr_strat factions NOT in nut DATA.factions: {len(miss)}")
P("| faction | culture | religion | capital region | header | ai_label |\n|---|---|---|---|---|---|")
for f in miss:
    s = smf.get(f["name"], {})
    P(f"| {f['name']} | {s.get('culture')} | {s.get('religion')} | {f['region']} | {f['econ']} {f['mil']} | {f['label']} |")
extra = sorted(set(dfac) - set(byname))
P(f"\nnut DATA factions not in descr_strat: {len(extra)}: {', '.join(extra)}")

# --- Step 5 faiths
rel_txt = rd(M / "data/descr_religions.txt")
rels = re.findall(r"^religion\s+(\w+)", rel_txt, re.M)
P(f"\n## Step 5 - faiths\n\nreligions defined in descr_religions.txt ({len(rels)}): {', '.join(rels)}")
used = collections.Counter(smf.get(f["name"], {}).get("religion") for f in facs)
P(f"religions used by descr_strat factions (via descr_sm_factions): " + ", ".join(f"{k} {v}" for k, v in used.most_common()))
strat_rel = collections.Counter(re.findall(r"^\s*religions\s*\{([^}]*)\}", rd(C / "descr_strat.txt"), re.M))
# religion names found anywhere in DATA
names = set(rels) | {"catholic", "orthodox", "islam", "pagan", "heretic", "shia", "sunni", "judaism", "jewish"}
hits = collections.defaultdict(set)
def walk(o, path):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in names: hits[k].add(path + "." + k + " (key)")
            walk(v, path + "." + k)
    elif isinstance(o, list):
        for v in o: walk(v, path + "[]")
    elif isinstance(o, str) and o in names:
        hits[o].add(path)
walk(data, "DATA")
def norm(p): return re.sub(r"DATA\.factions\.[^.\[]+", "DATA.factions.<f>", p)
P("\nreligion strings in nut DATA:")
for r in sorted(hits):
    paths = sorted({norm(p) for p in hits[r]})
    P(f"- {r}: {len(hits[r])} places; fields: {'; '.join(paths[:8])}{' ...' if len(paths) > 8 else ''}")
unknown = [r for r in rels if r not in hits]
P(f"\nlive faiths the DATA table never names: {', '.join(unknown) or 'none'}")
unknown_used = [r for r in used if r and r not in hits]
P(f"of those, used by a live faction: {', '.join(f'{r} ({used[r]})' for r in unknown_used) or 'none'}")
P(f"\nDATA top-level keys: {', '.join(data.keys())}")

Path(sys.argv[1]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
