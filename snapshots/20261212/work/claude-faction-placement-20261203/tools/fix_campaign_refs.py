"""Rewrite ::campaign (absent in M2EX) to ::Campaign.current() in dlva_local_names.nut and dlva_family_names.nut.
usage: fix_campaign_refs.py MODULES_DIR"""
import sys
S = sys.argv[1] + '/'
def code_hits(t): return [l for l in t.split('\n') if '::campaign' in l.split('//')[0]]
p = S + 'dlva_local_names.nut'; t = open(p, encoding='utf-8', newline='').read()
old = t[t.index('local function ln_player() {'):t.index('// Only act inside DLVA')]
t = t.replace(old, '''local function ln_campaign() {
    try { local c = ::Campaign.current(); if (c != null && c.isOpen) return c } catch (e) {}
    return null
}

// M2EX has no root campaign table: the campaign is ::Campaign.current() (verify pass 12-08).
local function ln_player() {
    local c = ln_campaign()
    if (c == null) return null
    try { local f = c.playerFaction(0); if (f != null) return f } catch (e) {}
    try {
        local id = ::game.localFactionId(), n = ::game.factionCount()
        for (local i = 0; i < n; i++) { local f = ::game.faction(i); if (f != null && f.id == id) return f }
    } catch (e) {}
    return null
}

''')
old = t[t.index('local function ln_is_dlva() {'):t.index('local function ln_restore()')]
t = t.replace(old, '''local function ln_is_dlva() {
    local c = ln_campaign()
    if (c == null) return false
    try { if (c.factionByName("zengids_mosul") != null) return true } catch (e) {}
    try {
        local n = ::game.factionCount()
        for (local i = 0; i < n; i++) { local f = ::game.faction(i); if (f != null && f.name == "zengids_mosul") return true }
    } catch (e) {}
    return false
}

''')
a = '''local function ln_apply_player() {
    if (!ln_is_dlva()) return
    ln_apply(ln_faction_name(ln_player()))'''
assert a in t
t = t.replace(a, '''local function ln_apply_player() {
    if (!ln_is_dlva()) { ln_log("not a DLVA campaign, or no campaign open; local names off"); return }
    local f = ln_player()
    if (f == null) { ln_log("player faction not found; local names off"); return }
    ln_apply(ln_faction_name(f))''')
assert not code_hits(t), code_hits(t)
open(p, 'w', encoding='utf-8', newline='').write(t)
p = S + 'dlva_family_names.nut'; t = open(p, encoding='utf-8', newline='').read()
a = t.index('local function turn_now() {'); b = t.index('// Launch test 3 Dec 2026 (13:12Z)')
t = t[:a] + '''// M2EX has no root campaign table; the campaign is ::Campaign.current() (verify pass 12-08).
local function turn_now() {
    try { local c = ::Campaign.current(); if (c != null && c.isOpen) return c.turnNumber.tointeger() } catch (e) {}
    return -1
}
local function year_now() {
    try { local c = ::Campaign.current(); if (c != null && c.isOpen) return c.year.tointeger() } catch (e) {}
    return -1
}
''' + t[b:]
g = 'if (!force && !((turn <= 1) && (year == -1 || year <= 1181)))'
assert g in t
t = t.replace(g, 'if (!force && !(turn >= 0 && turn <= 1 && year >= 0 && year <= 1181))')
assert not code_hits(t), code_hits(t)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('ok')
