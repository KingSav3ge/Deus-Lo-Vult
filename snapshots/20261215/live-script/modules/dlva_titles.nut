// ============================================================================
// DLVA settlement titles - every settlement has a lordship, dlva_title_<settlement>
// in export_descr_ancillaries (Type dlva_title, +1 Loyalty, +1 Law).
//  - Granted to the settlement's governor when no living lord of the owning
//    faction holds it. A lord keeps his title while his faction holds the
//    settlement, even when he rides out; he loses it when the settlement falls.
//  - The title's name follows the culture and faith of the faction in charge and
//    the size of the settlement: Lord / Count / Duke of Paris, Castellan of a
//    castle, Emir of Aleppo, Archon of Nicaea, Knyaz of Novgorod, Bek of Sarai,
//    Tlatoani of Texcoco, Curaca of Chan Chan ... The record is shared, but a
//    settlement's title has one holder at a time, so renaming it is safe. Names
//    are in-memory only and re-applied every load (nothing is written to files).
//  - Ruler and heir titles (dlva_ruler_<faction>, dlva_heir_<faction>, fixed
//    names such as King of England / Infante of Castile) follow the faction
//    leader and heir through every succession.
//  - Raises the ancillaries-per-character limit from 8 to 20 so titles do not
//    crowd out a lord's retinue.
// Console: sq ::dlva_titles_probe()   Log: "[TITLES]".   Save state: ::persistent.dlvaTitles
// Built by work/claude-titles-20261207/tools/build_titles.py (Claude, 2026-12-07).
// ============================================================================

local P = "[TITLES] "
local function log(m) { try { println(P + m) } catch (e) {} }
local LIMIT = 20
local RELIGIONS = ["catholic", "orthodox", "islam", "judaism", "pagan", "heretic", "shia", "oriental",
                   "tengriism", "spirit", "sun", "protestant", "african", "ibadi", "nestorian", "hinduism", "buddhism"]

// [village/town, large town/city, large city/huge city], image
local T = {
    latin      = [["Lord", "Count", "Duke"], ["dlva_ts_castellano_ita.tga", "dlva_bc_marshal.tga", "court_noble.tga"]],
    nordic     = [["Lord", "Jarl", "Jarl"], ["dlva_ts_warrior_berserker.tga", "dlva_ts_arnold_winkelried.tga", "dlva_ts_arnold_winkelried.tga"]],
    central    = [["Lord", "Castellan", "Voivode"], ["dlva_ts_overseer.tga", "dlva_ts_court_noble.tga", "dlva_ts_court_noble.tga"]],
    south_slav = [["Zupan", "Zupan", "Knez"], ["dlva_ts_master_archer_slavic.tga", "dlva_ts_master_archer_slavic.tga", "dlva_ts_foreign_dignitary_balk.tga"]],
    rus        = [["Boyar", "Voivode", "Knyaz"], ["dlva_ts_matyas_arrasu.tga", "dlva_ts_warrior_captain_slavic.tga", "dlva_ts_master_of_horse_slavic.tga"]],
    greek      = [["Archon", "Kephale", "Doux"], ["dlva_ts_harsh_judge_greek.tga", "dlva_ts_herald_greek.tga", "dlva_ts_foreign_dignitary_byz.tga"]],
    caucasus   = [["Aznauri", "Eristavi", "Eristavi"], ["dlva_bc_georges.tga", "dlva_bc_mephe.tga", "dlva_bc_mephe.tga"]],
    armenian   = [["Paron", "Ishkhan", "Ishkhan"], ["dlva_bc_liberatorofarmenia.tga", "dlva_bc_sparapet.tga", "dlva_bc_sparapet.tga"]],
    nubian     = [["Lord", "Eparch", "Eparch"], ["dlva_bc_liberatorofegypt.tga", "dlva_bc_liberatorofegypt.tga", "dlva_bc_liberatorofegypt.tga"]],
    ethiopian  = [["Shum", "Ras", "Ras"], ["dlva_bc_african_lord.tga", "dlva_bc_african_lord.tga", "dlva_bc_african_lord.tga"]],
    muslim     = [["Shaykh", "Wali", "Emir"], ["dlva_ts_herald_turk.tga", "dlva_bc_vizier.tga", "dlva_bc_puppetcaliph.tga"]],
    indian     = [["Thakur", "Samanta", "Mahamandaleshvara"], ["dlva_bc_tribal_captain.tga", "dlva_bc_vizier.tga", "dlva_bc_vizier.tga"]],
    maghreb    = [["Qaid", "Wali", "Emir"], ["dlva_ts_militariengineer_turk.tga", "dlva_ts_quartermaster_islamic.tga", "dlva_ts_tax_collector_turk.tga"]],
    turkic     = [["Bek", "Bek", "Emir"], ["dlva_ts_ghazi_warrior.tga", "dlva_ts_ghazi_warrior.tga", "dlva_ts_foreign_dignitary_turk.tga"]],
    steppe     = [["Noyan", "Bek", "Khan"], ["dlva_bc_tribal_captain.tga", "dlva_bc_tribal_captain.tga", "dlva_ts_siege_engineer_greek.tga"]],
    baltic     = [["Elder", "Kunigas", "Kunigas"], ["dlva_ts_warrior_woodsman.tga", "dlva_ts_warrior_runner.tga", "dlva_ts_warrior_runner.tga"]],
    sahel      = [["Dugutigi", "Farin", "Farba"], ["dlva_bc_african_lord.tga", "dlva_bc_african_lord.tga", "dlva_bc_african_lord.tga"]],
    african    = [["Chief", "Chief", "Lord"], ["dlva_bc_african_lord.tga", "dlva_bc_african_lord.tga", "dlva_bc_african_lord.tga"]],
    mexica     = [["Calpixqui", "Tlatoani", "Tlatoani"], ["dlva_vku_obsidian_dagger.tga", "dlva_vku_crystal_skull.tga", "dlva_vku_crystal_skull.tga"]],
    maya       = [["Batab", "Batab", "Halach Uinic"], ["dlva_vku_tlapitzalli.tga", "dlva_vku_tlapitzalli.tga", "dlva_vku_gold_medallion.tga"]],
    andes      = [["Curaca", "Curaca", "Apu"], ["dlva_vku_gold_medallion.tga", "dlva_vku_gold_medallion.tga", "dlva_vku_gold_medallion.tga"]],
    cacique    = [["Cacique", "Cacique", "Cacique"], ["dlva_vku_gold_medallion.tga", "dlva_vku_gold_medallion.tga", "dlva_vku_gold_medallion.tga"]],
    native     = [["Chief", "Chief", "Sachem"], ["dlva_vku_ceremonial_tomahawk.tga", "dlva_vku_ceremonial_tomahawk.tga", "dlva_vku_peace_pipe.tga"]],
    mound      = [["Chief", "Mico", "Great Sun"], ["dlva_vku_copper_axe.tga", "dlva_vku_copper_axe.tga", "dlva_vku_copper_axe.tga"]],
}
// Arms of a place, shown while a realm of one of these groups holds it.
local ARMS = {
    ["Adrianople"] = "dlva_ts_kephale_of_hadrianoupolis.tga",
    ["Ajaccio"] = "dlva_ts_count_of_corsica.tga",
    ["Ancona"] = "dlva_ts_rector_of_ancona.tga",
    ["Athens"] = "dlva_ts_duke_of_athens.tga",
    ["Barcelona"] = "dlva_ss_king_barcelona.tga",
    ["Belgrade"] = "dlva_ts_ban_of_macso.tga",
    ["Bergen"] = "tokus_bergen.tga",
    ["Bologna"] = "dlva_ts_signore_of_bologna.tga",
    ["Bordeaux"] = "tokus_bordeaux.tga",
    ["Brandenburg an der Havel"] = "dlva_ts_margrave_of_brandenburg.tga",
    ["Bremen"] = "tokus_bremen.tga",
    ["Brescia"] = "dlva_ts_podesta_of_brescia.tga",
    ["Brno"] = "dlva_ts_margrave_of_moravia.tga",
    ["Bruges"] = "tokus_bruges.tga",
    ["Buda"] = "dlva_ts_castellan_of_buda.tga",
    ["Budejovice"] = "dlva_ts_burgrave_of_budweis.tga",
    ["Burgos"] = "dlva_ss_king_burgos.tga",
    ["Caen"] = "dlva_er_dearmad_caen.tga",
    ["Cagliari"] = "dlva_ts_giudice_of_cagliari.tga",
    ["Candia"] = "dlva_ts_duke_of_candia.tga",
    ["Casale Monferrato"] = "dlva_ts_marquis_of_montferrat.tga",
    ["Chalcis"] = "dlva_ts_triarch_of_negroponte.tga",
    ["Chios"] = "dlva_ts_kephale_of_chios.tga",
    ["Chur"] = "dlva_ts_schultheiss_of_chur.tga",
    ["Clermont"] = "dlva_ss_king_clermont.tga",
    ["Cologne"] = "dlva_ss_king_cologne.tga",
    ["Constantinople"] = "dlva_ts_kephalatikeuon_of_constantinople.tga",
    ["Corfu"] = "dlva_ts_kephale_of_corfu.tga",
    ["Craiova"] = "dlva_ts_ban_of_craiova.tga",
    ["Dijon"] = "dlva_er_dearmad_dijon.tga",
    ["Doros"] = "dlva_ts_lord_of_theodoro.tga",
    ["Dublin"] = "dlva_er_dearmad_dublin.tga",
    ["Dyrrachium"] = "dlva_ts_duke_of_durazzo.tga",
    ["Edinburgh"] = "tokus_edinburgh.tga",
    ["Esztergom"] = "tokus_esztergom.tga",
    ["Florence"] = "dlva_ts_podesta_of_florence.tga",
    ["Frankfurt"] = "dlva_er_dearmad_frankfurt.tga",
    ["Genoa"] = "dlva_ts_doge_of_genoa.tga",
    ["Groningen"] = "dlva_ss_king_groningen.tga",
    ["Gyulafehervar"] = "dlva_ts_crown_voivode_of_transylvania.tga",
    ["Halych"] = "dlva_ts_knyaz_of_halych.tga",
    ["Hamburg"] = "tokus_hamburg.tga",
    ["Inverness"] = "dlva_er_dearmad_inverness.tga",
    ["Jerusalem"] = "dlva_bc_jerusalem.tga",
    ["Kiev"] = "dlva_er_dearmad_kiev.tga",
    ["Klagenfurt"] = "dlva_ts_duke_of_carinthia.tga",
    ["Kotor"] = "dlva_ts_knez_of_kotor.tga",
    ["Krakow"] = "tokus_krakow.tga",
    ["Lemnos"] = "dlva_ts_lord_of_lemnos.tga",
    ["Leon"] = "dlva_er_dearmad_leon.tga",
    ["Limassol"] = "dlva_ts_king_of_cyprus.tga",
    ["Linz"] = "dlva_ts_duke_of_austria.tga",
    ["Lisbon"] = "tokus_lisbon.tga",
    ["London"] = "tokus_london.tga",
    ["Lund"] = "dlva_ss_king_lund.tga",
    ["Lyon"] = "dlva_ss_king_lyon.tga",
    ["Madina Mayurqa"] = "dlva_ss_king_palma.tga",
    ["Magdeburg"] = "dlva_er_dearmad_magdeburg.tga",
    ["Marseille"] = "tokus_marseille.tga",
    ["Mdina"] = "dlva_ts_count_of_malta.tga",
    ["Metz"] = "dlva_er_dearmad_metz.tga",
    ["Milan"] = "dlva_ts_signore_of_milan.tga",
    ["Minsk"] = "dlva_ss_king_mensk.tga",
    ["Moscow"] = "dlva_er_dearmad_moscow.tga",
    ["Murom"] = "dlva_ss_king_murom.tga",
    ["Mytilene"] = "dlva_ts_lord_of_lesbos.tga",
    ["Naples"] = "dlva_er_dearmad_naples.tga",
    ["Narbonne"] = "tokus_narbonne.tga",
    ["Naxos"] = "dlva_ts_duke_of_naxos.tga",
    ["Nis"] = "dlva_ts_kephale_of_nis.tga",
    ["Novgorod"] = "tokus_novgorod.tga",
    ["Nuremberg"] = "tokus_nuremburg.tga",
    ["Ohrid"] = "dlva_ts_sevastokrator_of_ohrid.tga",
    ["Padua"] = "dlva_ts_signore_of_padova.tga",
    ["Palermo"] = "dlva_ts_kephale_of_palermo.tga",
    ["Pamplona"] = "dlva_er_dearmad_pamplona.tga",
    ["Paris"] = "dlva_er_dearmad_paris.tga",
    ["Pereyaslavl"] = "dlva_ss_king_pereyaslav.tga",
    ["Philippopolis"] = "dlva_ts_sebast_of_plovdiv.tga",
    ["Pisa"] = "dlva_ts_podesta_of_pisa.tga",
    ["Plock"] = "dlva_ss_king_plock.tga",
    ["Polotsk"] = "dlva_ss_king_polotsk.tga",
    ["Pozsega"] = "dlva_ts_zhupan_of_pozega.tga",
    ["Prague"] = "tokus_prague.tga",
    ["Pskov"] = "dlva_ss_king_pskov.tga",
    ["Ras"] = "dlva_ts_despot_of_rascia.tga",
    ["Regensburg"] = "dlva_ts_duke_of_bavaria.tga",
    ["Rennes"] = "dlva_er_dearmad_rennes.tga",
    ["Rimini"] = "dlva_ts_signore_of_rimini.tga",
    ["Rome"] = "dlva_er_dearmad_rome.tga",
    ["Ryazan"] = "tokus_ryazan.tga",
    ["Salzburg"] = "dlva_ts_prince_bishop_of_salzburg.tga",
    ["Santiago de Compostela"] = "tokus_santiago.tga",
    ["Serres"] = "dlva_ts_despot_of_serres.tga",
    ["Siena"] = "dlva_ts_podesta_of_siena.tga",
    ["Split"] = "dlva_ts_knez_of_split.tga",
    ["Spoleto"] = "dlva_ts_duke_of_spoleto.tga",
    ["Sredets"] = "dlva_ts_sebast_of_sredets.tga",
    ["Strasbourg"] = "dlva_ts_stettmeister_of_strassburg.tga",
    ["Suceava"] = "dlva_ts_crown_voivode_of_moldova.tga",
    ["Szczecin"] = "dlva_er_dearmad_stettin.tga",
    ["Targoviste"] = "dlva_ts_crown_voivode_of_wallachia.tga",
    ["Tarnovo"] = "dlva_ts_crown_tsar_of_bulgaria.tga",
    ["Temesvar"] = "dlva_ts_ispan_of_temes.tga",
    ["Thessalonica"] = "dlva_ts_king_of_thessalonica.tga",
    ["Toulouse"] = "dlva_er_dearmad_toulouse.tga",
    ["Trent"] = "dlva_ts_prince_bishop_of_trient.tga",
    ["Valencia"] = "dlva_er_dearmad_valencia.tga",
    ["Varad"] = "dlva_ts_ispan_of_bihar.tga",
    ["Varna"] = "dlva_ts_sebast_of_varna.tga",
    ["Venice"] = "dlva_ts_doge_of_venice.tga",
    ["Vidin"] = "dlva_ts_despot_of_vidin.tga",
    ["Visoko"] = "dlva_ts_ban_of_bosnia.tga",
    ["Wroclaw"] = "tokus_breslau.tga",
    ["York"] = "tokus_york.tga",
    ["Zadar"] = "dlva_ts_knez_of_zadar.tga",
    ["Zagreb"] = "dlva_ts_ban_of_slavonia.tga",
    ["Zaragoza"] = "dlva_er_dearmad_zaragoza.tga",
    ["Zurich"] = "dlva_ts_schultheiss_of_zurich.tga",
}
local ARMS_GROUPS = ["latin", "nordic", "central", "south_slav", "rus", "greek", "caucasus", "armenian"]
local BY_FACTION = {
    denmark = "nordic", norway = "nordic", sweden = "nordic", iceland = "nordic", kalmar_union = "nordic",
    serbia = "south_slav", duklja = "south_slav", bosnia = "south_slav",
    georgia = "caucasus", alania = "caucasus", cilicia = "armenian",
    makuria = "nubian", zagwe = "ethiopian",
    mayans = "maya", mayapan = "maya", cihuatan = "maya",
    wanka = "andes", cajamarca = "andes", chimor = "andes",
    cahokia = "mound", caddo_communities = "mound",
    // 12-07 coverage pass: Turkic dynasties, Bulgaria, Muisca/Guayabo, forest Africa
    rum = "turkic",
    karaman = "turkic",
    khwarezm = "turkic",
    saltuqids = "turkic",
    mengujekids = "turkic",
    inalids = "turkic",
    kerman_seljuks = "turkic",
    persians = "turkic",
    ahmadilis = "turkic",
    salghurids = "turkic",
    zengids_aleppo = "turkic",
    zengids_mosul = "turkic",
    sinjar = "turkic",
    ahlatshahs = "turkic",
    bulgaria = "south_slav",
    cundiboyacense_communities = "cacique",
    guayabo_communities = "cacique",
    ife = "african",
    benin = "african",
    igbo_ukwu_communities = "african",
    upemba_communities = "african",
    ntusi_communities = "african",
}

local function campaign() { try { return ::Campaign.current() } catch (e) { return null } }
local function fname(f) { try { return f.name } catch (e) { return "" } }
local function cultureOf(f) {
    local id = null
    try { id = f.cultureId } catch (e) {}
    if (id == null) try { id = f.record.cultureId } catch (e) {}
    if (id == null) return ""
    try { return ::game.cultureName(id).tolower() } catch (e) { return "" }
}
local function faithOf(f) {
    local id = -1
    try { id = f.religionId } catch (e) {}
    try { local n = ::game.religionName(id); if (n != null && n != "") return n.tolower() } catch (e) {}
    return (id >= 0 && id < RELIGIONS.len()) ? RELIGIONS[id] : ""
}
local function groupOf(f) {
    local n = fname(f)
    if (n in BY_FACTION) return BY_FACTION[n]
    local c = cultureOf(f), r = faithOf(f)
    if (r == "islam" || r == "shia" || r == "ibadi") {
        if (c == "steppe") return "turkic"
        if (c == "north_african") return "maghreb"
        if (c == "african") return "sahel"
        return "muslim"
    }
    if (r == "hinduism") return "indian"
    if (c == "steppe") return "steppe"
    if (c == "african") return "sahel"
    if (c == "east_african") return r == "oriental" ? "ethiopian" : "african"
    if (c == "greek") return (r == "orthodox") ? "greek" : (r == "oriental" ? "armenian" : "latin")
    if (c == "eastern_european") return r == "orthodox" ? "rus" : (r == "pagan" ? "baltic" : "central")
    if (c == "middle_eastern") return (r == "orthodox" || r == "oriental" || r == "nestorian") ? "armenian" : "latin"
    if (c == "mesoamerican") return r == "spirit" ? "cacique" : "mexica"
    if (c == "nativeindian") return "native"
    return "latin"
}
local function tier(s) { local l = 0; try { l = s.level } catch (e) {} return l >= 4 ? 2 : (l >= 2 ? 1 : 0) }
local function sname(s) { try { local d = s.displayName; if (d != null && d != "") return d } catch (e) {} try { return s.name } catch (e) { return "?" } }
local function titleWord(f, s) {
    local g = groupOf(f), t = tier(s), w = T[g][0][t]
    local castle = false
    try { castle = s.isCastle } catch (e) {}
    if (castle && g == "latin" && t < 2) w = "Castellan"
    local img = T[g][1][t], d = sname(s)
    if (d in ARMS && ARMS_GROUPS.indexof(g) != null) img = ARMS[d]
    return [w, img]
}

local function st() {
    local s = null
    try { if (!("dlvaTitles" in ::persistent)) ::persistent.dlvaTitles <- {}; s = ::persistent.dlvaTitles }
    catch (e) { if (!("dlvaTitlesVolatile" in getroottable())) ::dlvaTitlesVolatile <- {}; s = ::dlvaTitlesVolatile }
    if (!("holders" in s)) s.holders <- {}
    return s
}
local function rec(key) { try { return ::vnv.ancillary(key) } catch (e) { return null } }

// Rename one settlement's title for its present owner.
local function rename(s) {
    local f = null
    try { f = s.owner } catch (e) {}
    if (f == null) return
    local key = "dlva_title_" + s.name, a = rec(key)
    if (a == null) return
    local w = titleWord(f, s), n = sname(s)
    try { a.displayName = w[0] + " of " + n } catch (e) {}
    try { a.imagePath = "data/ui/ancillaries/" + w[1] } catch (e) {}
    try { a.description = "The " + w[0] + " of " + n + " holds the settlement and its lands in his liege's name, answering for its rents, its justice and its walls." } catch (e) {}
}
local function renameAll() {
    local c = campaign(); if (c == null) return
    local n = 0
    try { for (local i = 0; i < c.settlementCount; i++) { local s = c.settlement(i); if (s != null) { rename(s); n++ } } } catch (e) { log("renameAll: " + e) }
    log("named " + n + " titles")
}

local function isAliveRec(r) { try { return r != null && r.isAlive } catch (e) { return false } }

// One faction's turn: strip titles to lost settlements, grant vacant titles to governors.
local function factionTurn(f) {
    local fid = -1
    try { fid = f.id } catch (e) { try { fid = f.index } catch (x) {} }
    try { local c = campaign(); if (c != null && fid == c.slaveFactionId) return } catch (e) {}
    local H = st().holders, c = campaign()
    foreach (key, hf in clone H) {
        if (hf != fid) continue
        local sn = key.slice(11), s = null
        try { s = c.settlementByName(sn) } catch (e) {}
        local lost = true
        try { lost = s == null || s.owner.id != fid } catch (e) {}
        local holder = null
        try { holder = f.findAncillaryHolder(key) } catch (e) {}
        if (lost) {
            if (holder != null) try { holder.removeAncillary(rec(key)) } catch (e) {}
            H.$rawdelete(key)
        } else if (!isAliveRec(holder)) H.$rawdelete(key)
    }
    local n = 0
    try { n = f.settlementCount } catch (e) {}
    for (local i = 0; i < n; i++) {
        local s = null
        try { s = f.settlement(i) } catch (e) {}
        if (s == null) continue
        rename(s)
        local key = "dlva_title_" + s.name
        if (rec(key) == null || key in H) continue
        local pre = null
        try { pre = f.findAncillaryHolder(key) } catch (e) {}
        if (isAliveRec(pre)) { H[key] <- fid; continue }   // a lord who started with it (descr_strat)
        local g = null
        try { g = s.governor } catch (e) {}
        if (g == null) continue
        local ok = false
        try { ok = g.isGeneral() } catch (e) {}
        if (!ok) continue
        local r = null
        try { r = g.record } catch (e) {}
        if (r == null) continue
        local cnt = 0
        try { cnt = r.ancillaryCount } catch (e) {}
        if (cnt >= LIMIT) continue
        local got = false
        try { got = r.addAncillary(key) } catch (e) {}
        if (got) H[key] <- fid
    }
}

// Ruler and heir titles: dlva_ruler_<faction> on the leader, dlva_heir_<faction> on the heir.
local function sameRec(a, b) { try { return a != null && b != null && a.index == b.index && a.fullName == b.fullName } catch (e) { return false } }
local function keepOn(f, key, who) {
    if (rec(key) == null) return
    local holder = null
    try { holder = f.findAncillaryHolder(key) } catch (e) {}
    if (holder != null && !sameRec(holder, who)) try { holder.removeAncillary(rec(key)) } catch (e) {}
    if (who == null || sameRec(holder, who)) return
    local cnt = 0
    try { cnt = who.ancillaryCount } catch (e) {}
    if (cnt < LIMIT) try { who.addAncillary(key) } catch (e) {}
}
local function courtTitles(f) {
    local n = fname(f), L = null, Hr = null
    if (n == "" || n == "slave") return   // rebels hold no court titles (no dlva_ruler_slave record)
    try { L = f.leader } catch (e) {}
    try { Hr = f.heir } catch (e) {}
    keepOn(f, "dlva_ruler_" + n, L)
    keepOn(f, "dlva_heir_" + n, sameRec(Hr, L) ? null : Hr)
}

local BOOT = { done = false }
local function boot() {
    if (BOOT.done || campaign() == null) return
    try { if (!campaign().isOpen) return } catch (e) {}
    BOOT.done = true
    try { ::game.setAncillaryLimit(LIMIT) } catch (e) { log("setAncillaryLimit: " + e) }
    renameAll()
    log("registered")
}
::events.on("campaignTick", function(...) { if (!BOOT.done) try { boot() } catch (e) { log("boot failed: " + e) } })
::events.on("campaignMapLoaded", function(...) { BOOT.done = false; try { boot() } catch (e) { log("boot failed: " + e) } })
::events.on("FactionTurnStart", function(e) {
    local f = null
    try { f = e.faction } catch (x) {}
    if (f != null) try { factionTurn(f) } catch (x) { log("turn: " + x) }
    if (f != null) try { courtTitles(f) } catch (x) { log("court: " + x) }
})
::dlva_titles_probe <- function() {
    local H = st().holders, n = 0
    foreach (k, v in H) n++
    log(n + " titles held")
    local c = campaign()
    if (c != null) for (local i = 0; i < c.settlementCount && i < 12; i++) {
        local s = c.settlement(i), a = rec("dlva_title_" + s.name)
        try { log(s.name + " -> " + (a == null ? "no record" : a.displayName) + (("dlva_title_" + s.name) in H ? " (held)" : "")) } catch (e) {}
    }
}
try { boot() } catch (e) {}
log("loaded")
