// A small strict world: a member an engine class does not have is recorded in bad.list even when the module swallows the error.
let R = getroottable(), api = require("api_members"), bad = { list = {}, n = 0 }, H = {}
let note = function(m) { bad.list[m] <- (m in bad.list ? bad.list[m] : 0) + 1 }
let W = { turn = 0, facs = [], regs = [], pairs = {}, war = {}, ally = {}, counters = { POINTS_accepted = 0, POINTS_declined = 0 }, cards = [], stances = [], player = 0, errors = [] }
class Obj { cls = null; d = null
  constructor(c, d) { this.cls = c; this.d = d; foreach (k, v in d) if (!(k in api.A[c])) note("test itself: " + c + "." + k) }
  function _get(k) { if (k == "turnNumber" && this.cls == "Campaign") return W.turn
    if (k in this.d) return this.d[k]; if (typeof k == "string" && k in api.A[this.cls]) { note("not mocked: " + this.cls + "." + k); throw "not mocked " + k }
    if (typeof k == "string") note("NO SUCH MEMBER " + this.cls + "." + k); throw null }
  function _set(k, v) { let t = k in api.A[this.cls] ? api.A[this.cls][k] : null
    if (t == null) { note("NO SUCH MEMBER (write) " + this.cls + "." + k); throw null }
    if (t != "w") { note("READ ONLY " + this.cls + "." + k); throw "read only" }
    this.d[k] <- v } }
let key = @(a, b) a < b ? a + "-" + b : b + "-" + a
function pair(a, b) { let k = a + ">" + b; if (!(k in W.pairs)) W.pairs[k] <- Obj("FactionDiplomacy", { standing = 0.0, isProtectorate = false, turnsAsProtectorate = 0, turnsAtWar = 0 }); return W.pairs[k] }
function rec(fac, name, lead, i) {
  let d = { shortName = name, lastName = "Test", birthYear = 1150, birthSeason = i % 4, isAlive = true, isMale = true, isChild = false, isFamilyMember = true, loyalty = 5, piety = 4, faction = fac, character = null, isLeader = @() lead, isHeir = @() false, displayName = name }
  let r = Obj("CharacterRecord", d); d.character = Obj("Character", { record = r }); return r }
function addFaction(name, religion, towns, player = false) {
  let id = W.facs.len(), recs = [], sets = [], d = { id = id, name = name, displayName = "Realm of " + name, status = 0, isPlayerControlled = player ? 1 : 0, settlementCount = 0, characterRecordCount = 0, money = 5000, religionId = religion, leader = null, capital = null }
  let f = Obj("Faction", d)
  d.characterRecord <- @(i) recs[i]; d.settlement <- @(i) sets[i]
  d.standingTowards <- @(o) pair(id, o.id).standing; d.setStandingTowards <- function(o, v) { pair(id, o.id).standing = v; return true }
  for (local i = 0; i < 6; i++) recs.append(rec(f, name + i, i == 0, i))
  d.leader = recs[0]; d.characterRecordCount = recs.len()
  foreach (i, t in towns) {
    let rid = W.regs.len()
    let s = Obj("Settlement", { name = t, displayName = t + " town", owner = f, regionId = rid, level = 2 + i % 3, isCastle = i % 2 == 1, taxLevel = 1, turmoil = 0, population = 3000 + i, governor = i + 1 < recs.len() ? recs[i + 1].character : null, turnsOwned = 40 })
    W.regs.append(Obj("Region", { id = rid, name = t, settlement = s, settlementX = rid, settlementY = rid, displayName = t })); sets.append(s)
  }
  d.settlementCount = sets.len(); if (sets.len() > 0) d.capital = sets[0]
  W.facs.append(f); return f }
let camp = Obj("Campaign", { isOpen = true, timescale = 0.5,
  checkStance = function(r, a, b) { let k = key(a.id, b.id), D = api.E.DiplomaticRelation; return r == D.war ? k in W.war : r == D.alliance ? k in W.ally : r == D.suzerain ? pair(b.id, a.id).isProtectorate : false },
  setStance = function(r, a, b) { if (r == api.E.DiplomaticRelation.war) { W.war[key(a.id, b.id)] <- true; W.stances.append([a.name, b.name]); return true } return false },
  diplomacyWith = @(a, b) pair(a, b),
  raiseEvent = function(pic, title, body, choice, x, y, ids) { foreach (s in [title, body]) if (s.indexof("{") != null) W.errors.append("unfilled text: " + s)
    W.cards.append({ title = title, body = body, choice = choice, ids = ids }); return true } })
R.game <- Obj("game", { modName = @() "Deus_Lo_Vult_Ascendance_Beta_1180", factionCount = @() W.facs.len(), faction = @(i) W.facs[i], localFaction = @() W.facs[W.player],
  eventCounter = @(n) n in W.counters ? W.counters[n] : 0, religionName = @(i) ["catholic", "islam", "orthodox"][i], showHistoricEvent = function(...) {} })
R.stratMap <- Obj("stratMap", { regionCount = @() W.regs.len(), region = @(i) W.regs[i] })
R.Campaign <- { current = @() camp }
R.Enum <- api.E
R.persistent <- {}
R.events <- { on = function(n, f) { if (!(n in H)) H[n] <- []; H[n].append(f) } }
// the panel kit's calls, with the same arguments as dlva/panel_kit.nut
let C = { body = [0,0,0], gold = [0,0,0], muted = [0,0,0], dim = [0,0,0], good = [0,0,0], warn = [0,0,0], bad = [0,0,0] }, pages = {}, drawn = { n = 0 }
let chk = function(t, x, y) { if (typeof t != "string" || (typeof x != "integer" && typeof x != "float") || (typeof y != "integer" && typeof y != "float")) W.errors.append("kit call with " + typeof t); drawn.n++ }
R.dlvaUI <- { kit = { C = C, pending = [],
  text = function(t, x, y, size = 15, col = null, title = false) { chk(t, x, y) }, label = function(t, x, y, w, h, size = 15, col = null, align = 0, title = false) { chk(t, x, y) },
  para = function(t, x, y, w, h, size = 14, col = null) { chk(t, x, y) }, card = function(x, y, w, h, hot = false) { chk("", x, y) }, bar = function(x, y, w, h, frac, col = null) { if (frac < 0 || frac > 1) W.errors.append("bar " + frac); chk("", x, y) },
  button = function(label, x, y, w, h, enabled = true, tip = null, active = false, item = "") { chk(label, x, y); return true }, scrolled = @(id, x, y, w, h, count, rowH) 0,
  toast = function(t, frames = 300) {}, register = function(t) { pages[t.id] <- t }, toggle = @(id) true } }
let fire = function(n, e = null) { if (n in H) foreach (f in H[n]) f(e) }
let eq = function(w, ok, got = "") { if (!ok) bad.n++; println((ok ? "ok   " : "BAD  ") + w + (got == "" ? "" : ": " + got)) }
// known and harmless: the event engine asks ::game.turnNumber first, inside a try, then uses Campaign.turnNumber
let KNOWN = ["NO SUCH MEMBER game.turnNumber"]
let finish = function() { foreach (m, n in bad.list) if (KNOWN.indexof(m) == null) { bad.n++; println("BAD  " + m + " x" + n) } foreach (m in W.errors) { bad.n++; println("BAD  " + m) } println(bad.n == 0 ? "ALL PASS" : bad.n + " FAILED") }
return { W, addFaction, pair, key, fire, eq, finish, pages, drawn, bad, camp, api }
