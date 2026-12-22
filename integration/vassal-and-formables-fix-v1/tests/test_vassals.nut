// The case of 17 December 2026: a lord dies, its vassals live on, and the next AI realm starts its turn. Then annexation, the ambition and formable names.
let T = require("world"), W = T.W, eq = T.eq, R = getroottable(), api = require("api_members")
api.A.Faction.annexVassal <- "f"      // in the installed game (bd8ece75a) and newer source, not yet in the generated listing
let eng = T.addFaction("england", 0, ["York_Province", "Kent_Province", "Bristol_Province", "Dover_Province"], true)
let byz = T.addFaction("byzantine_empire", 2, ["Constantinople_Province", "Iznik_Province"])
let ant = T.addFaction("antioch", 0, ["Antioch_Province"]), pol = T.addFaction("poland", 0, ["Krakow_Province", "Poznan_Province", "Lublin_Province", "Sandomierz_Province"])
let lit = T.addFaction("lithuania", 0, ["Vilnius_Province"]), ayy = T.addFaction("ayyubids", 1, ["Cairo_Province"])
let sco = T.addFaction("scotland", 0, ["Perth_Province"]), wal = T.addFaction("france", 0, ["Paris_Province"])
T.addFaction("slave", 0, ["Rebel_Province"])
let calls = [], P = api.E.DiplomaticRelation
let give = function(s, to) { local o = s.owner; s.d.owner = to; for (local i = 0; i < o.settlementCount; i++) if (o.settlement(i) == s) { let rest = []; for (local j = 0; j < o.settlementCount; j++) if (j != i) rest.append(o.settlement(j)); o.d.settlement = @(n) rest[n]; o.d.settlementCount = rest.len(); break } }
foreach (f in W.facs) { let me = f; f.d.characterCount <- 0; f.d.annexVassal <- function(v) { calls.append(v.name); if (!T.pair(v.id, me.id).isProtectorate) return false
    let all = []; for (local i = 0; i < v.settlementCount; i++) all.append(v.settlement(i)); foreach (s in all) give(s, me); v.d.status = 1; T.pair(v.id, me.id).d.isProtectorate = false; return true }
  for (local i = 0; i < f.settlementCount; i++) { let s = f.settlement(i); s.d.army <- null; s.d.createGarrisonArmy <- @() null; s.d.changeOwner <- function(to, k) { give(s, to); return true } } }
let writes = []
T.camp.d.setStance = function(r, a, b) { writes.append([r, a.name, b.name]); if (r == P.peace) { T.pair(a.id, b.id).d.isProtectorate = false; T.pair(b.id, a.id).d.isProtectorate = false }; return true }
let run = function(what, f) { try { return f() } catch (e) { eq(what, false, "" + e); return null } }
let has = @(n) n in R
let clean = function(what) { local bad = ""; foreach (m, n in T.bad.list) if (m != "NO SUCH MEMBER game.turnNumber") bad += m + " "; eq(what + " reads only what the engine has", bad == "", bad); T.bad.list.clear() }

T.pair(ant.id, byz.id).d.isProtectorate <- true
T.bad.list.clear()
require("dlva_01_incidents"); T.bad.list.clear()
require("dlva_clients")
W.turn = 5; T.fire("FactionTurnStart", { faction = eng })
eq("living lord: nothing to report", R.dlva_clients_probe() == 0)
byz.d.status = 2; byz.d.settlementCount = 0                    // Byzantium dies; the engine ends the bond by itself
T.pair(ant.id, byz.id).d.isProtectorate = false
W.turn = 6; T.fire("FactionTurnStart", { faction = ayy }); T.fire("FactionTurnEnd", { faction = ayy })
eq("lord dead, vassal alive, AI turn: no orphan", R.dlva_clients_probe() == 0)
eq("... and nothing was written", writes.len() == 0, "" + writes.len())
T.pair(ant.id, byz.id).d.isProtectorate = true                 // should an engine ever leave the bond behind
W.turn = 7; T.fire("FactionTurnStart", { faction = ayy })
eq("a bond left behind is seen", R.dlva_clients_probe() == 1)
eq("... and still nothing written on a turn", writes.len() == 0)
eq("... and freed by hand", R.dlva_clients_free() == 1 && !T.pair(ant.id, byz.id).isProtectorate)
clean("dlva_clients")

require("dlva_annex")
T.pair(ant.id, eng.id).d.isProtectorate <- true; T.pair(ant.id, eng.id).standing = 1.0; T.pair(ant.id, eng.id).turnsAsProtectorate = 200
eng.d.money = 50000; let gold = eng.money
eq("annex: vassal listed", R.dlva_annex_status().indexof("1 vassals: antioch: ready") != null, R.dlva_annex_status())
eq("annex: not a vassal", R.dlva_annex_force("poland") == "not your vassal")
let ap = T.pair(ant.id, eng.id)
let once = eng.d.annexVassal; eng.d.annexVassal = @(v) false
eq("annex: a refusal changes nothing", R.dlva_annex_force("antioch") == "failed" && ant.settlementCount == 1 && ap.isProtectorate)
eng.d.annexVassal = once
T.pages.vassals.draw({ x = 0, y = 0, w = 1200, h = 800 })
let r = R.dlva_annex_force("antioch")
eq("annex: done by the engine", r == "annexed" && calls.len() == 1 && ant.settlementCount == 0, "" + r)
eq("annex: town in unrest", eng.settlementCount >= 4 && W.regs[6].settlement.turmoil == 3 , "" + W.regs[6].settlement.turmoil)
T.pair(lit.id, pol.id).d.isProtectorate <- true; T.pair(lit.id, pol.id).standing = 1.0; T.pair(lit.id, pol.id).turnsAsProtectorate = 400
for (local t = 8; t < 600 && lit.status == 0; t++) { W.turn = t; T.fire("FactionTurnStart", { faction = eng }) }
eq("annex: an AI lord takes in a small old vassal in time", lit.status != 0, "turn " + W.turn)
clean("dlva_annex")

require("dlva_ambitions")
let met = function() { local D = R.dlvaInc.store("ambitions", { done = {}, start = {}, seen = {} }).done; return "england" in D && "friend" in D.england }
let step = function() { W.turn++; T.fire("FactionTurnStart", { faction = eng }); T.fire("FactionTurnEnd", { faction = eng }) }
W.ally[T.key(eng.id, sco.id)] <- true; W.ally[T.key(eng.id, pol.id)] <- true; T.pair(pol.id, eng.id).d.isProtectorate <- true
for (local i = 0; i < 6; i++) step()
eq("ambition: a client and a protectorate are no friends abroad", !met())
W.ally[T.key(eng.id, wal.id)] <- true
for (local i = 0; i < 6; i++) step()
eq("ambition: an alliance with France meets the goal", met())
T.pages.ambitions.draw({ x = 0, y = 0, w = 1200, h = 1400 })
clean("dlva_ambitions")
T.finish()
