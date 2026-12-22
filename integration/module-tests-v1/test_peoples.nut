// the plain (not layered) dlva_culture_depth.nut: page draws, words are filled in, console commands reachable
let T = require("world"), W = T.W, eq = T.eq, R = getroottable()
let eng = T.addFaction("england", 0, ["London_Province", "Artois_Province"], true)
R.game.d.cultureName <- @(i) "northern_european"; eng.d.cultureId <- 0
require("dlva_culture_depth")
for (local t = 1; t <= 40; t++) { W.turn = t; T.fire("FactionTurnStart", { faction = eng }); T.fire("turnChanged") }
let b = T.drawn.n; T.pages.peoples.draw({ x = 0, y = 0, w = 1200, h = 700 }); eq("page draws", T.drawn.n > b + 8, "" + (T.drawn.n - b))
eq("probe reachable from the console", "dlva_peoples_probe" in R && R.dlva_peoples_probe() != null)
eq("toggle reachable from the console", "dlva_peoples_toggle" in R)
T.finish()
