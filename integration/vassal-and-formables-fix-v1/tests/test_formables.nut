// dlva_breakaways loads before dlva_formables, dlva_unions after it. Both look the functions up when they need them.
let T = require("world"), W = T.W, eq = T.eq, R = getroottable()
let pol = T.addFaction("poland", 0, ["Krakow_Province", "Poznan_Province", "Lublin_Province", "Sandomierz_Province"], true), lit = T.addFaction("lithuania", 0, ["Vilnius_Province"])
foreach (f in W.facs) { f.d.characterCount <- 0; let g = f
  for (local i = 0; i < f.settlementCount; i++) { let s = f.settlement(i); s.d.army <- null; s.d.createGarrisonArmy <- @() null; s.d.changeOwner <- function(to, k) { s.d.owner = to; return true } } }
let get = @(n) n in R ? R[n] : null
let tryit = function(f) { try { return f() } catch (e) { return "threw: " + e } }
R.dlva_break_force <- null
require("dlva_01_incidents"); require("dlva_breakaways"); require("dlva_formables"); require("dlva_unions")
let put = {}
R.game.d.setEventCounter <- function(n, v) { put[n] <- v; return true }; T.camp.d.setEventCounter <- function(n, v) { put[n] <- v; return true }
R.game.d.stratText <- @(...) null; R.game.d.runScriptCommand <- @(...) true
T.bad.list.clear()
foreach (n in ["dlva_form_name", "dlva_form_force", "dlva_form_status", "dlva_form_probe"]) eq(n + " can be reached from outside", get(n) != null)
let gold = pol.money
let r = tryit(@() R.dlva_union_force("commonwealth", "lithuania"))
eq("a union is made", r == "joined", "" + r)
let name = tryit(@() get("dlva_form_name")("poland"))
eq("... and it forms the nation", typeof name == "string" && name.indexof("Commonwealth") != null, "" + name)
eq("... with its grant", pol.money > gold, (pol.money - gold) + " florins")
let after = pol.money
let again = tryit(@() get("dlva_form_force")("commonwealth", "poland"))
eq("a nation is formed only once", again == "already formed" && pol.money == after, "" + again)
eq("a realm that formed nothing has no formed name", tryit(@() get("dlva_form_name")("lithuania")) == null)
eq("unknown formable", tryit(@() get("dlva_form_force")("nowhere", "poland")) == "no such formable")
T.finish()
