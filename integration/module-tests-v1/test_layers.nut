let T = require("world"), W = T.W, eq = T.eq, R = getroottable()
let eng = T.addFaction("england", 0, ["London_Province", "Artois_Province"], true), tags = {}
foreach (r in W.regs) { let n = r.name; r.d.settlementName <- n + "_town"; r.d.setHiddenResource <- function(t, on) { if (on) tags[n + t] <- true; else if (n + t in tags) tags.$rawdelete(n + t); return true }; r.d.religionHistory <- @(id, ago) id == 0 ? 0.9 : 0.1 }
R.stratMap.d.findRegion <- function(n) { foreach (r in W.regs) if (r.name == n) return r; return null }
R.game.d.religionCount <- @() 3; R.game.d.cultureName <- @(i) "northern_european"; eng.d.cultureId <- 0
require("dlva_culture_depth")
let far = "Artois_Province", L = R.dlvaLayersApi, was = L.cultureOf(far), home = L.cultureOf("London_Province")
eq("two peoples to begin with", was != home, was + " under " + home)
let run = function(a, b) { for (local t = a; t <= b; t++) { W.turn = t; eng.settlement(0).d.turnsOwned = t; eng.settlement(1).d.turnsOwned = t; T.fire("FactionTurnStart", { faction = eng }); T.fire("turnChanged") } }
run(1, 18); eq("nothing moves before the town is settled", L.sharesOf(far)[was] == 100)
run(19, 60); let mid = L.sharesOf(far); eq("the ruler's culture grows", mid[home] > 0 && mid[home] + mid[was] == 100, home + " " + mid[home])
run(61, 260); eq("the region takes it up", L.cultureOf(far) == home); eq("its first people are remembered", L.peopleOf(far) == was)
local n = 0; foreach (k, v in tags) if (k.indexof(far) == 0) n++; eq("two tags set", n == 2, "" + n)
tags.clear(); T.fire("campaignMapLoaded"); n = 0; foreach (k, v in tags) if (k.indexof(far) == 0) n++; eq("tags put back after a load", n == 2)
foreach (p in ["layers", "peoples"]) { let b = T.drawn.n; try { T.pages[p].draw({ x = 0, y = 0, w = 1200, h = 700 }) } catch (e) { eq("draw " + p, false, "" + e); continue } eq("draw " + p, T.drawn.n > b + 3) }
eq("console probe reachable", "dlva_layers_probe" in R && R.dlva_layers_probe() != null)
T.finish()
