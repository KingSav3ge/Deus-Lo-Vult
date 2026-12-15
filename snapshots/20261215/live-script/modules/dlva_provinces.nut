// ============================================================================
// DLVA provincial great offices - one great office per historic province, held
// for the faction that holds the province's key city (idea from Europa Barbarorum
// II's Strategeia and Rector Provinciae offices, rebuilt for DLVA on M2EX).
// Records are dlva_province_<key settlement> (Type dlva_province). Each faction
// turn: an office whose key city the faction has lost is taken back; a vacant
// office goes to the lord governing the key city (not the ruler or heir). Its
// name follows the holder's culture group: Duke of Normandy, Strategos of
// Macedonia, Wali of Lower Egypt, Atabeg of Jazira, Knyaz of Smolensk ...
// EDCT: a Chancellor holding a great office may rise to Lord Palatine.
// Console: sq ::dlva_provinces_probe("england")   Log: "[PROVINCES]".
// Built by work/claude-ebii-careers-20261209/tools/build_ebii.py (Claude, 2026-12-09).
// ============================================================================

local P = "[PROVINCES] "
local function log(m) { try { println(P + m) } catch (e) {} }
local LIMIT = 20
local PROV = [
    ["York", "Northumbria"],
    ["Winchester", "Wessex"],
    ["Lincoln", "Mercia"],
    ["Dublin", "Leinster"],
    ["Wexford", "Munster"],
    ["Edinburgh", "Lothian"],
    ["Rouen", "Normandy"],
    ["Bordeaux", "Aquitaine"],
    ["Toulouse", "Toulouse"],
    ["Rennes", "Brittany"],
    ["Dijon", "Burgundy"],
    ["Naix", "Champagne"],
    ["Bruges", "Flanders"],
    ["Marseille", "Provence"],
    ["Lyon", "Lyonnais"],
    ["Mersovium", "Saxony"],
    ["Passau", "Bavaria"],
    ["Devona_Gaul", "Swabia"],
    ["Durovigutum", "Franconia"],
    ["Metz", "Lotharingia"],
    ["New_City20", "Lower Lorraine"],
    ["Linz", "Austria"],
    ["Mainz", "Rhineland"],
    ["Nijmegen", "Westphalia"],
    ["Brandenburg", "Brandenburg"],
    ["Aregelia", "Meissen"],
    ["Hamburg", "Holstein"],
    ["Brno", "Moravia"],
    ["Wroclaw", "Silesia"],
    ["Milan", "Lombardy"],
    ["Florence", "Tuscany"],
    ["Bari", "Apulia"],
    ["Cosenza", "Calabria"],
    ["Palermo", "Sicily"],
    ["Naples", "Campania"],
    ["Bologna", "Romagna"],
    ["Cagliari", "Sardinia"],
    ["Seville", "Andalusia"],
    ["Granada", "Granada"],
    ["Valencia", "Valencia"],
    ["Cartagena", "Murcia"],
    ["DLVA9_Islands_Cape_Verde_Centre", "Galicia"],
    ["Badajoz", "Extremadura"],
    ["Barcelona", "Catalonia"],
    ["Toledo", "New Castile"],
    ["Lund", "Scania"],
    ["Roskilde", "Zealand"],
    ["Uppsala", "Uppland"],
    ["Linkoping", "Gotaland"],
    ["Krakow", "Lesser Poland"],
    ["Poznan", "Greater Poland"],
    ["Calisia", "Masovia"],
    ["Stettin", "Pomerania"],
    ["Alba_Iulia", "Transylvania"],
    ["Zagreb", "Slavonia"],
    ["Split", "Dalmatia"],
    ["Vicus_Venedae", "Kiev"],
    ["Gerrhos", "Chernigov"],
    ["Bulanes_Kome", "Galicia-Volhynia"],
    ["Agathyrsi_Kome", "Vladimir-Suzdal"],
    ["Savari_Kome", "Smolensk"],
    ["Stadt_320_settlement", "Polotsk"],
    ["Melanchlainopolis", "Ryazan"],
    ["Novgorod", "Novgorod"],
    ["Pskov", "Pskov"],
    ["Adrianople", "Thrace"],
    ["Thessalonica", "Macedonia"],
    ["Athens", "Hellas"],
    ["Corinth", "Peloponnese"],
    ["Candia", "Crete"],
    ["Sinop", "Paphlagonia"],
    ["Izmir", "Thrakesion"],
    ["Iznik", "Opsikion"],
    ["Trebizond", "Chaldia"],
    ["Amathous", "Cyprus"],
    ["Tarnovo", "Bulgaria"],
    ["Ras", "Raska"],
    ["Durres", "Albania"],
    ["Kayseri", "Cappadocia"],
    ["Sivas", "Sebasteia"],
    ["Malatya", "Melitene"],
    ["Olane", "Armenia"],
    ["Tbilisi", "Kartli"],
    ["Derbent", "Shirvan"],
    ["Konya", "Lycaonia"],
    ["Damascus", "Syria"],
    ["Aleppo", "Aleppo"],
    ["Antioch", "Antioch"],
    ["Urfa", "Edessa"],
    ["Tripolis", "Tripoli"],
    ["Mosul", "Jazira"],
    ["Baghdad", "Iraq"],
    ["Basra", "Basra"],
    ["Acre", "Galilee"],
    ["Karak", "Oultrejordain"],
    ["Diyarbakir", "Diyar Bakr"],
    ["Alexandria", "Lower Egypt"],
    ["Luxor", "Upper Egypt"],
    ["Mecca", "Hejaz"],
    ["Sanaa", "Yemen"],
    ["Al_Hasa", "Bahrain"],
    ["Sohar", "Oman"],
    ["Tunis", "Ifriqiya"],
    ["Tripoli", "Tripolitania"],
    ["Volubilis", "Fez"],
    ["Dorath", "Marrakesh"],
    ["Altava", "Tlemcen"],
    ["Thalubath", "Tafilalt"],
    ["Dongola", "Nubia"],
    ["Axum", "Tigray"],
    ["Ischeri", "Kanem"],
    ["Nigira", "Songhai"],
    ["Tabriz", "Azerbaijan"],
    ["Hamadan", "Jibal"],
    ["Shiraz", "Fars"],
    ["Kerman", "Kerman"],
    ["Nishapur", "Khorasan"],
    ["Herat", "Herat"],
    ["Urgench", "Khwarazm"],
    ["DLVA9_East_Samarkand_Centre", "Transoxiana"],
    ["DLVA9_East_Balkh_Centre", "Tokharistan"],
    ["Hormuz", "Hormuz"]
]
local WORD = {
    african = "Lord",
    andes = "Apu",
    armenian = "Ishkhan",
    baltic = "Kunigas",
    cacique = "Cacique",
    caucasus = "Eristavi",
    central = "Voivode",
    ethiopian = "Ras",
    greek = "Strategos",
    indian = "Dandanayaka",
    latin = "Duke",
    maghreb = "Wali",
    maya = "Halach Uinic",
    mexica = "Tlatoani",
    mound = "Great Sun",
    muslim = "Wali",
    native = "Sachem",
    nordic = "Jarl",
    nubian = "Eparch",
    rus = "Knyaz",
    sahel = "Farba",
    south_slav = "Knez",
    steppe = "Noyan",
    turkic = "Atabeg"
}
local FACTION_GROUP = {
    england = "latin",
    france = "latin",
    holy_roman_empire = "latin",
    castile = "latin",
    venice = "latin",
    sicily = "latin",
    lombard_league = "latin",
    scotland = "latin",
    byzantine_empire = "greek",
    novgorod = "rus",
    almohads = "maghreb",
    rum = "turkic",
    ayyubids = "muslim",
    denmark = "nordic",
    portugal = "latin",
    poland = "central",
    hungary = "central",
    papal_states = "latin",
    mexica = "mexica",
    mongols = "steppe",
    georgia = "caucasus",
    flanders = "latin",
    kyiv = "rus",
    ireland = "latin",
    lithuania = "baltic",
    teutonic_order = "latin",
    jerusalem = "latin",
    cilicia = "armenian",
    hejaz = "muslim",
    norway = "nordic",
    antioch = "latin",
    apachean = "native",
    aragon = "latin",
    barons_alliance = "latin",
    berbers = "maghreb",
    bulgaria = "south_slav",
    chichimeca = "cacique",
    cumans = "steppe",
    kalmar_union = "nordic",
    karaman = "turkic",
    khwarezm = "turkic",
    makuria = "nubian",
    mayans = "maya",
    miskito = "cacique",
    moscow = "rus",
    persians = "turkic",
    tarascans = "mexica",
    tlaxcalans = "mexica",
    utes = "native",
    vladimir = "rus",
    wales = "latin",
    spain = "latin",
    leon = "latin",
    navarre = "latin",
    timurids = "muslim",
    russia = "rus",
    cahokia = "mound",
    caddo_communities = "mound",
    ancestral_wichita_communities = "native",
    ancestral_pawnee_communities = "native",
    ancestral_pueblo_communities = "native",
    iroquoian_communities = "native",
    mikmaq_communities = "native",
    abenaki_communities = "native",
    taino_chiefdoms = "cacique",
    timucua_communities = "native",
    sweden = "nordic",
    cree_communities = "native",
    ancestral_anishinaabe_communities = "native",
    ottawa_valley_communities = "native",
    ancestral_innu_communities = "native",
    northern_plains_communities = "native",
    upper_mississippi_communities = "native",
    cundiboyacense_communities = "cacique",
    sierra_nevada_communities = "cacique",
    sinu_san_jorge_chiefdoms = "cacique",
    marajoara_chiefdoms = "cacique",
    ilkhanate = "muslim",
    bohemia = "central",
    serbia = "south_slav",
    bosnia = "south_slav",
    brittany = "latin",
    toulouse = "latin",
    genoa = "latin",
    florence = "latin",
    pisa = "latin",
    siena = "latin",
    iceland = "nordic",
    abbasids = "muslim",
    zengids_aleppo = "turkic",
    zengids_mosul = "turkic",
    tripoli = "latin",
    qara_khitai = "turkic",
    ghurids = "muslim",
    volga_bulgaria = "turkic",
    zagwe = "ethiopian",
    kanem = "sahel",
    halych = "rus",
    polotsk = "rus",
    smolensk = "rus",
    volhynia = "rus",
    chernihiv = "rus",
    ryazan = "rus",
    salghurids = "turkic",
    kerman_seljuks = "turkic",
    ahlatshahs = "turkic",
    bavandids = "muslim",
    shirvan = "muslim",
    kilwa = "muslim",
    ghana = "sahel",
    pomerania = "central",
    thomond = "latin",
    desmond = "latin",
    austria = "latin",
    cenel_neogain = "latin",
    carinthia = "latin",
    hainaut = "latin",
    sinjar = "turkic",
    saltuqids = "turkic",
    mengujekids = "turkic",
    inalids = "turkic",
    derbent = "muslim",
    ahmadilis = "turkic",
    khuzestan = "muslim",
    yazd = "muslim",
    kish = "muslim",
    hormuz = "muslim",
    nishapur = "muslim",
    sultan_shah = "turkic",
    uyunids = "muslim",
    uyunids_qatif = "muslim",
    nabhani = "muslim",
    hadramawt = "muslim",
    hamdanids = "muslim",
    alania = "caucasus",
    turov_pinsk = "rus",
    pereyaslavl = "rus",
    ancona = "latin",
    fezzan = "maghreb",
    gao = "sahel",
    soso = "sahel",
    kano = "sahel",
    ife = "african",
    benin = "african",
    daju = "sahel",
    mixtec = "mexica",
    tututepec = "mexica",
    zapotecs = "mexica",
    culhuacan = "mexica",
    cholula = "mexica",
    mayapan = "maya",
    cihuatan = "maya",
    etowah = "native",
    moundville = "native",
    santarem = "native",
    norse_greenland = "latin",
    duklja = "south_slav",
    estonians = "baltic",
    semigallians = "baltic",
    prussians = "baltic",
    perm = "baltic",
    mordvins = "baltic",
    damot = "african",
    shewa = "muslim",
    manden = "sahel",
    djenne = "sahel",
    champagne = "latin",
    savoy = "latin",
    wanka = "andes",
    cajamarca = "andes",
    burgundy = "latin",
    montferrat = "latin",
    brandenburg = "latin",
    chimor = "andes",
    usa = "latin",
    mexico = "latin",
    brazil = "latin",
    gran_colombia = "latin",
    central_america = "latin",
    haiti = "latin",
    new_spain = "latin",
    peru = "latin",
    north_america_colony = "latin",
    west_indies_colony = "latin",
    new_granada = "latin",
    brazil_colony = "latin",
    upemba_communities = "african",
    mowachaht_yuquot = "native",
    igbo_ukwu_communities = "african",
    ntusi_communities = "african",
    haida_communities = "native",
    musqueam_communities = "native",
    aztalan_communities = "native",
    guayabo_communities = "cacique",
    upper_xingu_communities = "native",
    ghaznavids = "muslim",
    soomras = "muslim",
    chaulukyas = "indian",
    kashmir = "indian",
    qocho = "steppe",
    naimans = "steppe"
}

local function campaign() { try { return ::Campaign.current() } catch (e) { return null } }
local function rec(key) { try { return ::vnv.ancillary(key) } catch (e) { return null } }
local function alive(r) { try { return r != null && r.isAlive } catch (e) { return false } }
local function fidOf(f) { try { return f.id } catch (e) { return -1 } }
local function title(fn, prov) {
    local g = (fn in FACTION_GROUP) ? FACTION_GROUP[fn] : "latin"
    return ((g in WORD) ? WORD[g] : "Duke") + " of " + prov
}
local function rename(anc, fn, prov) {
    local a = rec(anc)
    if (a == null) return
    local t = title(fn, prov)
    try { if (a.displayName != t) a.displayName = t } catch (e) {}
}

local function factionTurn(f) {
    local c = campaign(); if (c == null) return
    local fid = fidOf(f), fn = ""
    try { fn = f.name } catch (e) {}
    try { if (fid == c.slaveFactionId) return } catch (e) {}
    foreach (p in PROV) {
        local key = p[0], prov = p[1], anc = "dlva_province_" + p[0]
        local s = null
        try { s = c.settlementByName(key) } catch (e) {}
        if (s == null) continue
        local owns = false
        try { owns = s.owner.id == fid } catch (e) {}
        local holder = null
        try { holder = f.findAncillaryHolder(anc) } catch (e) {}
        if (!owns) {
            if (holder != null) try { holder.removeAncillary(rec(anc)) } catch (e) {}
            continue
        }
        if (alive(holder)) { rename(anc, fn, prov); continue }
        local g = null
        try { g = s.governor } catch (e) {}
        if (g == null) continue
        local r = null
        try { r = g.record } catch (e) {}
        if (!alive(r)) continue
        local top = false
        try { top = r.isLeader() || r.isHeir() } catch (e) {}
        if (top) continue
        local cnt = 0
        try { cnt = r.ancillaryCount } catch (e) {}
        if (cnt >= LIMIT) continue
        rename(anc, fn, prov)
        try { r.addAncillary(anc) } catch (e) {}
    }
}

::events.on("FactionTurnStart", function(e) {
    local f = null
    try { f = e.faction } catch (x) {}
    if (f != null) try { factionTurn(f) } catch (x) { log("turn: " + x) }
})
::dlva_provinces_probe <- function(name) {
    local c = campaign(); if (c == null) return
    local f = c.factionByName(name); if (f == null) { log("no faction " + name); return }
    foreach (p in PROV) {
        local s = null, h = null
        try { s = c.settlementByName(p[0]) } catch (e) {}
        try { if (s == null || s.owner.id != fidOf(f)) continue } catch (e) { continue }
        try { h = f.findAncillaryHolder("dlva_province_" + p[0]) } catch (e) {}
        try { log(title(name, p[1]) + " -> " + (h == null ? "vacant" : h.fullName)) } catch (e) {}
    }
}
log("loaded")
