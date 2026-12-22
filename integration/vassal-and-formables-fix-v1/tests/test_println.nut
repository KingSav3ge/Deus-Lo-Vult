// An error inside a turn must be logged, not thrown out of the event.
let T = require("world"), eq = T.eq, R = getroottable()
if ("println" in R) R.$rawdelete("println")          // the test host puts it there, the game does not (each file gets it separately)
eq("println is not in the root table, as in the game", !("println" in R))
require("dlva_community_homelands")
local err = ""
try { T.fire("FactionTurnStart", {}) } catch (e) { err = "" + e }
eq("community homelands logs its own error", err == "", err)
T.finish()
