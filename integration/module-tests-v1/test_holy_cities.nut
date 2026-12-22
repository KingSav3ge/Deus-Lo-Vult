let T = require("world"), W = T.W, eq = T.eq, R = getroottable()
let eng = T.addFaction("england", 0, ["York_Province"], true), jer = T.addFaction("jerusalem", 0, ["Jerusalem_Province"]), ayy = T.addFaction("ayyubids", 1, ["Cairo_Province"]), pap = T.addFaction("papal_states", 0, ["Rome_Province"])
let L = []
R.dlvaFaithsApi <- { nameOf = @(f) f, titleOf = @(f) "Pope", leaderOf = @(f) "papal_states", onHolyCity = function(fn) { L.append(fn) } }
require("dlva_01_incidents"); require("dlva_02_options"); require("dlva_holy_cities")
eq("listens to the faiths script", L.len() == 1)
let town = jer.settlement(0)
let next = function(n = 1) { for (local i = 0; i < n; i++) { W.turn++; T.fire("turnChanged"); for (local j = 0; j < 30; j++) T.fire("campaignTick") } }
let take = function(was, now) { town.d.owner = now; foreach (f in ["catholic", "islam"]) L[0]("Jerusalem_Province", f, was.name, now.name) }
next(); take(jer, ayy)
eq("unrest once, not once a faith", town.turmoil == 4, "" + town.turmoil); eq("the taker's ruler gains piety", ayy.leader.piety == 5)
next(); let card = W.cards[W.cards.len() - 1]
eq("the player is called", card.choice && card.title == "A Call to Win Back Jerusalem_Province town", card.title)
W.counters.POINTS_accepted++; next()
eq("oath sworn", R.dlva_holy_cities_status().indexof("oath Jerusalem_Province") != null)
let p = eng.leader.piety; take(ayy, eng); next()
eq("oath kept", eng.leader.piety == p + 1 + 2, p + " to " + eng.leader.piety); eq("oath closed", R.dlva_holy_cities_status().indexof("oath none") != null)
next(8); take(eng, ayy); next(); W.counters.POINTS_accepted++; next()
let q = eng.leader.piety; next(7); eq("oath broken costs piety", eng.leader.piety == q - 1, q + " to " + eng.leader.piety)
T.finish()
