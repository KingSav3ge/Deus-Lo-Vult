// ============================================================================
// DLVA climes - campaigning lords feel the land they fight in (idea from Europa
// Barbarorum II's region-label traits, rebuilt for DLVA on M2EX).
// Each faction turn, every family lord on the map gets a hidden clime label from
// the climate (and mountain ground) of the tile he stands on - DLVA_Clime_Arid,
// _Steppe, _Cold, _Mountain, _Tropical - and loses the others. Lords inside a
// settlement are sheltered and carry no label. EDCT triggers on the labels make a
// lord who campaigns there acclimatised over time (Desert/Steppe/Winter/Mountain/
// Jungle Campaigner, then Veteran). A general commanding a stack in a clime he is
// not used to suffers Hard Country (-1 morale); a veteran of that clime fights on
// Familiar Ground (+1 command, +1 morale). Lords whose culture belongs to a clime
// are born to it and count as acclimatised there.
// Console: sq ::dlva_climes_probe("england")   Log: "[CLIMES]".
// Built by work/claude-ebii-careers-20261209/tools/build_ebii.py (Claude, 2026-12-09).
// ============================================================================

local P = "[CLIMES] "
local function log(m) { try { println(P + m) } catch (e) {} }
local CLIME = { sandy_desert = "arid", rocky_desert = "arid", semi_arid = "arid", steppe = "steppe",
                temperate_coniferous_forest = "cold", highland = "mountain", alpine = "mountain", tropical = "tropical" }
local LABEL = { arid = "DLVA_Clime_Arid", steppe = "DLVA_Clime_Steppe", cold = "DLVA_Clime_Cold", mountain = "DLVA_Clime_Mountain", tropical = "DLVA_Clime_Tropical" }
local ACCLIM = { arid = "DLVA_Acclim_Desert", steppe = "DLVA_Acclim_Steppe", cold = "DLVA_Acclim_Cold", mountain = "DLVA_Acclim_Mountain", tropical = "DLVA_Acclim_Tropical" }
local NATIVE = { middle_eastern = ["arid"], north_african = ["arid"], east_african = ["arid", "tropical"], african = ["tropical", "arid"],
                 steppe = ["steppe", "arid"], northern_european = ["cold"], eastern_european = ["cold", "steppe"], mesoamerican = ["tropical", "mountain"] }
local FACTION_CULTURE = {
    england = "northern_european",
    france = "northern_european",
    holy_roman_empire = "northern_european",
    castile = "southern_european",
    venice = "southern_european",
    sicily = "southern_european",
    lombard_league = "southern_european",
    scotland = "northern_european",
    byzantine_empire = "greek",
    novgorod = "eastern_european",
    almohads = "north_african",
    rum = "middle_eastern",
    ayyubids = "middle_eastern",
    denmark = "northern_european",
    portugal = "southern_european",
    poland = "eastern_european",
    hungary = "eastern_european",
    papal_states = "southern_european",
    mexica = "mesoamerican",
    mongols = "steppe",
    georgia = "greek",
    flanders = "northern_european",
    kyiv = "eastern_european",
    ireland = "northern_european",
    lithuania = "eastern_european",
    teutonic_order = "northern_european",
    jerusalem = "northern_european",
    cilicia = "greek",
    hejaz = "middle_eastern",
    norway = "northern_european",
    antioch = "northern_european",
    apachean = "nativeindian",
    aragon = "southern_european",
    barons_alliance = "northern_european",
    berbers = "north_african",
    bulgaria = "northern_european",
    chichimeca = "mesoamerican",
    cumans = "steppe",
    kalmar_union = "northern_european",
    karaman = "middle_eastern",
    khwarezm = "middle_eastern",
    makuria = "east_african",
    mayans = "mesoamerican",
    miskito = "mesoamerican",
    moscow = "eastern_european",
    persians = "middle_eastern",
    tarascans = "mesoamerican",
    tlaxcalans = "mesoamerican",
    utes = "nativeindian",
    vladimir = "eastern_european",
    wales = "northern_european",
    spain = "northern_european",
    leon = "southern_european",
    navarre = "southern_european",
    timurids = "middle_eastern",
    russia = "eastern_european",
    cahokia = "nativeindian",
    caddo_communities = "nativeindian",
    ancestral_wichita_communities = "nativeindian",
    ancestral_pawnee_communities = "nativeindian",
    ancestral_pueblo_communities = "nativeindian",
    iroquoian_communities = "nativeindian",
    mikmaq_communities = "nativeindian",
    abenaki_communities = "nativeindian",
    taino_chiefdoms = "mesoamerican",
    timucua_communities = "nativeindian",
    sweden = "northern_european",
    cree_communities = "nativeindian",
    ancestral_anishinaabe_communities = "nativeindian",
    ottawa_valley_communities = "nativeindian",
    ancestral_innu_communities = "nativeindian",
    northern_plains_communities = "nativeindian",
    upper_mississippi_communities = "nativeindian",
    cundiboyacense_communities = "mesoamerican",
    sierra_nevada_communities = "mesoamerican",
    sinu_san_jorge_chiefdoms = "mesoamerican",
    marajoara_chiefdoms = "mesoamerican",
    ilkhanate = "middle_eastern",
    bohemia = "eastern_european",
    serbia = "greek",
    bosnia = "eastern_european",
    brittany = "northern_european",
    toulouse = "southern_european",
    genoa = "southern_european",
    florence = "southern_european",
    pisa = "southern_european",
    siena = "southern_european",
    iceland = "northern_european",
    abbasids = "middle_eastern",
    zengids_aleppo = "middle_eastern",
    zengids_mosul = "middle_eastern",
    tripoli = "northern_european",
    qara_khitai = "steppe",
    ghurids = "middle_eastern",
    volga_bulgaria = "steppe",
    zagwe = "east_african",
    kanem = "african",
    halych = "eastern_european",
    polotsk = "eastern_european",
    smolensk = "eastern_european",
    volhynia = "eastern_european",
    chernihiv = "eastern_european",
    ryazan = "eastern_european",
    salghurids = "middle_eastern",
    kerman_seljuks = "middle_eastern",
    ahlatshahs = "middle_eastern",
    bavandids = "middle_eastern",
    shirvan = "middle_eastern",
    kilwa = "east_african",
    ghana = "african",
    pomerania = "eastern_european",
    thomond = "northern_european",
    desmond = "northern_european",
    austria = "northern_european",
    cenel_neogain = "northern_european",
    carinthia = "northern_european",
    hainaut = "northern_european",
    sinjar = "middle_eastern",
    saltuqids = "middle_eastern",
    mengujekids = "middle_eastern",
    inalids = "middle_eastern",
    derbent = "middle_eastern",
    ahmadilis = "middle_eastern",
    khuzestan = "middle_eastern",
    yazd = "middle_eastern",
    kish = "middle_eastern",
    hormuz = "middle_eastern",
    nishapur = "middle_eastern",
    sultan_shah = "steppe",
    uyunids = "middle_eastern",
    uyunids_qatif = "middle_eastern",
    nabhani = "middle_eastern",
    hadramawt = "middle_eastern",
    hamdanids = "middle_eastern",
    alania = "greek",
    turov_pinsk = "eastern_european",
    pereyaslavl = "eastern_european",
    ancona = "southern_european",
    fezzan = "north_african",
    gao = "african",
    soso = "african",
    kano = "african",
    ife = "african",
    benin = "african",
    daju = "african",
    mixtec = "mesoamerican",
    tututepec = "mesoamerican",
    zapotecs = "mesoamerican",
    culhuacan = "mesoamerican",
    cholula = "mesoamerican",
    mayapan = "mesoamerican",
    cihuatan = "mesoamerican",
    etowah = "nativeindian",
    moundville = "nativeindian",
    santarem = "nativeindian",
    norse_greenland = "northern_european",
    duklja = "greek",
    estonians = "eastern_european",
    semigallians = "eastern_european",
    prussians = "eastern_european",
    perm = "eastern_european",
    mordvins = "eastern_european",
    damot = "east_african",
    shewa = "east_african",
    manden = "african",
    djenne = "african",
    champagne = "northern_european",
    savoy = "southern_european",
    wanka = "mesoamerican",
    cajamarca = "mesoamerican",
    burgundy = "northern_european",
    montferrat = "southern_european",
    brandenburg = "northern_european",
    chimor = "mesoamerican",
    usa = "northern_european",
    mexico = "southern_european",
    brazil = "southern_european",
    gran_colombia = "southern_european",
    central_america = "southern_european",
    haiti = "northern_european",
    new_spain = "southern_european",
    peru = "southern_european",
    north_america_colony = "northern_european",
    west_indies_colony = "southern_european",
    new_granada = "southern_european",
    brazil_colony = "southern_european",
    upemba_communities = "african",
    mowachaht_yuquot = "nativeindian",
    igbo_ukwu_communities = "african",
    ntusi_communities = "african",
    haida_communities = "nativeindian",
    musqueam_communities = "nativeindian",
    aztalan_communities = "nativeindian",
    guayabo_communities = "mesoamerican",
    upper_xingu_communities = "nativeindian",
    ghaznavids = "middle_eastern",
    soomras = "middle_eastern",
    chaulukyas = "middle_eastern",
    kashmir = "middle_eastern",
    qocho = "steppe",
    naimans = "steppe"
}
local NAMES = {}

local function climateName(i) {
    if (i in NAMES) return NAMES[i]
    local n = ""
    try { n = ::game.climateName(i) } catch (e) {}
    NAMES[i] <- n
    return n
}
local function mountainGround(g) {
    try { return g == ::Enum.StrategyGroundType.lowMountains || g == ::Enum.StrategyGroundType.highMountains } catch (e) { return false }
}
local function climeAt(x, y) {
    local t = null
    try { t = ::stratMap.tile(x, y) } catch (e) {}
    if (t == null) return null
    local g = -1
    try { g = t.groundType } catch (e) {}
    if (mountainGround(g)) return "mountain"
    local ci = -1
    try { ci = t.climate } catch (e) {}
    local n = climateName(ci)
    return (n in CLIME) ? CLIME[n] : null
}
local function tl(r, t) { try { local v = r.traitLevel(t); return v == null ? 0 : v } catch (e) { return 0 } }
local function setTrait(r, t, want) {
    local have = tl(r, t) > 0
    if (want && !have) try { r.addTrait(t, 1) } catch (e) {}
    else if (!want && have) try { r.removeTrait(t) } catch (e) {}
}

local function factionTurn(f) {
    local fn = ""
    try { fn = f.name } catch (e) {}
    local native = (fn in FACTION_CULTURE && FACTION_CULTURE[fn] in NATIVE) ? NATIVE[FACTION_CULTURE[fn]] : []
    local n = 0
    try { n = f.characterCount } catch (e) {}
    for (local i = 0; i < n; i++) {
        local c = null
        try { c = f.character(i) } catch (e) {}
        if (c == null) continue
        local tn = ""
        try { tn = c.typeName } catch (e) {}
        if (tn != "named character") continue
        local r = null
        try { r = c.record } catch (e) {}
        if (r == null) continue
        local child = false
        try { child = r.isChild } catch (e) {}
        if (child) continue
        local inTown = false
        try { inTown = c.settlement != null } catch (e) {}
        local cl = null
        if (!inTown) try { cl = climeAt(c.x, c.y) } catch (e) {}
        foreach (k, lab in LABEL) setTrait(r, lab, cl == k)
        foreach (k in native) if (tl(r, ACCLIM[k]) < 1) try { r.addTrait(ACCLIM[k], 1) } catch (e) {}
        local cmd = false
        try { cmd = c.army != null } catch (e) {}
        local a = (cl == null) ? -1 : tl(r, ACCLIM[cl])
        setTrait(r, "DLVA_Clime_Familiar", cmd && a >= 2)
        setTrait(r, "DLVA_Clime_Hardship", cmd && a == 0)
    }
}

::events.on("FactionTurnStart", function(e) {
    local f = null
    try { f = e.faction } catch (x) {}
    if (f != null) try { factionTurn(f) } catch (x) { log("turn: " + x) }
})
::dlva_climes_probe <- function(name) {
    local c = null
    try { c = ::Campaign.current() } catch (e) {}
    if (c == null) return
    local f = c.factionByName(name); if (f == null) { log("no faction " + name); return }
    for (local i = 0; i < f.characterCount; i++) {
        local ch = f.character(i)
        try { log(ch.record.fullName + " @" + ch.x + "," + ch.y + " clime " + climeAt(ch.x, ch.y) + " climate " + climateName(::stratMap.tile(ch.x, ch.y).climate)) } catch (e) {}
    }
}
log("loaded")
