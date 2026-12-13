"""Codex feature gaps (12-07): gunpowder hardening, Tokus economy events, DLV dated historic
events, three missing campaign_db settings, event pictures.

Reads the live files, writes stage/ (same relative paths, rooted at the game folder) and
stage/BASE.json (live hashes the stage was built from). Install with tools/install_gaps.py.
usage: py -3.13 tools/build_gaps.py
"""
import os, re, json, hashlib, shutil

GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MODREL = r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
DLV = r'C:\Users\ian_c\Documents\DLVA\Sources\DLV 6.0\DLV 6.0\data'
ROCSS = r'C:\Users\ian_c\Documents\DLVA\Sources\ROCSS_om\data'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ST = os.path.join(HERE, 'stage')

TECH = r'script\modules\dlva_tech.nut'
CDB = MODREL + r'\descr_campaign_db.xml'
CS = MODREL + r'\world\maps\campaign\imperial_campaign\campaign_script.txt'
EV = MODREL + r'\world\maps\campaign\imperial_campaign\descr_events.txt'


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
def live(rel): return os.path.join(GAME, rel)
def rb(rel): return open(live(rel), 'rb').read()
def once(s, old, new, what):
    n = s.count(old)
    assert n == 1, '%s: anchor found %d times' % (what, n)
    return s.replace(old, new)


base, out = {}, {}

# ------------------------------------------------------------------ 1. tech module
t = rb(TECH).decode('utf-8')
assert '\r\n' not in t
# 1a. four gun units the files gate only on gunpowder_discovered now wait for their technique
t = once(t, '"Mercenary Ribault", "Hand Gunners", "Latin Handgunners"]',
         '"Mercenary Ribault", "Hand Gunners", "Latin Handgunners", "Lithuanian Gunmans"]', 'bombards unlocks')
t = once(t, '"Tercio Pikemen", "Cossack Musketeers"]',
         '"Tercio Pikemen", "Cossack Musketeers", "Calivermen", "Mounted Calivermen", "Reiters"]', 'tercio unlocks')
# 1b. counters: the documented setter first; a parse failure of the script command is a failure
t = once(t, 'foreach (fnc in [@() ::campaign.setEventCounter(name, v), @() ::Campaign.current().setEventCounter(name, v), @() ::game.runScriptCommand("set_event_counter", name + " " + v)]) {\n        try { fnc(); return true } catch (e) {}\n    }',
         'foreach (fnc in [@() ::game.setEventCounter(name, v), @() ::game.runScriptCommand("set_event_counter", name + " " + v)]) {\n        try { if (fnc() != false) return true } catch (e) {}\n    }', 'setCounter')
# 1c. re-assert the world counters on load and each player round (a save from before a failed write heals)
t = once(t, 'local function learn(f, tid, why) {',
         'local function counterNow(name) { try { local v = ::game.eventCounter(name); return v == null ? 0 : v } catch (e) { return -1 } }\n'
         'local function worldCounters() {\n'
         '    local s = store(), on = false\n'
         '    foreach (tid in POWDER) if (tid in s.first) on = true\n'
         '    if (on && counterNow("gunpowder_discovered") == 0) { if (setCounter("gunpowder_discovered", 1)) log("gunpowder_discovered restored") }\n'
         '    if (("americas_contact_adaptation" in s.first) && counterNow("dlva_americas_contact") == 0) setCounter("dlva_americas_contact", 1)\n'
         '}\n'
         'local function learn(f, tid, why) {', 'worldCounters')
t = once(t, '        applyOwnership()\n        log("loaded: "',
         '        applyOwnership()\n        worldCounters()\n        log("loaded: "', 'onLoad hook')
t = once(t, '    try { if (f == null || isPlayer(f)) worldStep() } catch (x) { log("world: " + x) }',
         '    try { if (f == null || isPlayer(f)) { worldStep(); worldCounters() } } catch (x) { log("world: " + x) }', 'turn hook')
out[TECH] = t.encode('utf-8')

# ------------------------------------------------------------------ 2. campaign_db: M2EX tags the log reports missing
c = rb(CDB).decode('utf-8')
nl = '\r\n' if '\r\n' in c else '\n'
c = once(c, '      <agents_can_hide bool="true"/>' + nl + '   </characters>',
         '      <agents_can_hide bool="true"/>' + nl +
         '      <max_number_of_ancillaries uint="20"/>   <!-- M2EX; matches dlva_titles LIMIT, 2026-12-07 -->' + nl + '   </characters>', 'characters')
c = once(c, '      <movement_points_modifier float="2.0"/>' + nl + '   </crusades>',
         '      <movement_points_modifier float="2.0"/>' + nl +
         '      <merchant_min_survival_acquire int="75"/>   <!-- M2EX reads it here; same value as the ai copy, 2026-12-07 -->' + nl + '   </crusades>', 'crusades')
c = once(c, '      <cavalry_movement_points_modifier float="1.75"/>   <!-- DLV 6.0, restored 2026-12-05 -->' + nl + '   </misc>',
         '      <cavalry_movement_points_modifier float="1.75"/>   <!-- DLV 6.0, restored 2026-12-05 -->' + nl +
         '      <enable_banana_republic_cheat bool="false"/>   <!-- M2EX, 2026-12-07 -->' + nl + '   </misc>', 'misc')
out[CDB] = c.encode('utf-8')

# ------------------------------------------------------------------ 3. DLV dated historic events (years from 1180, same start as DLV)
SKIP = {'gunpowder_discovered': 'dlva_tech sets it when the first faction learns powder',
        'first_magnetic_compass': 'campaign_script already raises it', 'first_eyeglasses': 'campaign_script already raises it',
        'world_is_round': 'campaign_script already raises it', 'first_printing_press': 'campaign_script already raises it',
        'america_invasion': 'vanilla New World notice; DLVA maps the Americas from the start',
        'mongols_invasion_warn': 'vanilla Mongol horde warning; DLVA has no scripted horde',
        'tokus_end_knights_templar': 'dlva_orders fires it in 1307+ only while France can make the arrest'}
src = open(os.path.join(DLV, r'world\maps\campaign\imperial_campaign\descr_events.txt'), encoding='latin-1').read()
evs, cur = [], None
for line in src.splitlines():
    s = line.split(';')[0].strip()
    if not s: continue
    p = s.split()
    if p[0] == 'event': cur = {'cat': p[1], 'name': p[2], 'date': None}; evs.append(cur)
    elif p[0] == 'date' and cur is not None: cur['date'] = p[1:]
kept, skipped = [], []
for e in evs:
    if e['cat'] != 'historic': skipped.append((e['name'], e['cat'] + ': DLV map positions')); continue
    if e['name'] in SKIP: skipped.append((e['name'], SKIP[e['name']])); continue
    kept.append(e)
kept.sort(key=lambda e: int(e['date'][0]))
L = ['; DLVA 1180: dated historic events carried from DLV 6.0 (work/claude-gaps-20261207/tools/build_gaps.py).',
     '; Dates are years after the 1180 start. Each event shows its notice and sets the event counter of the same name',
     '; (tokus_magna_carta, tokus_dominican_order, tokus_franciscan_order, tokus_the_divine_comedy',
     '; and tokus_decameron change buildings). Earthquakes and plagues are left out: they used DLV map positions;',
     '; dlva_shocks and descr_disasters cover them. Left out on purpose:']
L += [';   %s - %s' % sk for sk in dict.fromkeys(skipped)]
L.append('')
for e in kept:
    L += ['event\thistoric\t' + e['name'], 'date\t' + ' '.join(e['date']), '']
out[EV] = ('\r\n'.join(L)).encode('latin-1')

# ------------------------------------------------------------------ 4. Tokus economy events (DLV 6.0, adapted to 4 turns a year)
cs = rb(CS).decode('latin-1')
nl = '\r\n' if '\r\n' in cs else '\n'
assert 'DLVA TOKUS-ECONOMY BEGIN' not in cs
CATS = [  # key, building test, chance per player turn end (DLV: 5/10/10/10/10 at 2 turns a year), has a good outcome
    ('agriculture', 'farms', 2, True), ('market', 'corn_exchange', 4, True), ('harbour', 'port', 4, True),
    ('mines', 'mines', 4, True), ('roads', 'roads', 4, False)]
RUN = 6   # turns an outcome lasts (DLV: 5 turns = 2.5 years; here 1.5 years)
B = ['; DLVA TOKUS-ECONOMY BEGIN: DLV 6.0 random economic events (work/claude-gaps-20261207)',
     '; A good or bad season for farms, markets, harbours, mines or roads, raised at the player\'s turn end.',
     '; The tokus_* event counters are world-wide and the buildings file reads them for every faction,',
     '; as in DLV. An outcome lasts %d turns; a bad one also costs the player 500 florins.' % RUN]
for k, _, _, _ in CATS: B.append('declare_counter dlva_tk_' + k)
B += ['monitor_event PreFactionTurnStart FactionIsLocal']
for k, _, _, _ in CATS:
    B += ['\tif I_CompareCounter dlva_tk_%s < 0' % k, '\t\tinc_counter dlva_tk_%s 1' % k, '\tend_if',
          '\tif I_CompareCounter dlva_tk_%s > 0' % k, '\t\tinc_counter dlva_tk_%s 1' % k, '\tend_if']
B += ['end_monitor']
for k, bld, pct, good in CATS:
    B += ['', '; %s' % k,
          'monitor_event FactionTurnStart FactionIsLocal', '\tand I_CompareCounter dlva_tk_%s > %d' % (k, RUN),
          '\thistoric_event tokus_normal_event_%s' % k,
          '\tset_event_counter tokus_negative_event_%s 0' % k]
    if good: B.append('\tset_event_counter tokus_positive_event_%s 0' % k)
    B += ['\tset_counter dlva_tk_%s -4' % k, 'end_monitor',   # a year's rest before the next draw
          'monitor_event FactionTurnEnd FactionIsLocal', '\tand FactionBuildingExists >= %s' % bld,
          '\tand I_CompareCounter dlva_tk_%s = 0' % k, '\tand RandomPercent < %d' % pct,
          '\thistoric_event tokus_negative_event_%s' % k, '\tconsole_command add_money -500',
          '\tset_event_counter tokus_negative_event_%s 1' % k]
    if good: B.append('\tset_event_counter tokus_positive_event_%s 0' % k)
    B += ['\tset_counter dlva_tk_%s 1' % k, 'end_monitor']
    if good:
        B += ['monitor_event FactionTurnEnd FactionIsLocal', '\tand FactionBuildingExists >= %s' % bld,
              '\tand I_CompareCounter dlva_tk_%s = 0' % k, '\tand RandomPercent < %d' % pct,
              '\thistoric_event tokus_positive_event_%s' % k,
              '\tset_event_counter tokus_positive_event_%s 1' % k, '\tset_event_counter tokus_negative_event_%s 0' % k,
              '\tset_counter dlva_tk_%s 1' % k, 'end_monitor']
B += ['; DLVA TOKUS-ECONOMY END', '']
anchor = 'wait_monitors'
i = cs.rfind(anchor)
assert i > 0 and cs.count(anchor) >= 1
cs = cs[:i] + nl.join(B) + nl + cs[i:]
out[CS] = cs.encode('latin-1')

# ------------------------------------------------------------------ 5. event pictures the carried events lack
uiroot = os.path.join(GAME, MODREL, 'ui')
cultures = [d for d in os.listdir(uiroot) if os.path.isdir(os.path.join(uiroot, d, 'eventpics'))]
STAND_IN = {  # missing picture -> an existing DLVA picture of the same subject
    'maimonides_perplexed': 'tokus_great_thinker', 'science_maths_zero_europe': 'tokus_great_thinker',
    'scholar_of_the_classics': 'tokus_plato_and_homer_translated', 'opus_maius': 'tokus_summa_theologiae',
    'a_most_learned_priest': 'tokus_summa_theologiae', 'bonaventure_of_the_franciscans': 'tokus_franciscan_order',
    'a_most_miraculous_skull': 'tokus_relic_of_christ_found', 'marco_polo': 'tokus_a_traveller_returned'}
FROM_ROCSS = ['first_blast_furnace', 'malleus_maleficarum', 'science_da_vinci_ornithopter', 'first_watch']
names = {e['name'] for e in kept}
pics = 0
def find(folder, stem):
    for f in os.listdir(folder):
        if f.lower() == stem.lower() + '.tga': return os.path.join(folder, f)
    return None
for cu in cultures:
    folder = os.path.join(uiroot, cu, 'eventpics')
    for n in sorted(names):
        if find(folder, n): continue
        srcp = None
        if n in STAND_IN: srcp = find(folder, STAND_IN[n])
        elif n in FROM_ROCSS:
            rf = os.path.join(ROCSS, 'ui', 'southern_european', 'eventpics')
            srcp = find(rf, n) if os.path.isdir(rf) else None
        elif n == 'tokus_muzza_rebellions':
            df = os.path.join(DLV, 'UI', cu, 'eventpics')
            srcp = find(df, 'tokus_muzza_rebellion') if os.path.isdir(df) else None
            if srcp is None: srcp = find(folder, 'tokus_english_peasants_revolt')
        assert srcp, 'no picture for %s in %s' % (n, cu)
        rel = os.path.join(MODREL, 'ui', cu, 'eventpics', n + '.tga')
        out[rel] = open(srcp, 'rb').read(); pics += 1

# ------------------------------------------------------------------ write stage
if os.path.isdir(ST): shutil.rmtree(ST)
for rel, data in out.items():
    p = os.path.join(ST, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').write(data)
    base[rel] = sha(live(rel))       # None: a new file
json.dump(base, open(os.path.join(ST, 'BASE.json'), 'w'), indent=1)
print('events kept %d, skipped %d; pictures %d; files %d' % (len(kept), len(skipped), pics, len(out)))
for rel in out:
    print('  ', rel, (base[rel] or 'new')[:8], '->', sha(os.path.join(ST, rel))[:8])
