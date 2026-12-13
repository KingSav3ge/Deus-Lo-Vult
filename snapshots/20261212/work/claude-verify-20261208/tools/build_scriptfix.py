"""Build the verify-pass script hotfix on the LIVE modules (read-only on live). Writes stage/script/modules/*.nut.
Fixes (all API mismatches against M2EX api.d.nut, 2026-12-08):
  1 faithOf(): Faction has no religionName/religion and ::campaign does not exist -> always null, so faith
    councils, Ways of the Faith, faith-based missions/orders/victories never ran. Adds ::game.religionName(f.religionId).
  2 atWar(): diplomacyWith takes ids and returns FactionDiplomacy (.state, 600 = war); old code read .isAtWar/.stance -> always false.
  3 dlva_missions faithId()/cultureOf(): f.religion / f.cultureName do not exist -> religionId / game.cultureName(cultureId).
  4 dlva_faith_ways: string .find() is not in Quirrel 4.41 -> .indexof() (endowment tick + endow panel).
usage: py build_scriptfix.py"""
import os, sys, hashlib
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
LIVE = os.path.join(GAME, 'script', 'modules')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'stage', 'script', 'modules')
os.makedirs(OUT, exist_ok=True)
sha = lambda b: hashlib.sha256(b).hexdigest()[:8]

FAITH_OLD = '    try { local n = f.religionName; if (n != null) return n.tostring().tolower() } catch (e) {}'
FAITH_NEW = ('    try { local n = ::game.religionName(f.religionId); if (n != null && n != "") return n.tostring().tolower() } catch (e) {}\n'
             + FAITH_OLD)
WAR_OLD = '    try { return ::campaign.diplomacyWith(a, b).isAtWar } catch (e) {}'
WAR_NEW = '    try { local d = ::Campaign.current().diplomacyWith(a.id, b.id); if (d != null) return d.state == 600 } catch (e) {}'

EDITS = {
    'dlva_faiths.nut': [(FAITH_OLD, FAITH_NEW), (WAR_OLD, WAR_NEW)],
    'dlva_faith_ways.nut': [(FAITH_OLD, FAITH_NEW), (WAR_OLD, WAR_NEW),
                            ('local cut = key.find(":"); if (cut == null) continue', 'local cut = key.indexof(":"); if (cut == null) continue'),
                            ('if (key.find(n + ":") == 0) cnt++', 'if (key.indexof(n + ":") == 0) cnt++')],
    'dlva_cultures.nut': [(FAITH_OLD, FAITH_NEW), (WAR_OLD, WAR_NEW)],
    'dlva_missions.nut': [(FAITH_OLD, FAITH_NEW),
                          ('local function faithId(f) { try { return f.religion } catch (e) { return null } }',
                           'local function faithId(f) { try { return f.religionId } catch (e) { return null } }'),
                          ('    try { local c = f.cultureName; if (c != null) return c.tostring().tolower() } catch (e) {}',
                           '    try { local c = ::game.cultureName(f.cultureId); if (c != null && c != "") return c.tostring().tolower() } catch (e) {}\n'
                           '    try { local c = f.cultureName; if (c != null) return c.tostring().tolower() } catch (e) {}')],
    'dlva_orders.nut': [(FAITH_OLD, FAITH_NEW)],
    'dlva_victories.nut': [(FAITH_OLD, FAITH_NEW)],
}
plan = []
for name, edits in EDITS.items():
    raw = open(os.path.join(LIVE, name), 'rb').read()
    crlf = b'\r\n' in raw
    t = raw.decode('utf-8').replace('\r\n', '\n')
    for old, new in edits:
        n = t.count(old)
        if n != 1:
            sys.exit('%s: expected 1 match, found %d: %s' % (name, n, old[:70]))
        t = t.replace(old, new)
    out = t.replace('\n', '\r\n') if crlf else t
    b = out.encode('utf-8')
    open(os.path.join(OUT, name), 'wb').write(b)
    plan.append((name, sha(raw), sha(b), len(edits)))
for p in plan:
    print('%-22s live %s -> stage %s  (%d edits)' % p)
