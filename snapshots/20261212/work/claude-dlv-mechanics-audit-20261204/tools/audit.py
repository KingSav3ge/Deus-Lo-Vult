"""Audit DLV-salvaged character mechanics against the live DLVA install. Read only.
  python audit.py <data dir> <out.json>
Reports: dead traits/ancillaries (never given), references to factions, cultures, religions,
buildings, settlements and regions that do not exist, player-only gating, missing text, missing images."""
import sys, os, re, json, glob
D = sys.argv[1]
rd = lambda p: open(os.path.join(D, p), 'rb').read().decode('latin-1')
def u16(p):
    b = open(os.path.join(D, p), 'rb').read()
    return b[2:].decode('utf-16-le') if b[:2] == b'\xff\xfe' else b.decode('latin-1')
def strip(t): return '\n'.join(l.split(';')[0].rstrip() for l in t.replace('\r', '').split('\n'))

edct, edan = strip(rd('export_descr_character_traits.txt')), strip(rd('export_descr_ancillaries.txt'))
factions = set(re.findall(r'^faction\s+(\w+)', rd('descr_sm_factions.txt'), re.M))
cultures = set(re.findall(r'^culture\s+(\w+)', rd('descr_cultures.txt'), re.M))
rel = rd('descr_religions.txt'); religions = set(re.findall(r'^\s*(\w+)\s*$', rel[rel.find('{'):rel.find('}')], re.M))
edb = strip(rd('export_descr_buildings.txt'))
blevels = set(); bchains = set(re.findall(r'^building\s+(\w+)', edb, re.M))
for m in re.finditer(r'^\s*levels\s+(.+)$', edb, re.M): blevels |= set(m.group(1).split())
reg = [l.strip() for l in strip(rd(r'world\maps\base\descr_regions.txt')).split('\n')]
regions, settlements = set(), set()
i = 0
while i < len(reg):
    if reg[i] and i + 2 < len(reg) and reg[i + 1].startswith('legion:'):
        regions.add(reg[i]); settlements.add(reg[i + 2]); i += 3
    else: i += 1
vnv = set(re.findall(r'^\{([^}]+)\}', u16(r'text\english\export_VnVs.txt'), re.M))
anct = set(re.findall(r'^\{([^}]+)\}', u16(r'text\english\export_ancillaries.txt'), re.M)) if os.path.exists(os.path.join(D, r'text\english\export_ancillaries.txt')) else set(re.findall(r'^\{([^}]+)\}', u16(r'text\export_ancillaries.txt'), re.M))
# script-given traits/ancillaries (campaign_script console commands, M2EX modules)
scripts = rd(r'world\maps\campaign\imperial_campaign\campaign_script.txt')
nut = ''
for p in glob.glob(os.path.join(D, '..', '..', '..', 'script', '**', '*.nut'), recursive=True):
    nut += open(p, 'rb').read().decode('latin-1', 'replace')
script_text = scripts + nut

def blocks(text, kw):
    out = []
    for m in re.finditer(r'^%s\s+(\S+)(.*?)(?=^(?:Trait|Trigger|Ancillary)\s|\Z)' % kw, text, re.M | re.S):
        out.append((m.group(1), m.group(2)))
    return out

R = {}
traits = blocks(edct, 'Trait'); ttrig = blocks(edct, 'Trigger')
ancs = blocks(edan, 'Ancillary'); atrig = blocks(edan, 'Trigger')
given_t = set(re.findall(r'Affects\s+(\w+)\s+(\d+)', edct))
given_t = {n for n, v in given_t}
given_a = set(re.findall(r'AcquireAncillary\s+(\w+)', edan))
gt_script = set(re.findall(r'give_trait\s+\S+.*?\b(\w+)\s+\d', script_text)) | set(re.findall(r'["\'](\w+)["\']', nut))
ga_script = set(re.findall(r'give_ancillary\s+\S+.*?\b(\w+)\b', script_text)) | set(re.findall(r'["\'](\w+)["\']', nut))
R['traits_total'] = len(traits); R['trait_triggers'] = len(ttrig)
R['ancillaries_total'] = len(ancs); R['ancillary_triggers'] = len(atrig)
R['dead_traits'] = sorted(n for n, _ in traits if n not in given_t and n not in gt_script)
R['dead_ancillaries'] = sorted(n for n, _ in ancs if n not in given_a and n not in ga_script)
R['traits_given_only_by_script'] = sorted(n for n, _ in traits if n not in given_t and n in gt_script)

def refs(trigs, kind):
    bad = {}
    def add(k, v, who): bad.setdefault(k, {}).setdefault(v, []).append(who)
    for name, body in trigs:
        for v in re.findall(r'FactionType\s+(\w+)', body):
            if v not in factions: add('faction', v, name)
        for v in re.findall(r'I_(?:NumberOfSettlements|FactionBesieged|IsFactionAIControlled|FactionLeaderTrait\w*)\s+(\w+)', body):
            if v not in factions: add('faction', v, name)
        for v in re.findall(r'(?:Target)?FactionCultureType\s+(\w+)|CultureType\s+(\w+)', body):
            v = v[0] or v[1]
            if v not in cultures: add('culture', v, name)
        for v in re.findall(r'(?:Target)?FactionReligion\s+(\w+)|CharacterReligion\s+(\w+)|RegionReligion\s+(\w+)', body):
            v = next(x for x in v if x)
            if v not in religions: add('religion', v, name)
        for v in re.findall(r'(?:SettlementBuildingExists|SettlementBuildingFinished|BuildingFinishedByGovernor|RegionBuildingExists)\s*[<>=]+\s*(\w+)', body):
            if v not in blevels: add('building', v, name)
        for v in re.findall(r'SettlementName\s+(\w+)', body):
            if v not in settlements: add('settlement', v, name)
        for v in re.findall(r'(?:I_SettlementOwner|InRegion|RegionName)\s+(\w+)', body):
            if v not in regions and v not in settlements: add('region', v, name)
        if 'IsLocal' in body: add('player_only', 'CharacterIsLocal/FactionIsLocal', name)
    return {k: {v: (len(w), w[:6]) for v, w in d.items()} for k, d in bad.items()}
R['trait_trigger_refs'] = refs(ttrig, 't')
R['ancillary_trigger_refs'] = refs(atrig, 'a')

# effects aimed at factions that do not exist
cv = {}
for n, b in traits + ancs:
    for f in re.findall(r'Combat_V_Faction_(\w+)', b):
        if f.lower() not in {x.lower() for x in factions}: cv.setdefault(f, []).append(n)
R['combat_v_missing_faction'] = {k: (len(v), v[:5]) for k, v in cv.items()}
# ExcludeCultures / Characters lines
ex = {}
for n, b in traits + ancs:
    for line in re.findall(r'ExcludeCultures\s+(.+)', b):
        for c in re.split(r'[,\s]+', line.strip()):
            if c and c not in cultures: ex.setdefault(c, []).append(n)
R['exclude_unknown_culture'] = {k: (len(v), v[:5]) for k, v in ex.items()}
# text and images
miss_t = []
for n, b in traits:
    for k in re.findall(r'(?:Level|Description|EffectsDescription|GainMessage|LoseMessage|Epithet)\s+(\S+)', b):
        if k not in vnv: miss_t.append((n, k))
R['trait_text_missing'] = miss_t
miss_a, miss_img = [], []
imgs = {os.path.basename(p).lower() for p in glob.glob(os.path.join(D, 'ui', '**', '*.tga'), recursive=True)}
for n, b in ancs:
    for k in re.findall(r'(?:Description|EffectsDescription)\s+(\S+)', b):
        if k not in anct: miss_a.append((n, k))
    for im in re.findall(r'Image\s+(\S+)', b):
        if os.path.basename(im).lower() not in imgs: miss_img.append((n, im))
R['ancillary_text_missing'] = miss_a
R['ancillary_image_missing'] = miss_img
# timing: thresholds commented as 2 turns per year
R['two_turns_per_year_comments'] = len(re.findall(r'2 turns/year|2 seasons/year|turns/year', rd('export_descr_character_traits.txt')))
json.dump(R, open(sys.argv[2], 'w'), indent=1, default=list)
for k, v in R.items():
    print(k, v if isinstance(v, int) else len(v))
