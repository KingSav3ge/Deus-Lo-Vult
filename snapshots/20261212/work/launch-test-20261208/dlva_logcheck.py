"""Read an M2EX system.log in one pass and summarise what matters for the DLVA 1180 launch test.
usage: python dlva_logcheck.py [system.log.txt] [previous system.log.txt to compare]
Default log: the system.log.txt next to M2EX.exe. Writes LOG-REPORT-<log time>.md and ARMIES-<log time>.tsv next to this script and prints the report.
Since 2026-12-09 it also checks the 5-turn confirmation run: grain, realm crises, treasury, vassal tribute, young rulers, building reserves, tech, battles, AI army templates."""
import sys, os, re, collections, datetime
try: sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception: pass
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
LOG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(G, 'system.log.txt')
PREV = sys.argv[2] if len(sys.argv) > 2 else None
HERE = os.path.dirname(os.path.abspath(__file__))
TS = re.compile(r'^\d\d:\d\d:\d\d\.\d+ ')
def lines(p): return [TS.sub('', l.rstrip('\r\n')) for l in open(p, encoding='latin-1', errors='replace')]
def norm(s): return re.sub(r'\d+', 'N', s)[:200]

# groups: (title, regex, what it means / owner)
CHECKS = [
 ('Crashes and fatal asserts', r'\[fatal\]|ASSERT FAILED|unhandled exception|stack overflow|access violation', 'any hit is a blocker'),
 ('Engine data asserts', r'\[core\.assert\] \[error\]', 'data errors; BuildingRegistry = EDB, model_weighted = unit models'),
 ('Script failures', r'MOD FAILED|\[script\.err\] \[error\]|\[script[^\]]*\] \[error\]|forbidden|compile error|squirrel.*error|runtime error', 'a module did not load; owner = whoever owns that .nut'),
 ('Invalid data', r'\[data\.invalid\]', 'EDB conversion targets, bad references'),
 ('Missing files', r'\[data\.missing\]|could not find|Failed to find|cannot be resolved|(?<!tag )not found', 'missing art, ancillaries, sprites, text keys'),
 ('Trait/ancillary trigger warnings', r'Trigger parsing warning|additional affects for triggers', 'Careers / Ancillaries (EDCT, EDA)'),
 ('Units and roster', r'unit_group_formation|export_descr_unit|\bEDU\b|unknown unit|unit type|battle model|modeldb|model_weighted|model_db', 'merged roster (705 units), Builds and Units'),
 ('Map and rivers', r'map\.rwm|river|map_features|descr_regions|map_regions|heights', 'rivers install, Map thread'),
 ('Religion, faith ways, culture depth', r'religion|faith|culture|heresy|convert', 'Ways of the Faith, culture depth pass'),
 ('Factions', r'\[data\.faction\]|max_factions|faction type|FACTION_LOGO', 'faction expansion (196 slots), Factions thread'),
 ('Campaign settings', r'descr_campaign_db|campaign_db', 'Mod Features'),
 ('Music', r'MUSIC: state .* NO event|music_type', 'music install (should be few or none)'),
 ('Strat characters skipped', r'too young to be a named character|duplicated character name|could not find next child|orphan', 'Factions / families (descr_strat)'),
]
MILESTONES = [
 ('Reached the front end', r'Loading string table|sprites_open|menu'),
 ('Campaign started', r'phase DataBuild -> CampaignStart|new campaign:'),
 ('Script modules loaded', r'squi: mod loaded|mod loaded \['),
 ('AI turns ran (a turn was ended)', r'time taken for AI turns'),
 ('Battle loaded (battle phase other than BP_NONE)', r'battle phase is BP_(?!NONE)'),
 ('Clean exit', r'sprites_close\(\)'),
]

def analyse(p):
    L = lines(p)
    hits = {t: collections.Counter() for t, _, _ in CHECKS}
    first = {}
    for i, l in enumerate(L):
        for t, rx, _ in CHECKS:
            if re.search(rx, l, re.I):
                k = norm(l); hits[t][k] += 1; first.setdefault((t, k), i + 1)
    ms = {t: sum(1 for l in L if re.search(rx, l, re.I)) for t, rx in MILESTONES}
    mods = sorted(set(m.group(1) for l in L for m in [re.search(r'mod loaded \[([^\]]+)\]', l)] if m))
    failed = sorted(set(l for l in L if 'MOD FAILED' in l))
    return L, hits, first, ms, mods, failed

L, hits, first, ms, mods, failed = analyse(LOG)
when = datetime.datetime.fromtimestamp(os.path.getmtime(LOG))
out = [f'# DLVA launch log check: {LOG}', f'Log written {when:%Y-%m-%d %H:%M} local, {len(L):,} lines.', '']
reach = ('a battle' if ms['Battle loaded (battle phase other than BP_NONE)'] and ms['Campaign started'] else 'turn end' if ms['AI turns ran (a turn was ended)'] and ms['Campaign started'] else
         'campaign start' if ms['Campaign started'] else 'front end only' if ms['Reached the front end'] else 'did not reach the menu')
out += [f'**How far it got: {reach}.**' + ('' if ms['Clean exit'] else ' No clean exit (crash, or the log was copied while running).'), '']
out += ['## Milestones'] + [f'- {"✅" if n else "❌"} {t} ({n})' for t, n in ms.items()] + ['']
if not ms['Campaign started']:
    out += ['> The campaign never started, so nothing from the campaign scripts, rosters, rivers or faith systems has been exercised. Start a new 1180 campaign and end at least one turn.', '']
out += ['## Script modules', f'Loaded ({len(mods)}): ' + (', '.join(mods) if mods else 'none'), ]
out += [f'- ❌ {f}' for f in failed] or ['- No MOD FAILED lines.']
MODDIR = os.path.join(G, 'script', 'modules')
expected = sorted(f[:-4] for f in os.listdir(MODDIR) if f.endswith('.nut')) if os.path.isdir(MODDIR) else []
loaded_short = {m.split('.')[-1] for m in mods}
if ms['Campaign started']:
    miss = [e for e in expected if e not in loaded_short]
    out += [f'- Modules in script/modules that did not report loaded ({len(miss)}): ' + (', '.join(miss) if miss else 'none')]
# static lint: M2EX forbids the Squirrel delete operator (use o.$rawdelete(k))
lint = []
for root, _, fs in os.walk(os.path.join(G, 'script')):
    for f in fs:
        if f.endswith('.nut'):
            for n, l in enumerate(open(os.path.join(root, f), encoding='latin-1'), 1):
                code = l.split('//')[0]
                if re.search(r'(?<![\w$.])delete\s', code): lint.append(f'{f}:{n}: {l.strip()[:100]}')
out += [f'- Pre-launch lint, forbidden `delete` operator ({len(lint)}): ' + ('none' if not lint else '')] + [f'  - ❌ `{x}`' for x in lint]
out += ['']
for t, rx, why in CHECKS:
    c = hits[t]; n = sum(c.values())
    out += [f'## {t}: {n} lines, {len(c)} distinct  ({why})']
    for k, v in c.most_common(12):
        out += [f'- {v}x (first at line {first[(t, k)]}): `{k}`']
    out += ['']
if PREV:
    _, ph, _, pms, pmods, _ = analyse(PREV)
    out += [f'## Compared with {PREV}']
    for t, _, _ in CHECKS:
        a, b = sum(ph[t].values()), sum(hits[t].values())
        new = [k for k in hits[t] if k not in ph[t]]
        out += [f'- {t}: {a} -> {b}' + (f'; new: ' + '; '.join(f'`{k}`' for k in new[:5]) if new else '')]
    out += [f'- Modules newly loaded: {sorted(set(mods) - set(pmods))}; no longer loaded: {sorted(set(pmods) - set(mods))}', '']
# ---- 5-turn confirmation run (added 2026-12-09): the fixes made after the 12-08 launch, turn by turn ----
starts = [i for i, l in enumerate(L) if 'new campaign:' in l]
R0 = starts[-1] if starts else 0
m = re.search(r'faction type (\d+)', L[R0]) if starts else None
PF = m.group(1) if m else '0'
END_TURN = 'start of timer time taken for AI turns'
DATE = re.compile(r'Campaign saved: .* for year ([\d.]+)(?:, season (\w+))?')
seg, date, rows = 0, None, collections.OrderedDict()
def row(k):
    return rows.setdefault(k, collections.Counter())
tribute = collections.defaultdict(list)   # overlord -> [(turn, amount)]
income = []                               # (turn, est income, est maintenance) of the player faction
armies = []                               # (turn, line)
grain_year1 = 0
for i in range(R0, len(L)):
    l = L[i]
    if END_TURN in l: seg += 1; continue
    d = DATE.search(l)
    if d: date = float(d.group(1)); row(seg)['_date'] = f'{d.group(1)[:7]} {d.group(2) or ""}'.strip()
    r = row(seg)
    if 'rations what remains' in l:
        r['grain rationing'] += 1
        if date is None or date < 1181: grain_year1 += 1
    if 'Shortage has become famine' in l: r['famine'] += 1
    if '[GRAIN]' in l and 'contract signed' in l: r['grain contracts'] += 1
    if '[REALM]' in l and re.search(r'are in crisis|are flourishing', l): r['sector events'] += 1
    if '[REALM]' in l and re.search(r'Money floods|Inflation is exploding', l): r['inflation'] += 1
    t = re.search(r'paid (\d+) protectorate tribute to (.+?)\s*$', l)
    if t: tribute[t.group(2)].append((seg, int(t.group(1)))); r['tribute paid'] += int(t.group(1))
    e = re.search(r'\[ai\.finance\] \[info\] <' + PF + r'> === est income (\d+), est maintenance (\d+)', l)
    if e: income.append((seg, int(e.group(1)), int(e.group(2))))
    if '[ARMIES]' in l:
        armies.append((seg, l.split('[ARMIES] ', 1)[-1]))
        r['armies DRY' if '] DRY ' in l or '[ARMIES] DRY ' in l else 'armies other'] += 1
    if '[DLVA building reserves]' in l: r['reserve lines'] += 1
    if 'eventpics/prebattle' in l: r['prebattle pictures'] += 1
    b = re.search(r'battle phase is (BP_\w+)', l)
    if b and b.group(1) != 'BP_NONE': r['battle phase ' + b.group(1)] += 1
run = L[R0:]
def cnt(rx): return sum(1 for l in run if re.search(rx, l))
def grab(rx, n=8): return [l[:160] for l in run if re.search(rx, l)][:n]
out += [f'## 5-turn confirmation run (from line {R0 + 1}, the last "new campaign:"; player faction index {PF})',
        f'Turns ended: {seg}. A fresh run should show 5 or more. ' + (f'This log holds {len(starts)} campaign starts; only the last one is counted here.' if len(starts) > 1 else ''), '']
cols = ['grain rationing', 'famine', 'grain contracts', 'sector events', 'inflation', 'tribute paid', 'armies DRY', 'armies other', 'reserve lines', 'prebattle pictures']
out += ['| After end-turn | Date | ' + ' | '.join(cols) + ' |', '|' + '---|' * (len(cols) + 2)]
for k, c in rows.items():
    out += [f'| {k} | {c.get("_date", "")} | ' + ' | '.join(str(c.get(x, 0)) for x in cols) + ' |']
out += ['']
def verdict(ok, warn=False): return '✅ PASS' if ok else ('⚠️ CHECK' if warn else '❌ FAIL')
fix = []
famine = cnt(r'Shortage has become famine')
grain_loaded = any('[GRAIN] loaded' in l for l in L[(starts[-2] + 1 if len(starts) > 1 else 0):])
child = cnt(r'could not find next child')
fix.append(f'- **Grain v4:** {verdict(grain_year1 == 0 and famine == 0)}. {grain_year1} "rations what remains" lines in 1180 (target 0; 204 on 12-08), {famine} famines. Grain loaded: {grain_loaded}. Owner: Donor slices (grain).')
sec = cnt(r'\[REALM\].*(are in crisis|are flourishing)')
fix.append(f'- **Realm crises:** {verdict(sec == 0 or seg >= 8)}. {sec} sector events (target 0 in the first 8 turns; 3 in 3 turns on 12-08).' + ''.join(f'\n  - `{x}`' for x in grab(r'\[REALM\].*(are in crisis|are flourishing)', 4)) + ' Owner: Mod Features (realm).')
inf = cnt(r'\[REALM\].*(Money floods|Inflation is exploding)')
inc = ', '.join(f'T{s}: {a:,}/{b:,}' for s, a, b in income[-6:]) or 'no lines'
fix.append(f'- **Treasury and inflation:** {verdict(inf == 0)}. Inflation warnings: {inf} (12-08: after two turns). Player est income/maintenance by turn: {inc}. On 12-08 England showed 35,040/10,179. If the economy balance stage is installed, expect about a quarter less income. Owner: Mod Features.')
big = [(o, s, a) for o, v in tribute.items() for s, a in v if a > 4000]
tline = '; '.join(f'{o} {sum(a for _, a in v):,} ({len(v)} payments)' for o, v in sorted(tribute.items(), key=lambda kv: -sum(a for _, a in kv[1]))[:8]) or 'none logged'
fix.append(f'- **Vassal treasuries:** {verdict(not big, warn=True)}. Tribute received: {tline}. Payments over 4,000: {len(big)}' + (' (' + ', '.join(f'{o} T{s} {a:,}' for o, s, a in big[:5]) + ')' if big else '') + '. Ireland paid England 7,681 on 12-08; vassals now start with at most 4,000. Owner: Factions (vassal links), Mod Features (economy).')
S0 = starts[-2] + 1 if len(starts) > 1 else 0   # descr_strat is read before 'new campaign:'
strat = L[S0:R0 + 1]
def scnt(rx): return sum(1 for l in strat if re.search(rx, l))
young = scnt(r'too young to be a named character')
dup = scnt(r'duplicated character name')
child = scnt(r'could not find next child')
young_l = [l[:160] for l in strat if 'too young to be a named' in l][:4]
fix.append(f'- **Young rulers and heirs:** {verdict(young == 0)}. "too young" skip lines: {young} (12-08: 6 lines for 3 characters, Knud Estridsen, Renier Monferratos and as-Salih Ismail, who are now age 18 in the strat; the engine logs each skip twice). Duplicate-name skip lines: {dup} (12-08: 14, the 7 priests). Child-link skip lines: {child} (12-08: 2).' + ''.join(f'\n  - `{x}`' for x in grab(r'too young to be a named character', 4)) + ' Owner: Factions / families.')
reg = grab(r'\[CROWN\].*regency', 4)
if reg: fix.append('  - Regencies reported: ' + '; '.join(f'`{x}`' for x in reg))
rf = cnt(r'\[DLVA building reserves\] cleanup failed')
rr = grab(r'\[DLVA building reserves\](?!.*cleanup failed)', 6)
fix.append(f'- **Building reserves:** {verdict(rf == 0)}. "cleanup failed" lines: {rf} (12-08: 113). Other reserve lines: {len(rr)}' + ''.join(f'\n  - `{x}`' for x in rr) + '\n  - The pilot only acts at Canterbury and Kerak; a siege anywhere else leaves no reserve line. Owner: Codex garrison pilot.')
tech = list(dict.fromkeys(grab(r'\[TECH\]', 40)))[-4:]
fix.append(f'- **Tech diffusion (held item):** {verdict(False, warn=True) if not tech else "ℹ️"} ' + ('; '.join(f'`{x}`' for x in tech) if tech else 'no [TECH] spread lines') + '. 12-08: "0 factions with techs" after two turns. Owner: Victory/tech.')
bp = sorted(set(re.search(r'battle phase is (BP_\w+)', l).group(1) for l in run if re.search(r'battle phase is BP_(?!NONE)', l)))
pre = cnt(r'eventpics/prebattle')
first_bp = next((j for j, x in enumerate(run) if re.search(r'battle phase is BP_(?!NONE)', x)), None)
battle_err = 0 if first_bp is None else sum(1 for l in run[first_bp:] if re.search(r'\[error\]|\[fatal\]', l))
fix.append(f'- **Field battle and siege:** {verdict(bool(bp), warn=True)}. Battle phases seen: {", ".join(bp) or "only BP_NONE"}. Pre-battle pictures shown: {pre} (sieges by anyone show these, so they do not prove a battle was fought). '
           f'Errors after the first battle phase: {battle_err}. Tell me in the thread whether you fought both, because the log alone may not prove it.')
out += ['## Fixes from 12-09 to confirm'] + fix + ['']
# AI army templates: what that thread asked for
dry = [x for _, x in armies if x.startswith('DRY ')]
core = [x for _, x in armies if ': core template ' in x]
why = collections.Counter(re.sub(r'_\d+', '', m.group(1)) for x in dry for m in [re.search(r'for -?\d+ \((.*?)(?::[^:()]*)?\)$', x)] if m)
qf = collections.Counter(x.split(' ')[1] for x in dry)
cf = set(x.split(':')[0] for x in core)
silent = sorted(cf - set(qf))
other = collections.Counter(re.sub(r'\d+', 'N', x)[:140] for _, x in armies if not x.startswith('DRY ') and ': core template ' not in x and not x.startswith('  '))
costs = [int(m.group(1)) for x in dry for m in [re.search(r'would queue option -?\d+ for (\d+)', x)] if m]
out += ['## AI army templates (for the AI army-templates thread)',
        f'- [ARMIES] lines: {len(armies)}; DRY would-queue: {len(dry)} from {len(qf)} factions; core template picks or switches: {len(core)} for {len(cf)} factions.',
        f'- Per turn, DRY lines: ' + ', '.join(f'T{k}: {c.get("armies DRY", 0)}' for k, c in rows.items()),
        f'- Queue cost (DRY): total {sum(costs):,}, median {sorted(costs)[len(costs)//2] if costs else 0:,}, max {max(costs) if costs else 0:,}.',
        '- Templates behind the DRY picks: ' + ', '.join(f'{k} {v}' for k, v in why.most_common(12)),
        f'- Factions with a core template that never queued ({len(silent)}): ' + (', '.join(silent[:40]) + (' ...' if len(silent) > 40 else '') if silent else 'none'),
        '- Warnings and state lines (the module warns once per problem; recruitBias, setRecruitBias, money and queue warnings decide whether it can go live):']
out += [f'  - {v}x `{k}`' for k, v in other.most_common(15)] or ['  - none']
armfile = os.path.join(HERE, f'ARMIES-{when:%Y%m%d-%H%M}.tsv')
open(armfile, 'w', encoding='utf-8').write('turn\tline\n' + ''.join(f'{s}\t{x}\n' for s, x in armies))
out += [f'- Every [ARMIES] line with its turn is in `{os.path.basename(armfile)}` next to this report; send that file to the thread.', '']
rep = os.path.join(HERE, f'LOG-REPORT-{when:%Y%m%d-%H%M}.md')
open(rep, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('\n'.join(out)); print('\nreport:', rep)
