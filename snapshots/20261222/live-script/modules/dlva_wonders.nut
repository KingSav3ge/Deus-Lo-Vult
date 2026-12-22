// ============================================================================
// DLVA Wonders - the first time one of the player's family earns a "saw a
// natural wonder" trait (DLVA_Saw_*, given by export_descr_character_traits),
// the court hears of it and the painting is shown. Each wonder fires once per
// save. Display only: the trait itself carries the effect.
// Console: sq ::dlva_wonders_probe()          what has been seen
//          sq ::dlva_wonders_show("Etna")     show one painting now
// Log: "[WONDER]".
// ============================================================================

local P = "[WONDER] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function I() { return ::dlvaInc }

// trait suffix: picture, title, text
local WONDERS = {
    Etna = { pic = "dlva_nat_etna", title = "The fire mountain", text = "Smoke by day and fire by night stand over Sicily. The people there say King Arthur sleeps beneath it." },
    Causeway = { pic = "dlva_nat_giants_causeway", title = "The Giant's Causeway", text = "Forty thousand pillars of stone run down into the northern sea, fitted as close as paving." },
    Cliffs = { pic = "dlva_nat_white_cliffs", title = "The White Cliffs", text = "A wall of chalk faces the Frankish shore. Sailors look for it before they look for England." },
    Pillars = { pic = "dlva_nat_gibraltar", title = "The Pillars of Hercules", text = "Two mountains guard the strait where the Middle Sea ends and the Ocean begins." },
    Alps = { pic = "dlva_nat_matterhorn", title = "The High Alps", text = "A white horn of rock stands above the passes into Italy, and no man has climbed it." },
    Fjord = { pic = "dlva_nat_geirangerfjord", title = "The Great Fjords", text = "Black water lies under walls of rock, and farms cling to ledges that no road can reach." },
    IronGates = { pic = "dlva_nat_iron_gates", title = "The Iron Gates", text = "Here the Danube forces its way between the mountains, and every boatman says a prayer." },
    Olympus = { pic = "dlva_nat_olympus", title = "Mount Olympus", text = "Cloud still covers the seat of the old gods, though nobody brings them offerings now." },
    Cappadocia = { pic = "dlva_nat_cappadocia", title = "The Rock Churches", text = "Whole towns and painted chapels are cut into cones of soft stone." },
    Ararat = { pic = "dlva_nat_ararat", title = "Mount Ararat", text = "The Armenians point to the snow at the top and say that the Ark is there still." },
    DeadSea = { pic = "dlva_nat_dead_sea", title = "The Dead Sea", text = "Nothing lives in it, and a man who lies down on the water cannot sink." },
    Sinai = { pic = "dlva_nat_sinai", title = "Mount Sinai", text = "Monks keep their lamps burning at the foot of the mountain where Moses received the Law." },
    Damavand = { pic = "dlva_nat_damavand", title = "Mount Damavand", text = "The peak smokes. The Persians say a tyrant lies chained inside it until the end of days." },
    BlueNile = { pic = "dlva_nat_blue_nile_falls", title = "The Smoking Waters", text = "The falls are heard long before they are seen, and the spray rises like the smoke of a burning town." },
    Kilimanjaro = { pic = "dlva_nat_kilimanjaro", title = "Kilimanjaro", text = "Snow lies on a mountain above plains so hot that the air shakes." },
    Niagara = { pic = "dlva_nat_niagara", title = "The Thunder of Waters", text = "A whole lake falls over the edge of the land, and the ground trembles beneath it." },
    Canyon = { pic = "POINTS", title = "The Great Canyon", text = "The red earth opens into a gulf a day's climb deep, with a river like a thread at the bottom." },
    AngelFalls = { pic = "dlva_nat_angel_falls", title = "The Falls of the Table Mountains", text = "A river drops out of the clouds and turns to mist before it lands." },
    Waters = { pic = "dlva_nat_meeting_waters", title = "The Meeting of the Waters", text = "A black river and a brown one run side by side for hours without mixing." },
    Yellowstone = { pic = "dlva_nat_kailash", title = "The Snow Jewel", text = "Pilgrims of four faiths walk around this mountain, and none of them will set foot on it." },
    Kilauea = { pic = "dlva_nat_pamukkale", title = "The Cotton Castle", text = "Warm water has built white terraces down the hillside below the ruins of Hierapolis." }
}

local function nameOf(c, r) {
    foreach (o in [r, c]) foreach (k in ["fullName", "displayName", "name"]) {
        try { local v = o[k]; if (v != null && v != "") return v.tostring() } catch (e) {}
    }
    return "One of your family"
}
local function reveal(p, who, w) {
    I().news(w.title, who + " has come home from the road with a tale to tell.\n\n" + w.text, [p.id], -1, w.pic)
}
local function step(q) {
    local p = I().player()
    if (p == null || !I().alive(p)) return
    local n = 0
    try { n = p.characterCount } catch (e) { return }
    for (local i = 0; i < n; i++) {
        local c = null, r = null
        try { c = p.character(i); r = c.record } catch (e) {}
        if (r == null) continue
        foreach (key, w in WONDERS) {
            if (I().done("wonder:" + key)) continue
            local lv = 0
            try { lv = r.traitLevel("DLVA_Saw_" + key) } catch (e) {}
            if (lv == null || lv < 1) continue
            if (I().once("wonder:" + key)) { reveal(p, nameOf(c, r), w); return }     // one a season
        }
    }
}

local BOOT = { done = false }
local function boot() {
    if (BOOT.done || !("dlvaInc" in getroottable())) return
    BOOT.done = true
    I().onQuarter(step)
    log("registered, " + WONDERS.len() + " wonders")
}
boot()
::events.on("campaignTick", function(...) { if (!BOOT.done) try { boot() } catch (e) { log("boot failed: " + e) } })

::dlva_wonders_probe <- function() {
    local seen = 0
    foreach (key, w in WONDERS) if (I().done("wonder:" + key)) { seen++; log("seen " + key) }
    return seen + " of " + WONDERS.len() + " wonders seen"
}
::dlva_wonders_show <- function(key) {
    if (!(key in WONDERS)) return "unknown wonder"
    local p = I().player()
    if (p == null) return "no player"
    reveal(p, "A traveller", WONDERS[key])
    return "shown"
}
log("loaded")
