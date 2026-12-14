// ############################################################################
// TEMPLATE: story_events.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: world
//
// WHAT IT DOES
//   Dated story events: each has a window of quarters, tests the live map, fires once and is saved. A story
//   can be plain news, an accept/decline card (the AI answers by its own rule), or a chain with a delayed
//   follow-up. Helpers raise rebels, land an army, hand over a town, wake a dormant faction, shift a faith,
//   start a crusade and pay a reward for reuniting an old realm.
//
// CHANGE THESE FOR YOUR MOD
//   The stories, region names, unit lists and picture names (your_story_* are
//   placeholders, no pictures come with this pack). Cut to a few example stories;
//   tables marked TEMPLATE-DATA were cut to two entries. DLVA names in them are examples only.
//   Rename the dlva_ prefix, log prefix, console names (::dlva_*) and ::persistent namespace to your own.
//
// LOAD
//   Copy to <Medieval II Total War>\script\modules\  (game root, NOT the mod folder). The stock
//   script\main.nut require()s every .nut there on the first campaignMapLoaded/battleTick, under every mod,
//   so keep (or adapt) the mod gate in this file. Errors show in system.log as "script: MOD FAILED [name]".
//
// HOOKS:  campaignTick (boot only); then 01_event_engine's onQuarter
//
// M2EX API USED
//   .besiegeSettlement, .changeOwner, .createGarrisonArmy, .createUnit, .crusade, .diplomacyWith, .religionId,
//   .setReligion, .setStance, .setStandingTowards, .spawnArmy, .turmoil, ::events.on, ::game.isTileFree,
//   ::game.religionId, ::game.religionName, ::game.tileRegionId, ::units.indexOf
//
// DEPENDS ON / SHARES:  ::dlvaInc (01_event_engine), ::persistent.dlvaInc
//
// PITFALLS: see M2EX-NOTES.md (base reserved, no hoisting, no .find, no delete, no ::campaign,
//   runtime edits are not saved, persistent holds no functions/nulls).
// ############################################################################

// ============================================================================
// DLVA Stories - the dated 1180 story events of BCBuff 3.0 (Broken Crescent),
// rewritten for DLVA on top of 01_event_engine. Nothing here is copied
// script: BCBuff's events are tied to its own map, factions and units, so the
// ideas, dates and prices were kept and the text and logic are new.
//
//   Examples kept in this template (the DLVA build has about thirty stories):
//   Byzantium    Andronikos and the Latins (1182) and his fall: card, unrest, rebel army
//   Bulgaria     the Asen revolt that raises a dormant faction (1185)
//   Ghurids      the march on Delhi: an expedition off the map, paid for at
//                home, that returns with the result
//   Crusades     the kings sail if Jerusalem is not in Catholic hands
//   Everyone     news when a great city changes faith, and milestones (with a
//                reward) when the player reunites an old realm
//
// Every event is dated AND tests the live map, fires once, and is saved.
// Cards are for the faction concerned; an AI ruler decides by its ai().
// Left unanswered, a card counts as "decline" (the framework's rule).
// Console: sq ::dlva_stories_probe()     state, and every name checked
//          sq ::dlva_stories_force("st_latins")   show one card now
// Log: "[STORY]".
// ============================================================================

local P = "[STORY] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function I() { return ::dlvaInc }
local function st() { return I().store("stories", { due = {}, cityFaith = {}, flags = {}, baseline = {} }) }
local function campaign() { try { return ::Campaign.current() } catch (e) { return null } }
local Q = function(y, s) { return y * 4 + s }       // 0 winter, 1 spring, 2 summer, 3 autumn
local NEVER = 999999

// ---------------------------------------------------------------- map access
local function byName(n) {
    foreach (f in I().factions()) { try { if (f.name == n) return f } catch (e) {} }
    return null
}
local function live(n) { local f = byName(n); return f != null && I().alive(f) ? f : null }
local function town(rn) { return I().settlementOf(I().region(rn)) }
local function ownerOf(rn) { local s = town(rn); if (s == null) return null; try { return s.owner } catch (e) { return null } }
local function ownerName(rn) { local o = ownerOf(rn); try { return o == null ? "" : o.name } catch (e) { return "" } }
local function holds(f, rn) { try { return f != null && ownerName(rn) == f.name } catch (e) { return false } }
local function countHeld(f, list) { local n = 0; foreach (rn in list) if (holds(f, rn)) n++; return n }
local function label(rn) { local s = town(rn); return s == null ? rn : I().townName(s) }
local function rid(rn) { local s = town(rn); try { return s == null ? -1 : s.regionId } catch (e) { return -1 } }
local function faith(f) { try { return ::game.religionName(f.religionId).tolower() } catch (e) { return "" } }
local CHRISTIAN = { catholic = true, orthodox = true, oriental = true, nestorian = true, protestant = true }
local MUSLIM = { islam = true, shia = true, ibadi = true }
local function faithGroup(f) {
    local n = faith(f)
    if (n in MUSLIM) return "muslim"
    if (n == "catholic") return "latin"
    if (n in CHRISTIAN) return "eastern"
    return "other"
}
local function isSlave(f) { try { return f != null && f.name == "slave" } catch (e) { return false } }
local function money(f) { try { return f.money } catch (e) { return 0 } }
local function pay(f, n) { if (f != null) { try { f.money = f.money + n } catch (e) { log("money failed: " + e) } } }
local function stand(a, b, by) {
    if (a == null || b == null) return
    foreach (pair in [[a, b], [b, a]]) {
        try {
            local s = pair[0].standingTowards(pair[1])
            if (s == null) continue
            s = s + by
            pair[0].setStandingTowards(pair[1], s > 1.0 ? 1.0 : (s < -1.0 ? -1.0 : s))
        } catch (e) {}
    }
}
local function stance(a, b, kind) {
    try {
        local R = ::Enum.DiplomaticRelation
        local k = kind == "war" ? R.war : (kind == "alliance" ? R.alliance : (kind == "suzerain" ? R.suzerain : R.peace))
        return campaign().setStance(k, a, b)
    } catch (e) { log("stance " + kind + " failed: " + e) }
    return false
}
local function isVassal(v, lord) { try { return campaign().diplomacyWith(v.id, lord.id).isProtectorate == true } catch (e) { return false } }
local function vassalise(lord, v) {
    stance(lord, v, "suzerain")
    if (isVassal(v, lord)) return
    if (isVassal(lord, v)) { stance(lord, v, "peace"); log("overlord order is reversed, setting it again") }
    stance(v, lord, "suzerain")
    if (!isVassal(v, lord)) {
        if (isVassal(lord, v)) stance(lord, v, "peace")
        stance(lord, v, "alliance")
        log("no vassal bond could be made; the two stay allied")
    }
}
local function atWar(a, b) { try { return campaign().checkStance(::Enum.DiplomaticRelation.war, a, b) } catch (e) { return false } }
local function unrest(rn, n) { local s = town(rn); if (s != null) { try { s.turmoil = s.turmoil + n } catch (e) {} } }
local function unrestAll(f, n, cap) {
    for (local i = 0; i < f.settlementCount && i < cap; i++) { try { local s = f.settlement(i); s.turmoil = s.turmoil + n } catch (e) {} }
}
// Move part of one faith's people to another in every town of a faction.
local function shiftFaith(f, from, to, pct) {
    local a = -1, b = -1
    try { a = ::game.religionId(from); b = ::game.religionId(to) } catch (e) {}
    if (a < 0 || b < 0) return
    for (local i = 0; i < f.settlementCount; i++) {
        try {
            local s = f.settlement(i), x = s.religion(a), y = s.religion(b)
            if (x != null && y != null && x > 0) s.setReligion(b, y + x * pct / 100.0)
        } catch (e) {}
    }
}
local function capitalOf(f) {
    try { if (f.capital != null) return f.capital } catch (e) {}
    try { return f.settlement(0) } catch (e) {}
    return null
}
// Units join the garrison of a town (the named region if held, else the capital).
local function troops(f, rn, list) {
    local s = rn != "" && holds(f, rn) ? town(rn) : capitalOf(f), n = 0
    if (s == null) return 0
    local a = null
    try { a = s.army } catch (e) {}
    if (a == null) { try { a = s.createGarrisonArmy() } catch (e) { log("garrison failed: " + e) } }
    if (a == null) return 0
    foreach (u in list) { try { if (a.createUnit(u, 1, 0, 0, -1) != null) n++ } catch (e) { log("unit " + u + " failed: " + e) } }
    log(n + " of " + list.len() + " units joined at " + I().townName(s))
    return n
}
// A general with an army on free land of the same region, near its town.
local RING = [[2, 0], [-2, 0], [0, 2], [0, -2], [2, 2], [-2, -2], [2, -2], [-2, 2], [1, 0], [-1, 0], [0, 1], [0, -1],
              [3, 0], [-3, 0], [0, 3], [0, -3], [3, 3], [-3, -3], [3, -3], [-3, 3], [4, 0], [-4, 0], [0, 4], [0, -4]]
local function fieldArmy(f, rn, who, age, family, units) {
    local s = town(rn)
    if (f == null || s == null) return null
    local idx = -1, sub = 0, ctype = 7, army = null
    try { idx = ::units.indexOf(units[0]) } catch (e) {}
    if (idx == null || idx < 0) { log("no unit " + units[0]); return null }
    try { ctype = ::Enum.CharacterType.namedCharacter } catch (e) {}
    if (isSlave(f)) { try { if (s.subFactionId >= 0) sub = s.subFactionId } catch (e) {} }
    foreach (d in RING) {
        if (army != null) break
        local x = s.tileX + d[0], y = s.tileY + d[1]
        try { if (!::game.isTileFree(x, y) || ::game.tileRegionId(x, y) != s.regionId) continue } catch (e) { continue }
        try { army = f.spawnArmy(who[0], who[1], ctype, "", "", x, y, age, family, sub, idx, 2, 0, 0, -1) } catch (e) { log("army failed: " + e) }
    }
    if (army == null) { log("no army could be placed at " + label(rn)); return null }
    for (local i = 1; i < units.len(); i++) { try { army.createUnit(units[i], 1, 0, 0, -1) } catch (e) { log("unit " + units[i] + " failed: " + e) } }
    return army
}
// Rebels besiege a town. The rebel name list has no Greek names, so the general
// is spawned under a rebel name and then re-spelled from poolName's list.
local function rebels(rn, poolName, name, units) {
    local sl = byName("slave"), s = town(rn)
    local a = fieldArmy(sl, rn, ["Primus", ""], 40, false, units)
    if (a == null) { unrest(rn, 4); return false }        // no room for an army: the town riots instead
    if (poolName != "") {
        local pf = byName(poolName)
        try { local r = a.general.record; r.nameFaction = pf.id; r.shortName = name[0]; if (name[1] != "") r.lastName = name[1] } catch (e) { log("rename failed: " + e) }
    }
    try { a.besiegeSettlement(s, false) } catch (e) { log("siege order failed: " + e) }
    return true
}

// ---------------------------------------------------------------- telling
local function tell(f, title, text, rn = "", pic = "POINTS", others = []) {
    if (f == null) return
    local ids = [f.id]
    foreach (o in others) if (o != null) ids.append(o.id)
    I().news(title, text, ids, rn == "" ? -1 : rid(rn), pic)
}
local function tellAll(title, text, rn, pic) {
    local p = I().player()
    I().news(title, text, p == null ? [] : [p.id], rn == "" ? -1 : rid(rn), pic)
}
// A story card is dated, so it goes ahead of the everyday cards already waiting.
local function card(type, f, title, body, data) {
    data.fid <- f.id
    I().ask(type, f.id, title, body, data)
    if (!I().isPlayer(f)) return
    try {
        local q = ::persistent.dlvaInc.queue
        if (q.len() > 1 && q[q.len() - 1].type == type) q.insert(0, q.pop())
    } catch (e) { log("card order: " + e) }
}
local function F(d) { return I().factionById(d.fid) }
local function win(key, q, a, b) { return q >= a && q <= b && !I().done("story:" + key) }
local function take(key) { return I().once("story:" + key) }
local function later(key, q) { st().due[key] <- q }
local function due(key, q) {
    local D = st().due
    if (!(key in D) || q < D[key] || D[key] == NEVER) return false
    D[key] = NEVER
    return true
}
local function flag(k) { return k in st().flags }
local function setFlag(k, v = 1) { st().flags[k] <- v }

// ---------------------------------------------------------------- places and armies
local CPLE = "Constantinople_Province", TARNOVO = "Tarnovo_Province"
local GREEK_REBELS = ["Cavalarii", "Scoutatoi Swordsmen", "Scoutatoi Swordsmen", "Contaratoi", "Contaratoi", "Toxotae", "Toxotae", "SE Spear Militia"]
local GREEK_LOYAL = ["Cavalarii", "Scoutatoi Swordsmen", "Contaratoi", "Contaratoi", "Toxotae"]
local BULGAR_REBELS = ["EE Spear Militia", "Slav Levies", "Slav Levies", "S Peasant Archers", "S Peasant Archers"]
local BULGAR_ARMY = ["NE Bodyguard", "EE Spear Militia", "EE Spear Militia", "Slav Levies", "Slav Levies", "Croat Axemen", "S Peasant Archers", "S Peasant Archers"]

// ---------------------------------------------------------------- Bulgaria rises
local function raiseBulgaria() {
    local b = byName("bulgaria"), z = ownerOf(TARNOVO), s = town(TARNOVO)
    if (b == null || s == null || z == null || I().alive(b)) return false
    local moved = false
    try { moved = s.changeOwner(b, true) != false } catch (e) { log("Tarnovo not handed over: " + e) }
    if (!moved) return rebels(TARNOVO, "", ["", ""], BULGAR_REBELS)
    try { b.religionId = ::game.religionId("orthodox") } catch (e) { log("Bulgarian faith: " + e) }
    pay(b, 5000)
    troops(b, TARNOVO, ["EE Spear Militia", "Slav Levies", "S Peasant Archers"])
    fieldArmy(b, TARNOVO, ["Peter", ""], 35, true, BULGAR_ARMY)
    if (!isSlave(z)) { stance(b, z, "war"); stand(b, z, -0.4) }
    local cum = live("cumans")
    if (cum != null) { stance(b, cum, "peace"); stand(b, cum, 0.4) }
    tellAll("The Asen brothers rise", "Peter and Asen have raised the Bulgarians and Vlachs at " + label(TARNOVO) + ". Almost two centuries after Basil II, Bulgaria has a tsar again, and Cuman riders cross the Danube to help him.", TARNOVO, "your_story_bulgaria")
    log("Bulgaria alive " + I().alive(b))
    return true
}

// ---------------------------------------------------------------- cards
local function handlers() {
    // Byzantium: Andronikos and the Latins
    I().handle("st_latins", {
        accept = function(d) {
            local b = F(d)
            setFlag("andronikos", "ruler")
            pay(b, -3000)
            shiftFaith(b, "catholic", "orthodox", 25)
            foreach (n in ["venice", "genoa", "pisa"]) stand(b, live(n), -0.3)
            fieldArmy(b, CPLE, ["Andronikos", "Komnenos"], 62, false, GREEK_LOYAL)
            later("andronikos_falls", Q(1185, 2))
            tell(b, "The Latin quarter burns", "The mob empties the Italian wharves. Trade worth 3,000 florins is gone, and Venice, Genoa and Pisa will remember it. Andronikos enters the city with his troops.", CPLE, "your_story_latins", [live("venice"), live("genoa"), live("pisa")])
        },
        decline = function(d) {
            local b = F(d)
            setFlag("andronikos", "rebel")
            rebels(CPLE, "byzantine_empire", ["Andronikos", "Komnenos"], GREEK_REBELS)
            tell(b, "Andronikos marches", "The palace shuts its gates on Andronikos. He answers by leading his Paphlagonian troops against " + label(CPLE) + ".", CPLE, "your_story_revolt")
        },
        ai = function(d) { return I().roll100() < 75 }
    })
    // Bulgaria
    I().handle("st_asen", {
        accept = function(d) {
            pay(F(d), -5000)
            if (I().roll100() < 40) later("asen_anyway", I().quarter() + 2)
            tell(F(d), "The Asens are paid", "The tax is lifted and the brothers have their estate. Moesia is calm, though nobody in " + label(TARNOVO) + " is sure how long it will last.", TARNOVO)
        },
        decline = function(d) { raiseBulgaria() },
        ai = function(d) { return false }
    })
    // Ghurids
    I().handle("st_delhi", {
        accept = function(d) {
            pay(F(d), -6000)
            later("tarain1", I().quarter() + 2)
            tell(F(d), "The road to Delhi", "Muizz al-Din rides for the Indus with your money and volunteers. Word will reach you when there is news.", "", "your_story_delhi")
        },
        decline = function(d) { pay(F(d), 2000); tell(F(d), "The realm comes first", "The army stays in the hills. The caravans are safer for it, and tolls bring 2,000 florins.") },
        ai = function(d) { return money(F(d)) > 12000 }
    })
    I().handle("st_tarain2", {
        accept = function(d) {
            pay(F(d), -4000)
            if (I().roll100() < 75) {
                pay(F(d), 15000)
                setFlag("delhi")
                troops(F(d), "", ["Ghulams", "Dismounted Ghulams", "Turkomans"])
                tell(F(d), "Victory at Tarain", "The Chahamana army is broken and the road to Delhi is open. Plunder worth 15,000 florins and three companies of veterans come home.", "", "your_story_delhi")
            } else tell(F(d), "Lost beyond the Indus", "The second army fares no better than the first. Few come back, and no one speaks of Delhi for a while.", "", "your_story_delhi")
        },
        decline = function(d) { I().chronicle("The Ghurids gave up the march on Delhi.") },
        ai = function(d) { return money(F(d)) > 8000 }
    })
}

// ---------------------------------------------------------------- the quarter
local function byzantium(q) {
    local b = live("byzantine_empire")
    if (b == null) return
    if (win("banished", q, Q(1181, 0), Q(1182, 0)) && holds(b, CPLE) && take("banished"))
        tell(b, "A cousin in Pontus", "Andronikos Komnenos, twice banished for plotting against the throne, has been allowed to live quietly in Pontus. Some at court think that was a mistake.")
    if (win("latins", q, Q(1182, 1), Q(1184, 0)) && holds(b, CPLE) && take("latins"))
        card("st_latins", b, "The purge of the Latins",
            "The Italian merchants of Constantinople have grown rich on their privileges, and the city hates them for it. Andronikos Komnenos has come out of exile and is calling for them to be driven out.\n\nAccept: back him. You lose 3,000 florins of trade and the goodwill of Venice, Genoa and Pisa, and he joins you with troops.\nDecline: refuse, and he marches on the city.", {})
    if (due("andronikos_falls", q)) {
        unrest(CPLE, 3)
        tell(b, "The death of Andronikos", "Three years of fear end in the Hippodrome, where the mob that once cheered Andronikos tears him apart. The city will be restless for a while.", CPLE, "your_story_revolt")
    }
    // A rebel Andronikos who took the city is overthrown two quarters later.
    if (flag("andronikos") && st().flags.andronikos == "rebel" && q < Q(1187, 0) && ownerName(CPLE) == "slave") {
        if (take("andr_in")) later("andr_out", q + 2)
        if (due("andr_out", q)) {
            try { town(CPLE).changeOwner(b, true) } catch (e) { log("city not returned: " + e) }
            if (ownerName(CPLE) == b.name) {
                troops(b, CPLE, GREEK_LOYAL)
                tell(b, "The death of Andronikos", "Andronikos held " + label(CPLE) + " for one hard season. The people rose, opened the gates, and the city is yours again.", CPLE, "your_story_revolt")
            }
        }
    }
}
local function bulgaria(q) {
    local z = ownerOf(TARNOVO), b = live("byzantine_empire")
    if (b == null || z == null || z.id != b.id || live("bulgaria") != null) return
    if (win("asen_warn", q, Q(1185, 0), Q(1186, 2)) && take("asen_warn"))
        tell(b, "Unrest in the Balkans", "The new tax on herds has set the Bulgarians and Vlachs of Moesia against your collectors. Two brothers, Peter and Asen, speak for them.", TARNOVO)
    if (win("asen", q, Q(1185, 3), Q(1187, 3)) && take("asen"))
        card("st_asen", b, "The demands of the Asens",
            "Peter and Asen ask for an estate in the Haemus and an end to the tax. Scouts say Cuman riders are waiting across the Danube.\n\nAccept: agree, at a cost of 5,000 florins. They may still rise later.\nDecline: refuse. " + label(TARNOVO) + " revolts and Bulgaria becomes a realm at war with you.", {})
    if (due("asen_anyway", q)) {
        rebels(TARNOVO, "", ["", ""], BULGAR_REBELS)
        tell(b, "Moesia rises after all", "The money is spent and the anger is not. Rebels are camped outside " + label(TARNOVO) + ".", TARNOVO, "your_story_revolt")
    }
}
local function ghurids(q) {
    local g = live("ghurids")
    if (g == null) return
    if (win("delhi", q, Q(1190, 2), Q(1194, 0)) && take("delhi"))
        card("st_delhi", g, "The march on Delhi",
            "The elders want peace and governors for your cities. The ghazis want India: Delhi, they say, is three weeks beyond the Indus.\n\nAccept: pay 6,000 florins for Muizz al-Din's army. The campaign is fought beyond the edge of the map.\nDecline: stay home and take 2,000 florins in tolls.", {})
    if (due("tarain1", q)) {
        later("tarain_again", q + 3)
        tell(g, "Defeat at Tarain", "Prithviraj Chauhan of Ajmer met the army at Tarain. Muizz al-Din was carried wounded from the field, and swears he will be back.", "", "your_story_delhi")
    }
    if (due("tarain_again", q))
        card("st_tarain2", g, "Back to Tarain",
            "Muizz al-Din cannot forget his defeat, and asks for one more army.\n\nAccept: pay 4,000 florins. The odds are good and the plunder is great.\nDecline: call him home.", {})
    if (flag("delhi") && win("sultanate", q, Q(1206, 1), Q(1212, 0)) && take("sultanate")) {
        pay(g, 5000)
        tell(g, "The Sultanate of Delhi", "Your governor Qutb al-Din Aybak now rules Hindustan in his own name. He sends 5,000 florins as a parting gift.", "", "your_story_delhi")
    }
}
local KINGS = [
    { id = "c1189", a = Q(1188, 1), b = Q(1190, 2), pic = "your_story_barbarossa", title = "The kings take the cross", text = "Frederick Barbarossa, Philip of France and Richard of England swear to win back Jerusalem. The old emperor will march overland and the kings will go by sea." },
    { id = "c1228", a = Q(1227, 1), b = Q(1229, 0), pic = "your_story_frederick", title = "The emperor's crusade", text = "Frederick II, in trouble with the Pope for his delays, sails at last for the Holy Land." },
    // TEMPLATE-DATA: 1 more entry removed
]
local function crusades(q) {
    local jer = town("Jerusalem_Province"), o = ownerOf("Jerusalem_Province"), c = null
    try { c = campaign().crusade } catch (e) {}
    if (jer != null && o != null && c != null && faithGroup(o) == "muslim" && live("papal_states") != null) {
        foreach (k in KINGS) {
            if (!win(k.id, q, k.a, k.b)) continue
            local idle = false
            try { idle = c.target == null } catch (e) {}
            if (!idle) continue                       // a crusade is already under way
            local ok = false
            try { ok = c.start(jer, 8, null) } catch (e) { log("crusade refused: " + e) }
            if (ok && take(k.id)) tellAll(k.title, k.text, "Jerusalem_Province", k.pic)
        }
    }
}

// ---------------------------------------------------------------- great cities
local CITIES = [
    { rn = "Constantinople_Province", latin = ["The Queen of Cities has fallen to the Latins", "your_story_latin_city"], muslim = ["The walls of Theodosius are breached, and the call to prayer is heard from Hagia Sophia", "your_story_fateh"], eastern = ["The Greek liturgy is sung again in Hagia Sophia", "POINTS"] },
    { rn = "Jerusalem_Province", latin = ["The cross stands again over the Dome of the Rock", "your_story_barbarossa"], muslim = ["The crescent stands again over the Dome of the Rock", "your_story_jerusalem"], eastern = ["The Eastern churches keep the Holy Sepulchre", "POINTS"] },
    // TEMPLATE-DATA: 3 more entries removed
]
local function cities(q) {
    local seen = st().cityFaith
    foreach (c in CITIES) {
        local o = ownerOf(c.rn)
        if (o == null || isSlave(o)) continue
        local g = faithGroup(o)
        if (!(c.rn in seen)) { seen[c.rn] <- g; continue }
        if (seen[c.rn] == g) continue
        seen[c.rn] = g
        if (!(g in c)) continue
        tellAll(label(c.rn) + " changes hands", c[g][0] + ". The city now answers to " + I().fname(o) + ".", c.rn, c[g][1])
    }
}

// ---------------------------------------------------------------- milestones (player)
// who, notice count (0 = none), reward, regions. Realms that formable_nations
// already crowns (all Rus, the restored empire, Khwarazm, Iran) are left to it.
local MILES = [
    { id = "byz_anatolia", who = ["byzantine_empire"], near = 5, gold = 8000, title = "Anatolia restored", text = "From Nicaea to Caesarea the old themes are Roman again.", pic = "POINTS", units = ["Cavalarii", "Scoutatoi Swordsmen"],
      regions = ["Iznik_Province", "Izmir_Province", "Antalya_Province", "Sinop_Province", "Ankara_Province", "Konya_Province", "Kayseri_Province"] },
    { id = "byz_syria", who = ["byzantine_empire"], near = 0, gold = 6000, title = "Syria restored", text = "Antioch, Aleppo and Damascus are Roman again, and the patriarch can go home.", pic = "POINTS", units = ["Cavalarii"],
      regions = ["Antioch_Province", "Aleppo_Province", "Damascus_Province"] },
    // TEMPLATE-DATA: 20 more entries removed from the DLVA build; add yours in the same shape.
]
local function milestones(q) {
    local p = I().player()
    if (p == null || !I().alive(p)) return
    local B = st().baseline
    foreach (m in MILES) {
        if (m.who.indexof(p.name) == null) continue
        local n = countHeld(p, m.regions), key = p.name + ":" + m.id
        if (!(key in B)) B[key] <- n                                     // what the campaign began with never counts
        if (n == m.regions.len() && B[key] < n && take("mile:" + key)) {
            pay(p, m.gold)
            if (m.units.len() > 0) troops(p, "", m.units)
            tell(p, m.title, m.text + "\n\nYour lords send " + m.gold + " florins" + (m.units.len() > 0 ? " and fresh troops." : "."), "", m.pic)
        } else if (m.near > 0 && n >= m.near && B[key] < m.near && n < m.regions.len() && take("near:" + key)) {
            local left = ""
            foreach (rn in m.regions) if (!holds(p, rn)) left += (left == "" ? "" : ", ") + label(rn)
            tell(p, "Within reach", "You hold " + n + " of the " + m.regions.len() + " cities needed for this goal: " + m.title + ".\n\nStill to take: " + left + ".", "", m.pic)
        }
    }
}

local STEPS = [["byzantium", byzantium], ["bulgaria", bulgaria], ["ghurids", ghurids],
               ["crusades", crusades], ["cities", cities], ["milestones", milestones]]
local function step(q) { foreach (s in STEPS) { try { s[1](q) } catch (e) { log(s[0] + " failed: " + e) } } }

local BOOT = { done = false }
local function boot() {
    if (BOOT.done || !("dlvaInc" in getroottable())) return
    BOOT.done = true
    handlers()
    I().onQuarter(step)
    log("registered")
}
boot()
::events.on("campaignTick", function(...) { if (!BOOT.done) try { boot() } catch (e) { log("boot failed: " + e) } })

::dlva_stories_probe <- function() {
    local bad = 0
    local regs = [CPLE, TARNOVO]
    foreach (m in MILES) { foreach (r in m.regions) regs.append(r); foreach (w in m.who) if (byName(w) == null) { bad++; log("no faction " + w) } }
    foreach (r in regs) if (town(r) == null) { bad++; log("no town for region " + r) }
    foreach (l in [GREEK_REBELS, GREEK_LOYAL, BULGAR_REBELS, BULGAR_ARMY]) foreach (u in l) {
        local i = -1
        try { i = ::units.indexOf(u) } catch (e) {}
        if (i == null || i < 0) { bad++; log("no unit " + u) }
    }
    foreach (k, v in st().flags) log("flag " + k + " = " + v)
    foreach (k, v in st().due) if (v != NEVER) log("waiting " + k + " until " + I().label(v))
    foreach (c in CITIES) { local o = ownerOf(c.rn); log(label(c.rn) + ": " + (o == null ? "-" : I().fname(o) + " (" + faithGroup(o) + ")")) }
    local out = bad + " bad names; now " + I().label(I().quarter())
    log(out)
    return out
}
// Shows a card to the faction that would get it, whatever the date. Throwaway saves only.
::dlva_stories_force <- function(type) {
    local who = { st_latins = "byzantine_empire", st_asen = "byzantine_empire", st_delhi = "ghurids", st_tarain2 = "ghurids" }
    if (!(type in who)) return "unknown card"
    local f = byName(who[type])
    if (f == null) return "no faction"
    card(type, f, "Test: " + type, "Accept or decline to run this story's outcome.", {})
    return I().isPlayer(f) ? "queued: end the turn" : "the AI has answered, see system.log.txt"
}
log("loaded")
