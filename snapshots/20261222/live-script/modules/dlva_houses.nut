// ============================================================================
// DLVA noble houses (Claude, 2026-12-15; idea from Bellum Crucis 7 by the MTW
// Italia team, written new for DLVA).
// Every realm with a known ruling family in 1180 has a house trait,
// DLVA_House_<house> in export_descr_character_traits. At the first quarter of
// a campaign this script gives the trait (level 1) to every living man of the
// faction's family tree. After that the EDCT passes it from father to son when
// the son comes of age. Each quarter the men who share the ruler's house hold
// level 2, the Ruling House; a man whose house loses the throne drops to
// level 1. A son-in-law who takes the throne brings his own house, or none.
// It also opens the monastic orders founded after 1180 (Franciscans 1209,
// Dominicans 1216) by setting event counter dlva_order_<order>_open once the
// calendar year is reached, so the dates hold at any number of turns a year.
// Console: sq ::dlva_houses_probe("england")   Log: "[HOUSES]".
// State: ::persistent.dlvaInc.ns.houses
// Built by work/claude-bc7-characters-20261215/tools/build.py.
// ============================================================================

local P = "[HOUSES] "
local function log(m) { try { println(P + m) } catch (e) {} }

local FACTION_HOUSE = {
    england = "plantagenet",
    brittany = "plantagenet",
    jerusalem = "plantagenet",
    france = "capet",
    burgundy = "burgundy",
    portugal = "burgundy",
    castile = "ivrea",
    leon = "ivrea",
    aragon = "barcelona",
    navarre = "jimenez",
    holy_roman_empire = "hohenstaufen",
    austria = "babenberg",
    carinthia = "sponheim",
    brandenburg = "ascania",
    flanders = "alsace",
    hainaut = "hainaut",
    champagne = "blois",
    savoy = "savoy",
    montferrat = "aleramici",
    lombard_league = "este",
    sicily = "hauteville",
    antioch = "poitiers",
    toulouse = "saint_gilles",
    tripoli = "saint_gilles",
    scotland = "dunkeld",
    wales = "dinefwr",
    ireland = "ua_conchobhair",
    thomond = "ua_briain",
    desmond = "mac_carthaigh",
    cenel_neogain = "mac_lochlainn",
    denmark = "estridsen",
    sweden = "eric",
    norway = "gille",
    iceland = "oddaverjar",
    hungary = "arpad",
    poland = "piast",
    bohemia = "premyslid",
    pomerania = "griffin",
    serbia = "nemanjic",
    duklja = "vojislavljevic",
    bosnia = "kulinic",
    byzantine_empire = "komnenos",
    cilicia = "rubenids",
    georgia = "bagrationi",
    novgorod = "rostislavichi",
    smolensk = "rostislavichi",
    vladimir = "yurievichi",
    pereyaslavl = "yurievichi",
    kyiv = "olgovichi",
    chernihiv = "olgovichi",
    ryazan = "ryazan",
    polotsk = "vseslavichi",
    volhynia = "izyaslavichi",
    turov_pinsk = "izyaslavichi",
    halych = "galician_rostislavichi",
    abbasids = "abbasid",
    ayyubids = "ayyubid",
    zengids_aleppo = "zengid",
    zengids_mosul = "zengid",
    sinjar = "zengid",
    rum = "seljuk",
    kerman_seljuks = "seljuk",
    khwarezm = "anushteginid",
    sultan_shah = "anushteginid",
    persians = "eldiguzid",
    ahmadilis = "ahmadili",
    salghurids = "salghurid",
    saltuqids = "saltukid",
    mengujekids = "mengujekid",
    inalids = "artuqid",
    ahlatshahs = "shah_armen",
    ghurids = "shansabani",
    qara_khitai = "yelu",
    bavandids = "bavandid",
    shirvan = "kasranid",
    almohads = "mumin",
    berbers = "ghaniya",
    hejaz = "hashemite",
    uyunids = "uyunid",
    uyunids_qatif = "uyunid",
    nabhani = "nabhani",
    hamdanids = "hamdani",
    kanem = "sayfawa",
    zagwe = "zagwe",
    manden = "keita",
    kilwa = "shirazi"
}
local HOUSES = [
    "plantagenet",
    "capet",
    "burgundy",
    "ivrea",
    "barcelona",
    "jimenez",
    "hohenstaufen",
    "babenberg",
    "sponheim",
    "ascania",
    "alsace",
    "hainaut",
    "blois",
    "savoy",
    "aleramici",
    "este",
    "hauteville",
    "poitiers",
    "saint_gilles",
    "dunkeld",
    "dinefwr",
    "ua_conchobhair",
    "ua_briain",
    "mac_carthaigh",
    "mac_lochlainn",
    "estridsen",
    "eric",
    "gille",
    "oddaverjar",
    "arpad",
    "piast",
    "premyslid",
    "griffin",
    "nemanjic",
    "vojislavljevic",
    "kulinic",
    "komnenos",
    "rubenids",
    "bagrationi",
    "rostislavichi",
    "yurievichi",
    "olgovichi",
    "vseslavichi",
    "izyaslavichi",
    "galician_rostislavichi",
    "ryazan",
    "abbasid",
    "ayyubid",
    "zengid",
    "seljuk",
    "anushteginid",
    "eldiguzid",
    "ahmadili",
    "salghurid",
    "saltukid",
    "mengujekid",
    "artuqid",
    "shah_armen",
    "shansabani",
    "yelu",
    "bavandid",
    "kasranid",
    "mumin",
    "ghaniya",
    "hashemite",
    "uyunid",
    "nabhani",
    "hamdani",
    "sayfawa",
    "zagwe",
    "keita",
    "shirazi"
]

// event counter, calendar year it is set in
local OPENS = [
    ["dlva_order_franciscan_open", 1209],
    ["dlva_order_dominican_open", 1216]
]

local function I() { return ::dlvaInc }
local function st() { return I().store("houses", { seeded = {} }) }
local function fname(f) { try { return f.name } catch (e) { return "" } }
local function trait(h) { return "DLVA_House_" + h }
local function lvl(r, t) { try { local v = r.traitLevel(t); return v == null ? 0 : v } catch (e) { return 0 } }
local function living(r) { try { return r != null && r.isAlive } catch (e) { return false } }
local function man(r) { try { return r.isMale } catch (e) { return false } }
local function kin(r) { try { return r.isFamilyMember } catch (e) { return false } }
local function records(f) {
    local out = [], n = 0
    try { n = f.characterRecordCount } catch (e) {}
    for (local i = 0; i < n; i++) {
        local r = null
        try { r = f.characterRecord(i) } catch (e) {}
        if (living(r) && man(r)) out.append(r)
    }
    return out
}
local function houseOf(r, first) {
    if (first != null && lvl(r, trait(first)) > 0) return first
    foreach (h in HOUSES) if (lvl(r, trait(h)) > 0) return h
    return null
}
local function seed(f, h) {
    local n = 0
    foreach (r in records(f)) {
        if (!kin(r) || houseOf(r, h) != null) continue
        local ok = false
        try { ok = r.addTrait(trait(h), 1) } catch (e) {}
        if (ok) n++
    }
    return n
}
local function rule(f, h) {
    local lead = null
    try { lead = f.leader } catch (e) {}
    local ruling = living(lead) ? houseOf(lead, h) : null
    foreach (r in records(f)) {
        local mine = houseOf(r, ruling != null ? ruling : h)
        if (mine == null) continue
        local want = mine == ruling ? 2 : 1
        if (lvl(r, trait(mine)) != want) try { r.addTrait(trait(mine), want) } catch (e) {}
    }
}
local function counter(n) { try { local v = ::game.eventCounter(n); return v == null ? 0 : v } catch (e) { return 0 } }
local function opens(q) {
    local year = q / 4
    foreach (o in OPENS) {
        if (year < o[1] || counter(o[0]) > 0) continue
        local ok = false
        try { ::game.setEventCounter(o[0], 1); ok = true } catch (e) {}
        if (!ok) try { ::Campaign.current().setEventCounter(o[0], 1); ok = true } catch (e) {}
        log(o[0] + (ok ? " set in " + year : " could not be set"))
    }
}
local function step(q) {
    try { opens(q) } catch (e) { log("opens: " + e) }
    local s = st()
    foreach (f in I().factions()) {
        local n = fname(f)
        if (!(n in FACTION_HOUSE)) continue
        local h = FACTION_HOUSE[n]
        try {
            if (!(n in s.seeded)) { s.seeded[n] <- q; local k = seed(f, h); if (k > 0) log(n + ": " + k + " of the house of " + h) }
            rule(f, h)
        } catch (e) { log(n + ": " + e) }
    }
}

local BOOT = { done = false }
local function boot() {
    if (BOOT.done || !("dlvaInc" in getroottable())) return
    BOOT.done = true
    I().onQuarter(step)
    log("registered, " + HOUSES.len() + " houses")
}
boot()
::events.on("campaignTick", function(...) { if (!BOOT.done) try { boot() } catch (e) { log("boot failed: " + e) } })

::dlva_houses_probe <- function(name) {
    local f = null
    foreach (x in I().factions()) if (fname(x) == name) f = x
    if (f == null) { log("no faction " + name); return }
    local h = (name in FACTION_HOUSE) ? FACTION_HOUSE[name] : null
    foreach (r in records(f)) {
        local mine = houseOf(r, h)
        try { log(r.fullName + ": " + (mine == null ? "no house" : mine + " " + lvl(r, trait(mine)))) } catch (e) {}
    }
}
log("loaded")
