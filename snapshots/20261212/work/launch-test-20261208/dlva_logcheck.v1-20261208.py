"""Read an M2EX system.log in one pass and summarise what matters for the DLVA 1180 launch test.
usage: python dlva_logcheck.py [system.log.txt] [previous system.log.txt to compare]
Default log: the system.log.txt next to M2EX.exe. Writes LOG-REPORT-<log time>.md next to this script and prints it."""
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
]
MILESTONES = [
 ('Reached the front end', r'Loading string table|sprites_open|menu'),
 ('Campaign started', r'phase DataBuild -> CampaignStart|new campaign:'),
 ('Script modules loaded', r'squi: mod loaded|mod loaded \['),
 ('AI turns ran (a turn was ended)', r'time taken for AI turns'),
 ('Battle loaded', r'Found image .*eventpics/prebattle'),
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
reach = ('a battle' if ms['Battle loaded'] and ms['Campaign started'] else 'turn end' if ms['AI turns ran (a turn was ended)'] and ms['Campaign started'] else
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
rep = os.path.join(HERE, f'LOG-REPORT-{when:%Y%m%d-%H%M}.md')
open(rep, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('\n'.join(out)); print('\nreport:', rep)
