// ============================================================================
// DLVA Stories - the dated 1180 story events of BCBuff 3.0 (Broken Crescent),
// rewritten for DLVA on top of dlva_01_incidents. Nothing here is copied
// script: BCBuff's events are tied to its own map, factions and units, so the
// ideas, dates and prices were kept and the text and logic are new.
//
//   Byzantium    Andronikos and the Latins (1182), his fall (1185); Isaac
//                Komnenos on Cyprus (1184); the Asen revolt that raises the
//                dormant Bulgaria (1185); Trebizond after Constantinople falls
//   Georgia      the Alan marriage (1187) and the Alan inheritance
//   Egypt        Zengid anger (1181), the Yemen expedition, the Nubian truce
//   Makuria      the Banu Kanz (1181), friendship with Jerusalem
//   Khwarazm     Khorasan and Sultan Shah (to 1195), the Kipchak settlers
//   Ghurids      the march on Delhi. India is off the DLVA map, so it is an
//                expedition paid for at home, which returns with the result.
//   Qara Khitai  Church of the East monks, Prester John, the Naimans (1208)
//   Crusades     the kings of 1189, 1228 and 1248 sail if Jerusalem is not in
//                Catholic hands; merchants offer a rebel-held Constantinople
//   Ilkhans      conversion to Islam (from 1295)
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
        try { local r = a.leader.record; r.nameFaction = pf.id; r.shortName = name[0]; if (name[1] != "") r.lastName = name[1] } catch (e) { log("rename failed: " + e) }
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
local CPLE = "Constantinople_Province", TARNOVO = "Tarnovo_Province", TREB = "Trebizond_Province"
local CYPRUS = ["Amathous_Province", "Soloi_Province"]           // Limassol, Kyrenia
local YEMEN = ["Sanaa_Province", "Najran_Province"]
local YEMEN_BASE = ["Zabid_Province", "Aden_Province", "Mocha_Province"]
local KHORASAN = ["Merv_Province", "Nishapur_Province", "Tus_Province", "Sabzevar_Province"]
local TAMAN = "Gorgippia_Province"
local GREEK_REBELS = ["Cavalarii", "Scoutatoi Swordsmen", "Scoutatoi Swordsmen", "Contaratoi", "Contaratoi", "Toxotae", "Toxotae", "SE Spear Militia"]
local GREEK_LOYAL = ["Cavalarii", "Scoutatoi Swordsmen", "Contaratoi", "Contaratoi", "Toxotae"]
local BULGAR_REBELS = ["EE Spear Militia", "Slav Levies", "Slav Levies", "S Peasant Archers", "S Peasant Archers"]
local BULGAR_ARMY = ["NE Bodyguard", "EE Spear Militia", "EE Spear Militia", "Slav Levies", "Slav Levies", "Croat Axemen", "S Peasant Archers", "S Peasant Archers"]
local KIPCHAK_REBELS = ["Turkomans", "Turkomans", "Turkomans", "Turkish Archers", "Turkish Archers", "Kwarizmian Cavalry"]
local STEPPE = ["Turkomans", "Turkomans", "Turkish Archers", "ME Spear Militia"]
local EGYPT_ARMY = ["ME Bodyguard", "Mamluk Archers", "Arab Cavalry", "Saracen Militia", "Saracen Militia", "ME Spear Militia", "Desert Archers", "Desert Archers"]
local NUBIAN = ["Desert Cavalry", "Nubian Spearmen", "Nubian Archers"]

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
    tellAll("The Asen brothers rise", "Peter and Asen have raised the Bulgarians and Vlachs at " + label(TARNOVO) + ". Almost two centuries after Basil II, Bulgaria has a tsar again, and Cuman riders cross the Danube to help him.", TARNOVO, "dlva_story_bulgaria")
    log("Bulgaria alive " + I().alive(b))
    return true
}

// ---------------------------------------------------------------- cards
local function isaacLands(d) {
    local f = F(d), rn = holds(f, CYPRUS[0]) ? CYPRUS[0] : CYPRUS[1]
    setFlag("isaac")
    rebels(rn, "byzantine_empire", ["Isaakios", "Komnenos"], GREEK_REBELS)
    tell(f, "Isaac lands on Cyprus", "With forged letters of appointment and hired soldiers, Isaac Komnenos lands near " + label(rn) + " and calls himself its governor.", rn, "dlva_story_revolt")
}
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
            tell(b, "The Latin quarter burns", "The mob empties the Italian wharves. Trade worth 3,000 florins is gone, and Venice, Genoa and Pisa will remember it. Andronikos enters the city with his troops.", CPLE, "dlva_story_latins", [live("venice"), live("genoa"), live("pisa")])
        },
        decline = function(d) {
            local b = F(d)
            setFlag("andronikos", "rebel")
            rebels(CPLE, "byzantine_empire", ["Andronikos", "Komnenos"], GREEK_REBELS)
            tell(b, "Andronikos marches", "The palace shuts its gates on Andronikos. He answers by leading his Paphlagonian troops against " + label(CPLE) + ".", CPLE, "dlva_story_revolt")
        },
        ai = function(d) { return I().roll100() < 75 }
    })
    // Cyprus
    I().handle("st_isaac", {
        accept = function(d) {
            pay(F(d), -5000)
            later("isaac_again", I().quarter() + 2)
            tell(F(d), "The ransom is paid", "Isaac Komnenos takes the 5,000 florins. Cyprus stays quiet, for now.")
        },
        decline = function(d) { isaacLands(d) },
        ai = function(d) { return false }
    })
    I().handle("st_isaac2", {
        accept = function(d) { pay(F(d), -3000); I().chronicle(I().fname(F(d)) + " bought off Isaac Komnenos for good.") },
        decline = function(d) { isaacLands(d) },
        ai = function(d) { return false }
    })
    I().handle("st_fleet", {
        accept = function(d) {
            local f = F(d)
            if (fieldArmy(f, d.rn, ["Andronikos", "Komnenos"], 40, false, GREEK_LOYAL) == null) return
            pay(f, -4000)
            tell(f, "The fleet sails for Cyprus", "An army has been landed near " + label(d.rn) + ". The rest is up to its general.", d.rn)
        },
        decline = function(d) { I().chronicle("Cyprus was left to the rebels.") },
        ai = function(d) { return money(F(d)) > 12000 }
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
    // Trebizond: first Georgia (is it willing to pay?), then Byzantium
    I().handle("st_treb_geo", {
        accept = function(d) {
            local b = live("byzantine_empire"), g = F(d)
            if (b == null || !holds(b, TREB)) return
            card("st_treb", b, "Georgia asks for Trebizond",
                "Constantinople has fallen and the provinces act alone. Alexios and David Komnenos, grandsons of Andronikos, have found refuge with the Georgian crown. Georgia offers 10,000 florins if you hand it " + label(TREB) + ", to be held by Alexios in its name.\n\nAccept: take the money and give up the city.\nDecline: keep it, and expect Alexios to come for it with an army.", { geo = g.id })
        },
        decline = function(d) { I().chronicle(I().fname(F(d)) + " did not back the Komnenos brothers.") },
        ai = function(d) { return true }
    })
    I().handle("st_treb", {
        accept = function(d) {
            local b = F(d), g = I().factionById(d.geo), s = town(TREB)
            if (g == null || s == null || !I().alive(g) || !holds(b, TREB)) return
            local ok = false
            try { ok = s.changeOwner(g, true) != false } catch (e) { log("Trebizond not handed over: " + e) }
            if (!ok) return
            local m = money(g)
            pay(g, I().isPlayer(g) || m > 10000 ? -10000 : (m > 0 ? -m : 0))     // an AI Georgia never goes into debt for it
            pay(b, 10000)
            stand(b, g, 0.3)
            tellAll("The lords of Trebizond", "Alexios Komnenos holds " + I().townName(s) + " under Georgian protection. The old empire has been paid for its loss.", TREB, "dlva_story_trebizond")
        },
        decline = function(d) {
            rebels(TREB, "byzantine_empire", ["Aleksios", "Komnenos"], GREEK_REBELS)
            tell(F(d), "Alexios Komnenos marches", "Alexios comes for " + label(TREB) + " with exiles and Georgian volunteers.", TREB, "dlva_story_trebizond", [I().factionById(d.geo)])
        },
        ai = function(d) { return I().roll100() < 60 }
    })
    // Georgia and Alania
    I().handle("st_alan", {
        accept = function(d) {
            local g = F(d), a = live("alania")
            if (a == null) return
            stance(g, a, "alliance"); stand(g, a, 0.5)
            later("alan_union", I().quarter() + 6)
            tell(g, "A wedding in Tbilisi", "The house of Bagrationi and the Alan royal house are joined by marriage. Georgia and Alania stand allied.", "", "dlva_story_marriage", [a])
        },
        decline = function(d) { I().chronicle(I().fname(F(d)) + " turned down the Alan marriage.") },
        ai = function(d) { return I().roll100() < 85 }
    })
    I().handle("st_alan_union", {      // the Alan ruler answers
        accept = function(d) {
            local a = F(d), g = I().factionById(d.geo)
            if (g == null || !I().alive(g)) return
            // Which of the two setStance reads as the overlord is not documented, so the result is checked.
            vassalise(g, a)
            stand(g, a, 0.3)
            tell(g, "The Alan inheritance", "The Alan lords accept the Georgian crown as their overlord. They keep their own ruler and towns.", "", "dlva_story_marriage", [a])
        },
        decline = function(d) { I().chronicle("Alania stays Georgia's ally, but takes no overlord.") },
        ai = function(d) { return I().roll100() < 65 }
    })
    // Egypt and the Red Sea
    I().handle("st_yemen", {
        accept = function(d) {
            local f = F(d)
            if (fieldArmy(f, d.rn, ["Muhammad", ""], 35, false, EGYPT_ARMY) == null) { log("no Yemen army, nothing charged"); return }
            pay(f, -6000)
            later("yemen_end", I().quarter() + 16)
            setFlag("yemen", d.rn)
            tell(f, "The army of Yemen", "An expedition has gathered near " + label(d.rn) + ". Take " + label(YEMEN[0]) + " and " + label(YEMEN[1]) + " within four years and the treasury gets its 6,000 florins back.", d.rn)
        },
        decline = function(d) {
            foreach (rn in YEMEN_BASE) if (holds(F(d), rn)) unrest(rn, 3)
            tell(F(d), "Yemen is left to itself", "No army goes south. The Zaydi preachers find willing listeners in your Yemeni towns.", d.rn)
        },
        ai = function(d) { return money(F(d)) > 15000 }
    })
    I().handle("st_nubia", {
        accept = function(d) {
            local e = F(d), m = live("makuria")
            if (m == null) return
            stance(e, m, "peace"); stand(e, m, 0.3); pay(e, 2000)
            tell(e, "The old treaty renewed", "Egypt and Makuria renew the baqt, the truce their ancestors swore. Nubian gifts worth 2,000 florins come down the Nile.", "", "dlva_story_nubia", [m])
        },
        decline = function(d) {
            local e = F(d), m = live("makuria")
            if (m == null) return
            stance(e, m, "war"); stand(e, m, -0.3)
            tell(e, "War on the Nile", "The Nubian envoys are sent home empty-handed. Egypt and Makuria are at war.", "", "dlva_story_nubia", [m])
        },
        ai = function(d) { return I().roll100() < 80 }
    })
    // Makuria
    I().handle("st_kanz", {
        accept = function(d) {
            local m = F(d), e = live("ayyubids")
            troops(m, "Primis_Province", NUBIAN)
            stand(m, e, -0.4)
            tell(m, "Let them settle", "The Banu Kanz make their homes around " + label("Primis_Province") + ", and their warriors join its garrison. Egypt is angry.", "Primis_Province", "dlva_story_nubia", [e])
        },
        decline = function(d) { pay(F(d), 3000); stand(F(d), live("ayyubids"), 0.2); tell(F(d), "Turned back at the border", "The Banu Kanz are sent away. Egypt's thanks arrive quietly: 3,000 florins.") },
        ai = function(d) { return I().roll100() < 50 }
    })
    I().handle("st_brothers", {      // Jerusalem is asked
        accept = function(d) {
            local j = F(d), m = live("makuria")
            if (m == null) return
            stance(j, m, "alliance"); stand(j, m, 0.4)
            troops(m, "Dongola_Province", ["Christian Guard", "Dismounted Christian Guard"])
            tell(j, "Brothers in Christ", "Jerusalem and Makuria stand allied against Egypt. Knights ride south to Dongola.", "", "dlva_story_nubia", [m])
        },
        decline = function(d) { I().chronicle("Jerusalem sent the Nubian envoys home with gifts only.") },
        ai = function(d) { return I().roll100() < 60 }
    })
    // Khwarazm
    I().handle("st_kipchak", {
        accept = function(d) {
            pay(F(d), -3000)
            later("kipchak_grow", I().quarter() + 24)
            troops(F(d), "Urgench_Province", ["Turkomans", "Turkomans", "Turkish Horse Archers", "Turkish Horse Archers"])
            tell(F(d), "The Kipchaks settle", "The warband takes winter quarters by the Oxus, and four companies of horse join your army.", "Urgench_Province", "dlva_story_steppe")
        },
        decline = function(d) { I().chronicle("Khwarazm turned the Kipchak warband away.") },
        ai = function(d) { return money(F(d)) > 6000 }
    })
    I().handle("st_kipchak2", {
        accept = function(d) { pay(F(d), -8000); tell(F(d), "The Kipchaks are paid", "The chiefs take 8,000 florins with good grace. The old nobility saw you give way.") },
        decline = function(d) {
            rebels("Urgench_Province", "", ["", ""], KIPCHAK_REBELS)
            tell(F(d), "The Kipchaks rebel", "The chiefs leave the audience politely. Within weeks their riders are camped outside " + label("Urgench_Province") + ".", "Urgench_Province", "dlva_story_revolt")
        },
        ai = function(d) { return money(F(d)) > 16000 }
    })
    // Ghurids
    I().handle("st_delhi", {
        accept = function(d) {
            pay(F(d), -6000)
            later("tarain1", I().quarter() + 2)
            tell(F(d), "The road to Delhi", "Muizz al-Din rides for the Indus with your money and volunteers. Word will reach you when there is news.", "", "dlva_story_delhi")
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
                tell(F(d), "Victory at Tarain", "The Chahamana army is broken and the road to Delhi is open. Plunder worth 15,000 florins and three companies of veterans come home.", "", "dlva_story_delhi")
            } else tell(F(d), "Lost beyond the Indus", "The second army fares no better than the first. Few come back, and no one speaks of Delhi for a while.", "", "dlva_story_delhi")
        },
        decline = function(d) { I().chronicle("The Ghurids gave up the march on Delhi.") },
        ai = function(d) { return money(F(d)) > 8000 }
    })
    // Qara Khitai
    I().handle("st_naiman", {
        accept = function(d) {
            local k = F(d)
            try { k.religionId = ::game.religionId("nestorian") } catch (e) { log("conversion failed: " + e); return }
            shiftFaith(k, "islam", "nestorian", 15); shiftFaith(k, "tengriism", "nestorian", 30); shiftFaith(k, "pagan", "nestorian", 30)
            troops(k, "DLVA9_East_Samarkand_Region", ["Turkomans", "Turkomans", "Turkish Horse Archers", "Turkish Horse Archers", "Kwarizmian Cavalry"])
            later("prester", I().quarter() + 6); later("kuchlug", I().quarter() + 12)
            tell(k, "The Gurkhan is baptised", "It is done quietly, before a monk and two witnesses. The Naimans swear their oath, and five companies of them ride under your banner.", "", "dlva_story_naiman")
        },
        decline = function(d) { tell(F(d), "The old faith holds", "The monk is thanked. After two days the Naimans ride on to look for another lord.") },
        ai = function(d) { return I().roll100() < 30 }
    })
    // Constantinople for sale
    I().handle("st_merchants", {
        accept = function(d) {
            local j = F(d), s = town(CPLE)
            if (s == null || ownerName(CPLE) != "slave") return
            local ok = false
            try { ok = s.changeOwner(j, true) != false } catch (e) { log("Constantinople not handed over: " + e) }
            if (!ok) return
            pay(j, -20000)
            if (ownerName("Adrianople_Province") == "slave") { try { town("Adrianople_Province").changeOwner(j, true) } catch (e) {} }
            foreach (n in ["byzantine_empire", "bulgaria", "georgia"]) stand(j, live(n), -0.6)
            tellAll("A city bought", "Gold changed hands in a counting house of the Venetian quarter, and by nightfall the banners of Jerusalem flew over " + I().townName(s) + ". The Orthodox world is furious.", CPLE, "dlva_story_latin_city")
        },
        decline = function(d) { I().chronicle("Jerusalem declined to buy Constantinople.") },
        ai = function(d) { return money(F(d)) > 40000 }
    })
    // Ilkhans
    I().handle("st_ilkhan", {
        accept = function(d) {
            local f = F(d)
            try { f.religionId = ::game.religionId("islam") } catch (e) { log("conversion failed: " + e); return }
            shiftFaith(f, "tengriism", "islam", 50)
            tellAll("The Khan embraces Islam", I().fname(f) + " professes the faith of its subjects. Mosques rise where temples stood, and the caliph's old cities breathe easier.", "", "dlva_story_baghdad")
        },
        decline = function(d) { unrestAll(F(d), 1, 6); I().chronicle(I().fname(F(d)) + " kept the faith of the steppe.") },
        ai = function(d) { return I().roll100() < 80 }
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
        tell(b, "The death of Andronikos", "Three years of fear end in the Hippodrome, where the mob that once cheered Andronikos tears him apart. The city will be restless for a while.", CPLE, "dlva_story_revolt")
    }
    // A rebel Andronikos who took the city is overthrown two quarters later.
    if (flag("andronikos") && st().flags.andronikos == "rebel" && q < Q(1187, 0) && ownerName(CPLE) == "slave") {
        if (take("andr_in")) later("andr_out", q + 2)
        if (due("andr_out", q)) {
            try { town(CPLE).changeOwner(b, true) } catch (e) { log("city not returned: " + e) }
            if (ownerName(CPLE) == b.name) {
                troops(b, CPLE, GREEK_LOYAL)
                tell(b, "The death of Andronikos", "Andronikos held " + label(CPLE) + " for one hard season. The people rose, opened the gates, and the city is yours again.", CPLE, "dlva_story_revolt")
            }
        }
    }
    local cy = holds(b, CYPRUS[0]) || holds(b, CYPRUS[1])
    if (win("isaac_warn", q, Q(1184, 0), Q(1185, 1)) && cy && take("isaac_warn"))
        tell(b, "A prisoner in Cilicia", "Isaac Komnenos, the failed governor held by the Armenians, is writing to his relatives for a ransom. He still talks about Cyprus.")
    if (win("isaac", q, Q(1184, 2), Q(1186, 0)) && cy && take("isaac"))
        card("st_isaac", b, "Isaac Komnenos wants Cyprus",
            "His family asks the court to pay 5,000 florins for Isaac's release. Paid, he may retire. Refused, they say, he will come home another way: with mercenaries, by way of Cyprus.\n\nAccept: pay 5,000 florins.\nDecline: pay nothing and trust the garrison.", {})
    if (due("isaac_again", q) && cy)
        card("st_isaac2", b, "Isaac's second demand",
            "Isaac Komnenos writes again. His patience, he explains, needs encouragement.\n\nAccept: pay a last 3,000 florins.\nDecline: refuse, and expect him on Cyprus.", {})
    if (flag("isaac") && q < Q(1196, 0) && !I().done("story:fleet")) {
        foreach (rn in CYPRUS) {
            if (ownerName(rn) != "slave") continue
            if (!take("fleet")) break
            card("st_fleet", b, "Retake Cyprus?",
                label(rn) + " is in Isaac's hands. The admirals can land an army on the island for 4,000 florins.\n\nAccept: pay, and the army lands.\nDecline: leave Cyprus for now.", { rn = rn })
            break
        }
    }
    // Trebizond, once someone other than the rebels holds the capital
    local c = ownerOf(CPLE), g = live("georgia")
    if (g != null && c != null && !isSlave(c) && c.id != b.id && c.id != g.id && holds(b, TREB) && q >= Q(1183, 0) && take("trebizond"))
        card("st_treb_geo", g, "The Komnenos brothers",
            "Constantinople has fallen. Alexios and David Komnenos, raised at your court, ask for help to take " + label(TREB) + ". You can offer its Greek rulers 10,000 florins for the city.\n\nAccept: make the offer. If it is refused, Alexios marches on his own.\nDecline: stay out of it.", {})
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
        tell(b, "Moesia rises after all", "The money is spent and the anger is not. Rebels are camped outside " + label(TARNOVO) + ".", TARNOVO, "dlva_story_revolt")
    }
}
local function caucasus(q) {
    local g = live("georgia"), a = live("alania")
    if (g == null || a == null) return
    if (win("alan_prop", q, Q(1181, 1), Q(1184, 0)) && take("alan_prop"))
        tell(g, "Envoys from Alania", "The Alans, Orthodox horsemen north of the mountains, hint at a marriage between your houses. They would come to terms sooner if " + label(TAMAN) + ", on the Kuban coast, were in Georgian hands. Otherwise they will wait a few years.", TAMAN, "POINTS", [a])
    local ready = (win("alan", q, Q(1182, 0), Q(1194, 0)) && holds(g, TAMAN)) || win("alan", q, Q(1187, 1), Q(1194, 0))
    if (ready && !atWar(g, a) && take("alan"))
        card("st_alan", g, "The Alan marriage",
            "The Alan court offers a prince for a Bagrationi princess.\n\nAccept: the marriage is made and you ally with Alania.\nDecline: send the envoys home.", {})
    if (due("alan_union", q) && !atWar(g, a) && a.settlementCount < g.settlementCount)
        card("st_alan_union", a, "The Georgian crown",
            "Your lords are married into Georgian families and look to Tbilisi for protection.\n\nAccept: take the Georgian ruler as your overlord and keep your lands.\nDecline: stay an ally and nothing more.", { geo = g.id })
}
local function nile(q) {
    local e = live("ayyubids"), m = live("makuria"), j = live("jerusalem")
    if (e != null) {
        if (win("zengid", q, Q(1181, 0), Q(1182, 2)) && take("zengid")) {
            local zs = []
            foreach (n in ["zengids_mosul", "zengids_aleppo"]) { local z = live(n); if (z != null) { zs.append(z); stand(e, z, -0.15) } }
            if (zs.len() > 0) tell(e, "The Zengids curse Saladin", "In Mosul and Aleppo they call Saladin a thief: a servant of Nur al-Din who took his master's lands. They will not forget it.", "", "POINTS", zs)
        }
        local from = ""
        foreach (rn in YEMEN_BASE) if (from == "" && holds(e, rn)) from = rn
        if (win("yemen", q, Q(1181, 3), Q(1184, 0)) && from != "" && !holds(e, YEMEN[0]) && take("yemen"))
            card("st_yemen", e, "The road to Sanaa",
                "Preachers from the highlands call for the Ayyubids to be driven out of Yemen, and the pilgrim road is not safe. Your governors ask for an expedition.\n\nAccept: pay 6,000 florins for an army at " + label(from) + ". Take " + label(YEMEN[0]) + " and " + label(YEMEN[1]) + " within four years and the money comes back.\nDecline: send nobody, and expect unrest in your Yemeni towns.", { rn = from })
        if (flag("yemen") && !I().done("story:yemen_done")) {
            if (holds(e, YEMEN[0]) && holds(e, YEMEN[1]) && take("yemen_done")) {
                pay(e, 6000)
                tell(e, "Yemen is secured", label(YEMEN[0]) + " and " + label(YEMEN[1]) + " are yours and the pilgrims travel safely. The expedition has paid for itself.", YEMEN[0])
            } else if (due("yemen_end", q) && take("yemen_done")) {
                foreach (rn in YEMEN_BASE) if (holds(e, rn)) unrest(rn, 2)
                tell(e, "The Yemen disaster", "Four years and 6,000 florins later, the highlands are still not yours. Your Yemeni towns have noticed.", from)
            }
        }
        if (m != null && win("nubia", q, Q(1182, 3), Q(1186, 0)) && take("nubia"))
            card("st_nubia", e, "Truce with the Nubians",
                "Makuria offers to renew the old truce on the Nile, with gifts.\n\nAccept: peace with Makuria and 2,000 florins.\nDecline: war with Makuria.", {})
    }
    if (m != null && e != null && win("kanz", q, Q(1181, 1), Q(1184, 0)) && holds(m, "Primis_Province") && take("kanz"))
        card("st_kanz", m, "The Banu Kanz ask for refuge",
            "Driven out of Aswan by Saladin's governors, several thousand of the Banu Kanz ask to settle in Nobadia. Egypt would rather you refused, and would pay for it.\n\nAccept: they settle and three companies join you, but Egypt is angry.\nDecline: take 3,000 florins from Egypt.", {})
    if (m != null && j != null && e != null && win("brothers", q, Q(1183, 0), Q(1200, 0)) && (atWar(m, e) || atWar(j, e)) && take("brothers"))
        card("st_brothers", j, "Envoys from Nubia",
            "A Christian king far up the Nile, long cut off by Egypt, offers friendship against the common enemy.\n\nAccept: ally with Makuria and send knights to Dongola.\nDecline: send gifts only.", {})
}
local function persia(q) {
    local k = live("khwarezm"), g = live("ghurids")
    if (k != null) {
        if (win("khorasan", q, Q(1180, 3), Q(1182, 0)) && countHeld(k, KHORASAN) < KHORASAN.len() && take("khorasan")) {
            setFlag("khorasan")
            tell(k, "Two courts in Khwarazm", "Your brother Sultan Shah calls himself the true shah from " + label(KHORASAN[0]) + ". Take " + label(KHORASAN[0]) + ", " + label(KHORASAN[1]) + ", " + label(KHORASAN[2]) + " and " + label(KHORASAN[3]) + " by the end of 1195 and the quarrel is settled.", KHORASAN[0], "dlva_story_steppe")
        }
        if (flag("khorasan") && !I().done("story:khorasan_end")) {
            local n = countHeld(k, KHORASAN)
            if (n == KHORASAN.len() && take("khorasan_end")) {
                pay(k, 8000); troops(k, "Urgench_Province", ["Ghulams", "Dismounted Ghulams", "Kwarizmian Cavalry"])
                tell(k, "Khwarazm is one realm", "From the Oxus to " + label(KHORASAN[1]) + " there is one shah. The lords of Khorasan send 8,000 florins and three companies.", "", "dlva_story_steppe")
            } else if (q > Q(1195, 3) && take("khorasan_end")) {
                unrestAll(k, 2, 6)
                tell(k, "Khwarazm stays divided", "Fifteen years have gone by and Khorasan still has other masters. Your own lords begin to doubt you.")
            } else if (win("khorasan_mid", q, Q(1188, 0), Q(1190, 0)) && take("khorasan_mid"))
                tell(k, n >= 2 ? "Khorasan is coming back" : "Khorasan slips away", "You hold " + n + " of the " + KHORASAN.len() + " cities your brother claimed. The court expects the rest by the end of 1195.", KHORASAN[0])
        }
        if (win("kipchak", q, Q(1183, 1), Q(1187, 0)) && take("kipchak"))
            card("st_kipchak", k, "Riders looking for a lord",
                "A Kipchak warband with its families has been pushed off the steppe and asks for winter quarters by the Oxus.\n\nAccept: pay 3,000 florins. Four companies of horse join you, and in time the settlers will ask for more.\nDecline: turn them away.", {})
        if (due("kipchak_grow", q)) {
            troops(k, "Urgench_Province", ["Turkish Horse Archers", "Turkomans"])
            later("kipchak_ask", q + 40)
            tell(k, "Stronger together", "The Kipchak settlement has grown into a town of tents. Two more companies join your army.", "", "dlva_story_steppe")
        }
        if (due("kipchak_ask", q) && holds(k, "Urgench_Province"))
            card("st_kipchak2", k, "The Kipchaks want their share",
                "Sixteen years of service have taught the Kipchak chiefs what they are worth.\n\nAccept: pay 8,000 florins.\nDecline: refuse, and they rise against you.", {})
    }
    if (g != null) {
        if (win("delhi", q, Q(1190, 2), Q(1194, 0)) && take("delhi"))
            card("st_delhi", g, "The march on Delhi",
                "The elders want peace and governors for your cities. The ghazis want India: Delhi, they say, is three weeks beyond the Indus.\n\nAccept: pay 6,000 florins for Muizz al-Din's army. The campaign is fought beyond the edge of the map.\nDecline: stay home and take 2,000 florins in tolls.", {})
        if (due("tarain1", q)) {
            later("tarain_again", q + 3)
            tell(g, "Defeat at Tarain", "Prithviraj Chauhan of Ajmer met the army at Tarain. Muizz al-Din was carried wounded from the field, and swears he will be back.", "", "dlva_story_delhi")
        }
        if (due("tarain_again", q))
            card("st_tarain2", g, "Back to Tarain",
                "Muizz al-Din cannot forget his defeat, and asks for one more army.\n\nAccept: pay 4,000 florins. The odds are good and the plunder is great.\nDecline: call him home.", {})
        if (flag("delhi") && win("sultanate", q, Q(1206, 1), Q(1212, 0)) && take("sultanate")) {
            pay(g, 5000)
            tell(g, "The Sultanate of Delhi", "Your governor Qutb al-Din Aybak now rules Hindustan in his own name. He sends 5,000 florins as a parting gift.", "", "dlva_story_delhi")
        }
    }
}
local function steppe(q) {
    local k = live("qara_khitai")
    if (k == null) return
    local S = st()
    if (!("qk" in S.baseline)) S.baseline.qk <- k.settlementCount
    if (win("monks", q, Q(1181, 1), Q(1184, 0)) && take("monks"))
        tell(k, "Monks at the Gurkhan's court", "A small community of the Church of the East has settled near your court. They are traders, scribes and doctors, and they ask for nothing.", "", "dlva_story_naiman")
    if (win("latins_east", q, Q(1184, 2), Q(1190, 0)) && take("latins_east"))
        tell(k, "A letter for Prester John", "Priests from the far west have arrived with a letter for a Christian king named Prester John, whom they believe to be you. They are puzzled to hear otherwise.", "", "dlva_story_prester")
    if (win("naiman_news", q, Q(1204, 2), Q(1208, 0)) && take("naiman_news"))
        tell(k, "Driven from the Altai", "Riders bring word that the Mongols have destroyed the Naimans. The survivors, many of them Christians of the eastern church, are moving west.", "", "dlva_story_naiman")
    local grown = q >= Q(1190, 0) && k.settlementCount >= S.baseline.qk + 6
    if ((grown || q >= Q(1208, 1)) && q <= Q(1216, 0) && faith(k) != "nestorian" && take("naiman"))
        card("st_naiman", k, "The Naimans offer their swords",
            "Several thousand Naiman warriors have reached your border with their families and priests. They will serve only a lord of their own faith, and a monk at your court offers to baptise you.\n\nAccept: join the Church of the East. Five companies of Naimans join you.\nDecline: keep your faith, and they ride on.", {})
    if (due("prester", q) && faith(k) == "nestorian") {
        local j = live("jerusalem"), p = live("papal_states")
        stand(k, j, 0.4); stand(k, p, 0.4); pay(k, 3000)
        tell(k, "Prester John is found", "The western priests have returned, sure at last that they have found him. They bring gifts worth 3,000 florins from Christian kings.", "", "dlva_story_prester", [j, p])
    }
    if (due("kuchlug", q)) {
        local rn = "DLVA9_East_Samarkand_Region"
        if (!holds(k, rn)) { local s = capitalOf(k); try { rn = I().region(s.regionId).name } catch (e) {} }
        rebels(rn, "", ["", ""], STEPPE)
        tell(k, "The Naiman rebellion", "Kuchlug, a prince of the Naimans, wants your throne rather than your pay. His followers are camped outside " + label(rn) + ".", rn, "dlva_story_revolt")
    }
}
local KINGS = [
    { id = "c1189", a = Q(1188, 1), b = Q(1190, 2), pic = "dlva_story_barbarossa", title = "The kings take the cross", text = "Frederick Barbarossa, Philip of France and Richard of England swear to win back Jerusalem. The old emperor will march overland and the kings will go by sea." },
    { id = "c1228", a = Q(1227, 1), b = Q(1229, 0), pic = "dlva_story_frederick", title = "The emperor's crusade", text = "Frederick II, in trouble with the Pope for his delays, sails at last for the Holy Land." },
    { id = "c1248", a = Q(1248, 1), b = Q(1250, 0), pic = "dlva_story_louis", title = "The crusade of Saint Louis", text = "Louis of France has kept the vow he made on his sickbed. A fleet is gathering at Aigues-Mortes." }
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
    // Two and a half years of rebel rule in Constantinople, after 1204
    local S = st()
    if (!("cple" in S.baseline)) S.baseline.cple <- -1
    if (ownerName(CPLE) != "slave") S.baseline.cple = -1
    else if (S.baseline.cple < 0) S.baseline.cple = q
    local j = live("jerusalem")
    if (j != null && q >= Q(1204, 1) && S.baseline.cple >= 0 && q - S.baseline.cple >= 10 && take("merchants"))
        card("st_merchants", j, "The Venetians want out",
            "Italian merchants ask for a private audience. Constantinople has been a bad investment, and they can open its gates to the right buyer.\n\nAccept: pay 20,000 florins and take the city. The Orthodox realms will hate you for it.\nDecline: thank them and send them away.", {})
    foreach (n in ["ilkhanate", "mongols"]) {
        local f = live(n)
        if (f == null || faithGroup(f) != "other" || q < Q(1295, 2)) continue
        if (!holds(f, "Baghdad_Province") && !holds(f, "Tabriz_Province")) continue
        if (!take("ilkhan")) continue
        card("st_ilkhan", f, "The faith of your subjects",
            "Most of your subjects are Muslims, and so by now are many of your officers.\n\nAccept: profess Islam.\nDecline: keep the faith of the steppe. Your cities will be restless.", {})
    }
}

// ---------------------------------------------------------------- great cities
local CITIES = [
    { rn = "Constantinople_Province", latin = ["The Queen of Cities has fallen to the Latins", "dlva_story_latin_city"], muslim = ["The walls of Theodosius are breached, and the call to prayer is heard from Hagia Sophia", "dlva_story_fateh"], eastern = ["The Greek liturgy is sung again in Hagia Sophia", "POINTS"] },
    { rn = "Jerusalem_Province", latin = ["The cross stands again over the Dome of the Rock", "dlva_story_barbarossa"], muslim = ["The crescent stands again over the Dome of the Rock", "dlva_story_jerusalem"], eastern = ["The Eastern churches keep the Holy Sepulchre", "POINTS"] },
    { rn = "Baghdad_Province", latin = ["A Christian army holds the city of the caliphs", "POINTS"], muslim = ["The city of the caliphs is in Muslim hands again", "dlva_story_baghdad"], eastern = ["A Christian army holds the city of the caliphs", "POINTS"], other = ["The city of the caliphs is sacked, and the Tigris runs black with the ink of its books", "dlva_story_baghdad"] },
    { rn = "Mecca_Province", latin = ["A Christian army stands in Mecca. The whole Muslim world is in mourning", "dlva_story_mecca"], muslim = ["The holy city is back in Muslim hands", "POINTS"], eastern = ["A Christian army stands in Mecca. The whole Muslim world is in mourning", "dlva_story_mecca"] },
    { rn = "Cairo_Province", latin = ["The richest city on the Nile has fallen to the crusaders", "dlva_story_cairo"], muslim = ["Cairo is in Muslim hands again", "POINTS"], eastern = ["Egypt has a Christian ruler for the first time since the Arab conquest", "dlva_story_cairo"] }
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
// who, notice count (0 = none), reward, regions. Realms that dlva_formables
// already crowns (all Rus, the restored empire, Khwarazm, Iran) are left to it.
local MILES = [
    { id = "byz_anatolia", who = ["byzantine_empire"], near = 5, gold = 8000, title = "Anatolia restored", text = "From Nicaea to Caesarea the old themes are Roman again.", pic = "POINTS", units = ["Cavalarii", "Scoutatoi Swordsmen"],
      regions = ["Iznik_Province", "Izmir_Province", "Antalya_Province", "Sinop_Province", "Ankara_Province", "Konya_Province", "Kayseri_Province"] },
    { id = "byz_syria", who = ["byzantine_empire"], near = 0, gold = 6000, title = "Syria restored", text = "Antioch, Aleppo and Damascus are Roman again, and the patriarch can go home.", pic = "POINTS", units = ["Cavalarii"],
      regions = ["Antioch_Province", "Aleppo_Province", "Damascus_Province"] },
    { id = "byz_egypt", who = ["byzantine_empire"], near = 0, gold = 8000, title = "Egypt restored", text = "Five centuries after Heraclius, the grain of the Nile feeds Constantinople.", pic = "dlva_story_cairo", units = ["Cavalarii"],
      regions = ["Alexandria_Province", "Cairo_Province", "Damietta_Province"] },
    { id = "armenia", who = ["cilicia"], near = 6, gold = 10000, title = "Greater Armenia", text = "Every old capital of Armenia has an Armenian king again, for the first time since the Bagratids.", pic = "dlva_story_armenia", units = [],
      regions = ["Olane_Province", "Van_Province", "Manzikert_Province", "Urfa_Province", "Malatya_Province", "Nakhchivan_Province", "Erzurum_Province", "Sivas_Province", "Diyarbakir_Province", "Yerevan_Province"] },
    { id = "zengid", who = ["zengids_mosul", "zengids_aleppo"], near = 6, gold = 10000, title = "The dream of Nur al-Din", text = "Syria, the coast and the holy cities obey the house of Zengi. The pulpit Nur al-Din had carved for Jerusalem can be put in its place.", pic = "dlva_story_jerusalem", units = ["Sipahi Lancers", "Muslim Swordsmen"],
      regions = ["Jerusalem_Province", "Acre_Province", "Sidon_Province", "Tripolis_Syria_Province", "Antioch_Province", "Aleppo_Province", "Damascus_Province", "Karak_Province", "Medina_Province", "Mecca_Province"] },
    { id = "ayyubid", who = ["ayyubids"], near = 8, gold = 10000, title = "The sultanate of Saladin", text = "From the Nile to the Tigris there is one sultan, and Jerusalem is his.", pic = "dlva_story_jerusalem", units = ["Mamluk Archers", "Mamluks"],
      regions = ["Cairo_Province", "Alexandria_Province", "Damascus_Province", "Jerusalem_Province", "Acre_Province", "Karak_Province", "Sidon_Province", "Tripolis_Syria_Province", "Aleppo_Province", "Urfa_Province", "Mosul_Province"] },
    { id = "outremer", who = ["jerusalem", "antioch", "tripoli"], near = 7, gold = 10000, title = "Does our duty end here?", text = "The Holy Land is safe from the Nile to the Euphrates. Some knights talk of going home.", pic = "dlva_story_barbarossa", units = ["Feudal Knights"],
      regions = ["Jerusalem_Province", "Acre_Province", "Sidon_Province", "Karak_Province", "Tripolis_Syria_Province", "Antioch_Province", "Aleppo_Province", "Damascus_Province", "Urfa_Province", "Alexandria_Province", "Cairo_Province"] },
    { id = "rum", who = ["rum"], near = 7, gold = 10000, title = "The land of the Turk", text = "Every great city of Anatolia opens its gates to the sultan of Konya.", pic = "POINTS", units = ["Sipahi Lancers", "Turkomans"],
      regions = ["Konya_Province", "Ankara_Province", "Kayseri_Province", "Malatya_Province", "Iznik_Province", "Izmir_Province", "Antalya_Province", "Sinop_Province", "Trebizond_Province", "Erzurum_Province"] },
    { id = "kipchak_steppe", who = ["cumans"], near = 4, gold = 8000, title = "Masters of the western steppe", text = "From Kiev to the Terek, no one grazes a horse without the khan's leave.", pic = "dlva_story_steppe", units = ["Kipchak Tribal Horse Archers", "Kipchak Tribal Horse Archers"],
      regions = ["Vicus_Venedae_Province", "Amadoca_Province", "Cariscus_Province", "Melanchlainopolis_Province", "Isondae_Province", "Kalos_Limen_Province", "Panticapaeum_Province"] },
    { id = "volga", who = ["volga_bulgaria"], near = 3, gold = 8000, title = "The Volga is ours", text = "The whole river road from Bulgar to the Caspian and the Sea of Azov pays its toll to you.", pic = "dlva_story_steppe", units = [],
      regions = ["Oudae_Province", "Navaris_Province", "Tanais_Province", "Cercinitis_Province", "Isondae_Province"] },
    { id = "arabia", who = ["hamdanids", "uyunids", "uyunids_qatif", "nabhani", "hejaz", "hadramawt"], near = 7, gold = 10000, title = "Arabia under one lord", text = "From the Gulf to the Red Sea, the tribes and the ports answer to one ruler.", pic = "POINTS", units = [],
      regions = ["Sanaa_Province", "Najran_Province", "Aden_Province", "Zabid_Province", "Mecca_Province", "Medina_Province", "Al_Hasa_Province", "Bahrain_Province", "Hormuz_Province", "Sohar_Province", "Rhegma_Province"] },
    { id = "shirvan", who = ["persians"], near = 0, gold = 5000, title = "Shirvan submits", text = "The Shirvanshah's lands, with their silk and oil, answer to the atabeg.", pic = "POINTS", units = [],
      regions = ["Chadacha_Province", "Derbent_Province"] },
    { id = "fars", who = ["salghurids"], near = 0, gold = 6000, title = "The beginning of an empire?", text = "Isfahan, Hamadan and Kerman, where Seljuk sultans held court, answer to Shiraz.", pic = "POINTS", units = [],
      regions = ["Isfahan_Province", "Hamadan_Province", "Kerman_Province"] },
    { id = "jazira", who = ["abbasids", "persians", "kerman_seljuks"], near = 0, gold = 5000, title = "The Jazira recovered", text = "The cities between the two rivers pay their taxes again.", pic = "POINTS", units = [],
      regions = ["Mosul_Province", "Raqqa_Province", "Urfa_Province", "Diyarbakir_Province"] },
    { id = "fars_region", who = ["abbasids", "kerman_seljuks", "bavandids"], near = 0, gold = 4000, title = "Fars recovered", text = "Shiraz and the old heart of Persia are yours.", pic = "POINTS", units = [],
      regions = ["Shiraz_Province", "Marvdasht_Province", "Fasa_Alt_Province"] },
    { id = "khorasan_region", who = ["abbasids", "persians", "kerman_seljuks", "bavandids"], near = 0, gold = 6000, title = "Khorasan recovered", text = "The great cities of the east are yours again, from Nishapur to Herat.", pic = "POINTS", units = [],
      regions = ["Nishapur_Province", "Tus_Province", "Merv_Province", "Herat_Province"] },
    { id = "jibal_region", who = ["abbasids", "bavandids", "kerman_seljuks"], near = 0, gold = 5000, title = "The plateau is ours", text = "Rayy, Hamadan and Isfahan open their gates.", pic = "POINTS", units = [],
      regions = ["Ray1_Province", "Hamadan_Province", "Isfahan_Province", "Qazvin_Province"] },
    { id = "azerbaijan_region", who = ["bavandids", "kerman_seljuks"], near = 0, gold = 4000, title = "Azerbaijan recovered", text = "The atabegs of Tabriz are finished.", pic = "POINTS", units = [],
      regions = ["Tabriz_Province", "Ardabil_Province", "Zanjan_Province"] },
    { id = "iraq_region", who = ["persians", "kerman_seljuks"], near = 0, gold = 5000, title = "The caliph acknowledges the sultan", text = "As in the days of Tughril Beg, Baghdad's Friday prayer names a sultan beside the caliph.", pic = "dlva_story_baghdad", units = [],
      regions = ["Baghdad_Province", "Hilla_Province", "Basra_Province"] },
    { id = "sham_region", who = ["abbasids"], near = 0, gold = 6000, title = "Syria obeys the caliph", text = "Damascus, Aleppo and Jerusalem pray in the caliph's name, and mean it.", pic = "dlva_story_jerusalem", units = [],
      regions = ["Damascus_Province", "Aleppo_Province", "Jerusalem_Province"] },
    { id = "misr_region", who = ["abbasids"], near = 0, gold = 8000, title = "Egypt returns to the caliphate", text = "The Nile has governors sent from Baghdad, as it did before the Tulunids.", pic = "dlva_story_cairo", units = [],
      regions = ["Cairo_Province", "Alexandria_Province", "Damietta_Province"] },
    { id = "hijaz_region", who = ["abbasids"], near = 0, gold = 5000, title = "Guardian of the holy cities", text = "Mecca and Medina are in the caliph's own keeping.", pic = "POINTS", units = [],
      regions = ["Mecca_Province", "Medina_Province", "Taif_Province"] }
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

local STEPS = [["byzantium", byzantium], ["bulgaria", bulgaria], ["caucasus", caucasus], ["nile", nile], ["persia", persia], ["steppe", steppe],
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
    local regs = [CPLE, TARNOVO, TREB, TAMAN, "Primis_Province", "Dongola_Province", "Urgench_Province", "DLVA9_East_Samarkand_Region", "Adrianople_Province"]
    foreach (l in [CYPRUS, YEMEN, YEMEN_BASE, KHORASAN]) foreach (r in l) regs.append(r)
    foreach (m in MILES) { foreach (r in m.regions) regs.append(r); foreach (w in m.who) if (byName(w) == null) { bad++; log("no faction " + w) } }
    foreach (r in regs) if (town(r) == null) { bad++; log("no town for region " + r) }
    foreach (l in [GREEK_REBELS, GREEK_LOYAL, BULGAR_REBELS, BULGAR_ARMY, KIPCHAK_REBELS, STEPPE, EGYPT_ARMY, NUBIAN]) foreach (u in l) {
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
    local who = { st_latins = "byzantine_empire", st_isaac = "byzantine_empire", st_asen = "byzantine_empire", st_alan = "georgia", st_nubia = "ayyubids",
                  st_kanz = "makuria", st_brothers = "jerusalem", st_kipchak = "khwarezm", st_kipchak2 = "khwarezm", st_delhi = "ghurids", st_tarain2 = "ghurids",
                  st_naiman = "qara_khitai", st_merchants = "jerusalem", st_treb_geo = "georgia" }
    if (!(type in who)) return "unknown card"
    local f = byName(who[type])
    if (f == null) return "no faction"
    card(type, f, "Test: " + type, "Accept or decline to run this story's outcome.", {})
    return I().isPlayer(f) ? "queued: end the turn" : "the AI has answered, see system.log.txt"
}
log("loaded")
