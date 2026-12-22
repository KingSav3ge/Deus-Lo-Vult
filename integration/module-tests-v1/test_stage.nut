let T = require("world"), W = T.W, eq = T.eq, R = getroottable()
let eng = T.addFaction("england", 0, ["York_Province", "Kent_Province", "Bristol_Province"], true)
let sco = T.addFaction("scotland", 0, ["Perth_Province", "Moray_Province"])
let fra = T.addFaction("france", 0, ["Paris_Province", "Reims_Province"])
foreach (n in ["norway", "georgia", "kyiv", "vladimir", "castile", "leon", "manden", "zagwe"]) T.addFaction(n, n == "manden" ? 1 : 0, [n + "_a", n + "_b"])
T.addFaction("slave", 0, ["Rebel_Province"])
let hre = T.addFaction("hre", 0, ["Mainz_Province"]), boh = T.addFaction("bohemia", 0, ["Prague_Province"])
T.pair(sco.id, eng.id).d.isProtectorate <- true; T.pair(boh.id, hre.id).d.isProtectorate <- true
T.pair(sco.id, eng.id).standing = 1.0; T.pair(boh.id, hre.id).standing = 1.0
T.bad.list.clear()
W.war[T.key(eng.id, fra.id)] <- true; W.war[T.key(hre.id, fra.id)] <- true
R.dlvaFavour <- { of = @(r) 80 }
require("dlva_01_incidents"); require("dlva_02_options"); require("dlva_chains"); require("dlva_chains_1180"); require("dlva_estates"); require("dlva_ranks"); require("dlva_vassal_duties")
eq("vassal seen", R.dlva_duties_status().indexof("scotland") != null, R.dlva_duties_status())
let area = { x = 0, y = 0, w = 1200, h = 1400 }
let draws = function() { foreach (p in ["options", "estates", "ranks"]) { if (!(p in T.pages)) { eq("page " + p, false); continue } let b = T.drawn.n; try { T.pages[p].draw(area) } catch (e) { eq("draw " + p, false, "" + e); continue } if (T.drawn.n == b) eq("draw " + p, false, "empty") }
  foreach (f in R.dlvaUI.kit.pending) f(); R.dlvaUI.kit.pending.clear() }
let seen = {}
local yes = true
for (local t = 1; t <= 300; t++) {
  W.turn = t
  if (t == 120) eng.d.leader.d.piety = 0
  if (t == 150) { foreach (i in [0, 1, 2]) { let s = eng.settlement(i); s.d.taxLevel = 3; s.d.turmoil = 6 } }
  let n = W.cards.len()
  T.fire("FactionTurnStart", { faction = eng }); T.fire("turnChanged")
  for (local i = n; i < W.cards.len(); i++) if (W.cards[i].choice) { seen[W.cards[i].title] <- true; W.counters[yes ? "POINTS_accepted" : "POINTS_declined"]++; yes = !yes }
  for (local i = 0; i < 60; i++) T.fire("campaignTick")
}
W.player = eng.id
draws()                                    // every switch is pressed once here ...
eq("switches turn off", !R.dlvaOptionOn("chains") && !R.dlvaOptionOn("duties"))
draws(); eq("and on again", R.dlvaOptionOn("chains") && R.dlvaOptionOn("duties"))
let S = R.persistent.dlvaInc.ns
eq("duty call reached the player", "Call Realm of scotland to war?" in seen)
eq("a vassal joined its lord's war", W.stances.len() > 0, W.stances.len() + " wars")
foreach (w in W.stances) if (w[0] != "scotland" && w[0] != "bohemia") eq("only vassals are called", false, w[0])
local pack = 0; foreach (k, v in S.chains.done) foreach (x in ["norway_", "georgia_", "rus_", "iberia_", "sahel_", "zagwe_"]) if (k.indexof(":" + x) != null) pack++
eq("chains finish", S.chains.done.len() > 10, S.chains.done.len() + " finished, " + pack + " from the 1180 pack"); eq("pack chains run", pack > 0)
local wrong = 0; foreach (k, v in S.chains.done) if (k.indexof("norway_") != null && k.indexof("norway:") != 0) wrong++
eq("pack chains only for their realms", wrong == 0)
local stuck = 0; foreach (k, r in S.chains.run) if (r.due == 99999) { local w = false; foreach (c in R.persistent.dlvaInc.queue) if (c.type == "chain") w = true; if ("type" in R.persistent.dlvaInc.open && R.persistent.dlvaInc.open.type == "chain") w = true; if (!w) { stuck++; println("stuck " + k) } }
eq("no chain waits on a card that is gone", stuck == 0, stuck + " stuck")
eq("estate demand reached the player", "The clergy ask for a gift" in seen || "The towns ask for lower taxes" in seen || "The nobles ask for their due" in seen)
eq("lords rise", R.dlva_ranks_status().indexof("counts 0, margraves 0, dukes 0") == null, R.dlva_ranks_status())
println(R.dlva_estates_status()); println(R.dlva_chains_status())
// tables only, so that the save can hold them
local function plain(o, p) { foreach (k, v in o) { let t = typeof v; if (t == "table" || t == "array") plain(v, p + "." + k); else if (t != "integer" && t != "float" && t != "string" && t != "bool") eq("saved value " + p + "." + k, false, t) } }
plain(R.persistent, "persistent")
T.finish()
