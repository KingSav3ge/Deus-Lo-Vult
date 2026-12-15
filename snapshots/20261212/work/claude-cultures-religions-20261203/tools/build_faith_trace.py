"""Faith trace stage (12-09): make faith councils, Heads of Faith and holy wars visible in a short test run and
keep holy wars from firing too hard. Patches the LIVE dlva_faiths.nut and dlva_faith_ways.nut.
usage: python tools/build_faith_trace.py   -> stage-faith-trace/game-script/modules + BASE.json"""
import hashlib, json, os
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\script\modules'
OUT = 'stage-faith-trace/game-script/modules'
os.makedirs(OUT, exist_ok=True)
def sha(b): return hashlib.sha256(b).hexdigest()[:8]
base = {}

def patch(name, edits):
    raw = open(os.path.join(GAME, name), 'rb').read(); base[name] = sha(raw)
    t = raw.decode('utf-8'); crlf = '\r\n' in t; t = t.replace('\r\n', '\n')
    for old, new in edits:
        assert t.count(old) == 1, (name, old[:70], t.count(old))
        t = t.replace(old, new)
    if crlf: t = t.replace('\n', '\r\n')
    open(os.path.join(OUT, name), 'wb').write(t.encode('utf-8'))

LOG = 'local function log(m) { try { println(P + m) } catch (e) {} }'
JOINA = 'local function joinA(a) { local o = ""; foreach (i, v in a) o += (i > 0 ? ", " : "") + v; return o }'
NL = chr(10)
F = []
F.append((LOG + NL, LOG + NL + JOINA + NL))
# 1. holy war pacing: lower odds, at most 2 scripted holy wars at once, only nearby realms join, few joiners
F.append(("    aiDeclareChance = 0.08,     // per turn, AI faith leader with a valid target\n",
          "    aiDeclareChance = 0.03,     // per turn, AI faith leader with a valid target (12-09: was 0.08)\n"
          "    maxWars = 2,                // scripted holy wars running at once, all faiths together\n"
          "    joinRange = 220,            // tiles from a joiner's capital to the target\n"
          "    maxJoiners = 4,             // AI joiners per holy war, the declarer not counted\n"))
F.append(("""    foreach (f in factions()) {
        if (!alive(f) || isPlayer(f) || faithOf(f) != faith || (fname(f) in w.participants)) continue
        local p = CFG.aiJoinBase * favour(f) / 10.0""",
"""    local joined = 0; foreach (n, _ in w.participants) joined++
    foreach (f in factions()) {
        if (joined > CFG.maxJoiners) break
        if (!alive(f) || isPlayer(f) || faithOf(f) != faith || (fname(f) in w.participants)) continue
        local cxy = null; try { local cap = f.capital; cxy = [cap.x, cap.y] } catch (e) {}
        if (xy == null || cxy == null || (cxy[0] - xy[0]) * (cxy[0] - xy[0]) + (cxy[1] - xy[1]) * (cxy[1] - xy[1]) > CFG.joinRange * CFG.joinRange) continue
        local p = CFG.aiJoinBase * favour(f) / 10.0"""))
F.append(("        if (dlvaRnd() % 1000 < (p * 1000).tointeger()) dlva_faiths_join(faith, f)\n",
          "        if (dlvaRnd() % 1000 < (p * 1000).tointeger() && dlva_faiths_join(faith, f)) joined++\n"))
F.append(("""    local s = store(); if ((faith in s.cooldown) && s.cooldown[faith] > dlva_faiths_turn()) return
    local l = leaderOf(faith); if (l == null || isPlayer(l)) return""",
"""    local s = store(); if ((faith in s.cooldown) && s.cooldown[faith] > dlva_faiths_turn()) return
    local running = 0; foreach (k, v in s.wars) running++
    if (running >= CFG.maxWars) return
    local l = leaderOf(faith); if (l == null || isPlayer(l)) return"""))
# 2. leader / heir flags: CharacterRecord has isLeader() / isHeir(), not isFactionLeader / isFactionHeir
F.append(("""            try { isL = rec.isFactionLeader } catch (e) { isL = leaderRec != null && rec == leaderRec }
            try { isH = rec.isFactionHeir } catch (e) { isH = heirRec != null && rec == heirRec }""",
"""            try { isL = rec.isLeader() } catch (e) { try { isL = leaderRec != null && rec.id == leaderRec.id } catch (x) {} }
            try { isH = rec.isHeir() } catch (e) { try { isH = heirRec != null && rec.id == heirRec.id } catch (x) {} }"""))
# 3. visibility: turn-0 elections and protectors go to the log (no toast), plus a one-line summary every turn
F.append(("""    if (t > 0) news("The " + councilName(faith) + " elects the " + d.title""",
"""    if (t == 0) log("turn 0: the " + councilName(faith) + " seats " + winner + " as " + d.title + " (" + tally[0].votes + " votes of " + tally.len() + " candidates)")
    if (t > 0) news("The " + councilName(faith) + " elects the " + d.title"""))
F.append(("""    c.protector = pn; c.protectorSeat <- seat""",
"""    if (pn != c.protector && t == 0) log("turn 0: the " + d.title + " of the " + FAITH_NAME[faith] + " is protected by " + S(pn))
    c.protector = pn; c.protectorSeat <- seat"""))
F.append(("""        applyTitleAndFavourTraits()
    } catch (e) { log("turn failed: " + e) }""",
"""        applyTitleAndFavourTraits()
        local parts = [], wars = []
        foreach (faith in FAITH_ORDER) {
            if (!(faith in FAITHS) || !(faith in s.leaders)) continue
            local lf = s.leaders[faith].faction; parts.append(faith + "=" + (lf == null ? "-" : lf))
        }
        foreach (faith, w in s.wars) wars.append(faith + ":" + w.target + " until " + w.end)
        log("turn " + t + " leaders " + joinA(parts) + " | holy wars " + (wars.len() == 0 ? "none" : joinA(wars)) +
            " | next elections from turn " + CFG.electionTurns)
    } catch (e) { log("turn failed: " + e) }"""))
patch('dlva_faiths.nut', F)

W = []
W.append((LOG + NL, LOG + NL + JOINA + NL))
W.append(("""        tickEndowments()
        tickLoans()
    } catch (e) { log("turn failed: " + e) }""",
"""        tickEndowments()
        tickLoans()
        local seen = {}
        foreach (f in all) { local fa = faithOf(f); if (fa != null) seen[fa] <- ((fa in seen) ? seen[fa] : 0) + 1 }
        local parts = []; foreach (fa, n in seen) parts.append(fa + " " + n)
        log("turn " + t + " season " + season() + " | factions by faith: " + joinA(parts) + " | endowments " + s.endow.len() + ", loans " + s.loans.len())
    } catch (e) { log("turn failed: " + e) }"""))
patch('dlva_faith_ways.nut', W)

json.dump({'base': {}, 'new_files': [], 'game_module_base': base}, open('stage-faith-trace/BASE.json', 'w'), indent=1)
print('base', base, 'out', {n: sha(open(os.path.join(OUT, n), 'rb').read()) for n in base})
