// ============================================================================
// DLVA Missions - the Reformation and colonial missions. M2EX squi module next
// to dlva_faiths and dlva_tech (it reads ::persistent.dlvaTech for the press).
//
// Reformation: once, from 1515, when a Catholic northern_european or
//   eastern_european faction holds tech_movable_type_press. For REFORM_TURNS
//   turns, Catholic regions of the Protestant zone (German, Czech, English,
//   Norse, Sami, Finnic and Baltic regional cultures) whose owner has the press
//   shift toward Protestantism. An AI Catholic faction whose own regions turn
//   mostly Protestant adopts it (set_religion); a player is told and can do so
//   with sq ::dlva_missions_convert().
// Colonial missions: an American region (by regional culture) held for
//   MISSION_TURNS turns by a faction of another faith shifts toward the owner's
//   faith each turn up to MISSION_CAP; past SYNCRETIC_AT it is marked syncretic
//   in script state (region counters do not exist).
// Probe: sq ::dlva_missions_probe()   Force a turn: sq ::dlva_missions_force_turn()
// Log lines start with "[MISSIONS]". Save state: ::persistent.dlvaMissions.
// Region lists are generated from regional-cultures-1180.csv by build_missions_stage.py.
// ============================================================================

local P = "[MISSIONS] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function S(v) { try { return v == null ? "" : v.tostring() } catch (e) { return "" } }

local START_YEAR = 1180
local TURNS_PER_YEAR = 4
local REFORM_YEAR = 1515
local REFORM_TURNS = 160          // 40 years of spread
local REFORM_STEP = 0.02          // Protestant share added per turn
local REFORM_CAP = 0.65
local REFORM_CAP_PROTESTANT_OWNER = 0.9
local CONVERT_AT = 0.5            // faction adopts Protestantism past this average share
local MISSION_TURNS = 10
local MISSION_STEP = 0.015
local MISSION_CAP = 0.7
local SYNCRETIC_AT = 0.3
local PRESS = "tech_movable_type_press"
local REFORM_CULTURES = ["northern_european", "eastern_european"]
local PROTESTANT_ZONE = ["Agder_Province", "Aregelia_Province", "Asciburgium_Province", "Bornholm_Province", "Brabant_Province", "Bremen_Province", "Brno_Province", "Carbonium_Province", "Ceske_Budejovice_Province", "Cheshire_Province", "Chur_Province", "Colancorum_Province", "Coridorgis_Province", "Cumberland_Province", "DLVA8_Arctic_Icefields_Region", "DLVA8_Cape_Farewell_Coast_Region", "DLVA8_Disko_Bay_Region", "DLVA8_EA_Finland_Karelia_04_Region", "DLVA8_EA_Finland_Karelia_09_Region", "DLVA8_EA_Northern_Scandinavia_03_Region", "DLVA8_EA_Northern_Scandinavia_05_Region", "DLVA8_EA_Northern_Scandinavia_06_Region", "DLVA8_EA_Northern_Scandinavia_09_Region", "DLVA8_EA_Northern_Scandinavia_13_Region", "DLVA8_Eiriksfjord_District_Region", "DLVA8_Paamiut_Coast_Region", "Daucionum_Province", "Devon_Province", "Devona_Gaul_Province", "Durovigutum_Province", "England_Province", "Erfurt_Province", "Essex_Province", "Eudosium_Province", "France_Province", "Frankfurt_Province", "Fyn_Province", "Gepidae_Kome_Province", "Gloucestershire_Province", "Grodno_Province", "Groningen_Province", "Hamburg_Province", "Hampshire_Province", "Hanover_Province", "Hedmark_Province", "Hordaland_Province", "Islanda_Province", "Kassel_Province", "Kaunas_Province", "Kent_Province", "Kiel_Province", "Levonium_Province", "Lincoln_Alt_Province", "Linz_Province", "London_Province", "Lothian_Province", "Lund_Province", "Luneburg_Province", "Mainz_Province", "Mersovium_Province", "Minsk_Province", "New_Province19", "New_Province20", "Nijmegen_Province", "Norfolk_Province", "Orcades_Province", "Ostergotland_Province", "Ostrava_Province", "Passau_Province", "Plzen_Province", "Poznan_Province", "Prague_Province", "Region_269_province", "Region_316_province", "Rostock_Province", "Salzburg_Province", "Shetland_Province", "Sjaelland_Province", "Smaland_Province", "Strasbourg_Province", "Stuttgart_Province", "Tartu_Province", "TerraIncognita2_Province", "Trencin_Province", "Trier_Province", "Tulisurgium_Province", "Uppland_Province", "Vastergotland_Province", "Viken_Province", "Vilnius_Province", "Worms_Province", "Wurzburg_Province", "Yorkshire_Province", "Zurich_Province"]
local AMERICAS = ["Abaco_Lu_province", "Acoma_Bikeyand_province", "Aguateca_Witz_province", "Amacano_Lu_province", "Amaxac_Tlalli_province", "Anasazi_Bikeyand_province", "Awatovi_Bikeyand_province", "Bian_Chongqing_province", "Bian_Liaoning_province", "Bian_Urumqi_North_province", "Camaguey_Lu_province", "Chiapan_Milli_province", "Chilapan_Milli_province", "Chiluque_Lu_province", "Chiricahua_Bikeyand_province", "Chish_Bikeyand_province", "Cholollan_Milli_province", "Coatlan_Milli_province", "Cuauh_Milli_province", "Cuauhtitlan_Milli_province", "DLVA8_Adelaide_Coast_Region", "DLVA8_Amapa_Coast_Region", "DLVA8_Amazon_Obidos_Reach_Region", "DLVA8_Anticosti_Region", "DLVA8_Apaporis_Basin_Region", "DLVA8_Apure_Basin_Region", "DLVA8_Araguaia_Basin_East_District_Region", "DLVA8_Araguaia_Basin_Region", "DLVA8_Assiniboine_Interior_North_District_Region", "DLVA8_Assiniboine_Interior_Region", "DLVA8_Assiniboine_Interior_South_District_Region", "DLVA8_Assiniboine_Interior_West_District_Region", "DLVA8_Bristol_Bay_Region", "DLVA8_Capim_Basin_Region", "DLVA8_Caroni_Basin_Region", "DLVA8_Casanare_Basin_Region", "DLVA8_Central_Pacific_Coast_Region", "DLVA8_Churchill_Interior_North_District_Region_134", "DLVA8_Churchill_Interior_Region", "DLVA8_Columbia_Uplands_East_District_Region", "DLVA8_Columbia_Uplands_West_District_Region", "DLVA8_Copper_Basin_Region", "DLVA8_Coppermine_Basin_Region", "DLVA8_Cuyuni_Basin_Region", "DLVA8_East_Baffin_Island_District_Region", "DLVA8_Eastern_James_Bay_Hinterland_Region", "DLVA8_Eastern_Newfoundland_Region", "DLVA8_Ellesmere_South_Region", "DLVA8_Essequibo_Basin_Region", "DLVA8_Foxe_Basin_Coast_Region", "DLVA8_Fraser_Interior_East_District_Region", "DLVA8_Fraser_Interior_Region", "DLVA8_Fraser_Interior_South_District_Region", "DLVA8_Great_Slave_South_Region", "DLVA8_Guaviare_Basin_Region", "DLVA8_Gurupi_Basin_Region", "DLVA8_Huallaga_Basin_Region", "DLVA8_Huallaga_Basin_South_District_Region", "DLVA8_Huallaga_Basin_West_District_Region", "DLVA8_Illinois_Wabash_Region", "DLVA8_Illinois_Wabash_West_District_Region", "DLVA8_Itapecuru_Basin_Region", "DLVA8_Japura_Basin_Region", "DLVA8_Jari_Basin_Region", "DLVA8_Javari_Basin_Region", "DLVA8_Jurua_Basin_Region", "DLVA8_Jutai_Basin_Region", "DLVA8_Kodiak_Coast_Region", "DLVA8_Kotzebue_Sound_Region", "DLVA8_Koyukuk_Basin_Region", "DLVA8_Labrador_Coast_Region", "DLVA8_Labrador_Interior_East_District_Region", "DLVA8_Labrador_Interior_North_District_Region", "DLVA8_Labrador_Interior_Region", "DLVA8_Labrador_Interior_South_District_Region", "DLVA8_Lanai_Region", "DLVA8_Lara_Uplands_Region", "DLVA8_Liard_Plateau_East_District_Region", "DLVA8_Liard_Plateau_North_District_Region_136", "DLVA8_Lower_Amazon_Region", "DLVA8_Lower_Cauca_Region", "DLVA8_Lower_Huron_East_District_Region", "DLVA8_Lower_Huron_Region", "DLVA8_Lower_Kuskokwim_Region", "DLVA8_Lower_Magdalena_Region", "DLVA8_Lower_Negro_North_District_Region", "DLVA8_Lower_Negro_Region", "DLVA8_Lower_Negro_South_District_Region", "DLVA8_Lower_North_Shore_Region", "DLVA8_Lower_Purus_Region", "DLVA8_Lower_Tapajos_Region", "DLVA8_Lower_Xingu_Region", "DLVA8_Manicouagan_Coastal_District_East_District_Region", "DLVA8_Manicouagan_Coastal_District_West_District_Region", "DLVA8_Maracaibo_Basin_Region", "DLVA8_Maranon_Basin_Region", "DLVA8_Maroni_Basin_Region", "DLVA8_Middle_Madeira_North_District_Region", "DLVA8_Middle_Madeira_Region", "DLVA8_Middle_Magdalena_Region", "DLVA8_Middle_Negro_Region", "DLVA8_Monte_Alegre_Uplands_Region", "DLVA8_Napo_Basin_Region", "DLVA8_Nipissing_Hinterland_Region", "DLVA8_North_Of_Lake_Superior_East_District_Region", "DLVA8_North_Of_Lake_Superior_Region", "DLVA8_Northeast_Greenland_Coast_West_District_Region", "DLVA8_Northern_Cascades_Region", "DLVA8_Northern_Great_Basin_East_District_Region", "DLVA8_Northern_Great_Basin_Region", "DLVA8_Northern_Great_Basin_West_District_Region", "DLVA8_Northern_Newfoundland_Region", "DLVA8_Northern_Pacific_Coast_Region", "DLVA8_Northern_Pacific_Offshore_Region", "DLVA8_Northern_Rockies_Region", "DLVA8_Northern_Rockies_South_District_Region", "DLVA8_Nunivak_Coast_Region", "DLVA8_Ontario_Interior_East_District_Region", "DLVA8_Ontario_Interior_East_District_Region_179", "DLVA8_Ontario_Interior_Region", "DLVA8_Ontario_Interior_South_District_Region", "DLVA8_Orinoco_Delta_Region", "DLVA8_Oyapock_Basin_Region", "DLVA8_Paria_Coast_Region", "DLVA8_Parnaiba_Basin_Region", "DLVA8_Pastaza_Basin_Region", "DLVA8_Peace_Athabasca_East_District_Region", "DLVA8_Peace_Athabasca_North_District_Region", "DLVA8_Peace_Athabasca_Region", "DLVA8_Peace_Athabasca_South_District_Region", "DLVA8_Peace_Athabasca_South_District_Region_181", "DLVA8_Piranhas_Basin_Region", "DLVA8_Platte_Uplands_East_District_Region", "DLVA8_Platte_Uplands_Region", "DLVA8_Porcupine_Basin_Region", "DLVA8_Prince_Edward_Island_Region", "DLVA8_Prince_William_Coast_Region", "DLVA8_Putumayo_Basin_Region", "DLVA8_Quebec_Interior_East_District_Region", "DLVA8_Quebec_Interior_South_District_Region", "DLVA8_Saint_Lawrence_Island_Island_District_Region", "DLVA8_San_Juan_Basin_Region", "DLVA8_Sao_Francisco_Northern_Reach_Region", "DLVA8_Saskatchewan_Prairie_Region", "DLVA8_Serra_Ibiapaba_Region", "DLVA8_Skeena_Interior_Region", "DLVA8_Snake_River_Uplands_Region", "DLVA8_South_Baffin_Region", "DLVA8_Southern_Great_Lakes_Region", "DLVA8_Southern_Hudson_Islands_Region", "DLVA8_Southern_New_England_Region", "DLVA8_Southern_Quebec_Region", "DLVA8_Southern_Quebec_West_District_Region", "DLVA8_Tocantins_Basin_Region", "DLVA8_Trombetas_Basin_Region", "DLVA8_Tuy_Basin_Region", "DLVA8_Ucayali_Basin_Region", "DLVA8_Unalaska_Islands_Region", "DLVA8_Unare_Basin_Region", "DLVA8_Ungava_Interior_Region", "DLVA8_Upper_Cauca_Region", "DLVA8_Upper_Kuskokwim_Region", "DLVA8_Upper_Mackenzie_East_District_Region", "DLVA8_Upper_Madeira_East_District_Region", "DLVA8_Upper_Madeira_Region", "DLVA8_Upper_Missouri_East_District_Region", "DLVA8_Upper_Orinoco_Region", "DLVA8_Upper_Purus_Region", "DLVA8_Upper_Saskatchewan_North_District_Region", "DLVA8_Upper_Saskatchewan_Region", "DLVA8_Upper_Saskatchewan_West_District_Region", "DLVA8_Upper_Solimoes_Region", "DLVA8_Upper_Tapajos_Region", "DLVA8_Upper_Xingu_Region", "DLVA8_Vichada_Basin_Region", "DLVA8_Victoria_Island_West_Region", "DLVA8_Western_Hudson_Coast_Region", "DLVA8_Western_Hudson_Islands_Region", "DLVA8_Western_Newfoundland_Region", "DLVA8_Western_Shield_Region", "DLVA8_Western_Shield_South_District_Region", "DLVA8_Western_Shield_South_District_Region_182", "DLVA8_Yellowstone_Uplands_Region", "DLVA8_Yukon_Coastal_Region", "DLVA8_Yukon_Upper_Basin_Region", "DLVA9_East_Lower_Anadyr_Region", "DLVA9_Islands_Bahamas_Region", "DLVA9_Islands_Barbados_Region", "DLVA9_Islands_Dominica_Region", "DLVA9_Islands_Guadeloupe_Region", "DLVA9_Islands_Martinique_Region", "DLVA9_Islands_Saint_Lucia_Region", "DLVA9_SA_Acre_South_Region", "DLVA9_SA_Mantaro_Region", "DLVA9_SA_Upper_Tapajos_Headwaters_Region", "DLVA9_SA_Upper_Xingu_Headwaters_Region", "DLVA_Central_Plains_Region", "DLVA_Cundiboyacense_Region", "DLVA_Great_Lakes_Region", "DLVA_James_Bay_Region", "DLVA_Marajo_Region", "DLVA_Maritime_Woodlands_Region", "DLVA_New_York_Woodlands_Region", "DLVA_Northern_New_England_Region", "DLVA_Northern_Plains_Region", "DLVA_Ottawa_Valley_Region", "DLVA_Saint_Lawrence_North_Region", "DLVA_Sierra_Nevada_Region", "DLVA_Sinu_San_Jorge_Region", "DLVA_Upper_Mississippi_Region", "El_Meco_Luum_province", "Florida_Cuba_Lu_province", "Guacata_Lu_province", "Guale_Lu_province", "Guantanamo_Lu_province", "Guaxabana_Wilds_province", "Hohokam_Bikeyand_province", "Holmul_Kax_province", "Huehuetoca_Milli_province", "Huixquilucan_Milli_province", "Humaya_Riverlands_province", "Inagua_Lu_province", "Isla_Pinos_Lu_province", "Jemez_Bikeyand_province", "Kaiwa_Bikeyand_province", "Kin_Kletso_Bikeyand_province", "Kohunlich_Peten_province", "Kwakina_Bikeyand_province", "Laguna_Bikeyand_province", "Las_Tunas_Lu_province", "Llano_Estacado_province", "Los_Reyes_Jurhihiiti_province", "Malinaltenanco_Milli_province", "Manitou_Bikeyand_province", "Matanzas_Lu_province", "Matlat_Milli_province", "Matsaki_Bikeyand_province", "Mayabeque_Lu_province", "Mayaimi_Lu_province", "Mesa_Verde_Bikeyand_province", "Mescalero_Bikeyand_province", "Moncaes_region", "Moron_Lu_province", "Nantan_Bikeyand_province", "Naranjo_Peten_province", "Naucalpan_Milli_province", "Navajoland_Bikeyand_province", "Ocuillan_Milli_province", "Ohkay_Owingeh_Bikeyand_province", "Oraibi_Bikeyand_province", "Otompapan_Milli_province", "Pecos_Wilds_Bikeyand_province", "Picuris_Bikeyand_province", "Pinar_Lu_province", "Placetas_Lu_province", "Potano_Lu_province", "Quarai_Bikeyand_province", "Quirigua_Ha_province", "Quivira_Bikeyand_province", "Region_315_province", "Region_319_province", "Region_349_province", "Region_400_province", "Region_469_province", "Region_472_province", "Region_481_province", "Region_604_province", "Region_640_province", "Region_774_province", "Region_784_province", "Region_806_province", "Region_807_province", "Region_818_province", "Region_821_province", "Region_829_province", "Region_836_province", "Region_838_province", "Sahuayo_Cutzani_province", "Sancti_Spiritus_Lu_province", "Sandia_Bikeyand_province", "Santa_Clara_Lu_province", "Santo_Domingo_Bikeyand_province", "Taos_Bikeyand_province", "Teotlal_Milli_province", "Tepan_Milli_province", "Tepecuacuilco_Milli_province", "Tepeya_Milli_province", "Tequesta_Lu_province", "Tetzco_Milli_province", "Tilantongo_Milli_province", "Tlahuic_Milli_province", "Tlalnepantlan_Milli_province", "To_Tlish_Bikeyand_province", "Tocobaga_Lu_province", "Tononto_Bikeyand_province", "Totonac_Milli_province", "Tshisgaye_Bikeyand_province", "Tuzigoot_Bikeyand_province", "Verde_Valley_province", "Wasteland", "Wijiji_Bikeyand_province", "Wupatki_Bikeyand_province", "Xaltocan_Milli_province", "Xilotepec_Milli_province", "Xixime_Canyons_province", "Xoconochco_Milli_province", "Zia_Bikeyand_province", "Zuni_Bikeyand_province"]

// ---------------------------------------------------------------- state
local function store() {
    try {
        if (!("dlvaMissions" in ::persistent)) ::persistent.dlvaMissions <- { reform = null, held = {}, syncretic = {}, lastTurn = -1, news = [] }
        local s = ::persistent.dlvaMissions
        foreach (k in ["held", "syncretic"]) if (!(k in s)) s[k] <- {}
        if (!("reform" in s)) s.reform <- null
        if (!("news" in s)) s.news <- []
        if (!("lastTurn" in s)) s.lastTurn <- -1
        return s
    } catch (e) { log("persistent unavailable: " + e) }
    if (!("dlvaMissionsVolatile" in getroottable())) ::dlvaMissionsVolatile <- { reform = null, held = {}, syncretic = {}, lastTurn = -1, news = [] }
    return ::dlvaMissionsVolatile
}

// ---------------------------------------------------------------- game access
local function turnNow() {
    try { return ::game.turnNumber() } catch (e) {}
    try { return ::Campaign.current().turnNumber } catch (e) {}
    return 0
}
local function yearNow() { return START_YEAR + ((turnNow() + 2) / TURNS_PER_YEAR) }
local function factions() {
    local out = []
    try {
        local n = ::game.factionCount()
        for (local i = 0; i < n; i++) { local f = ::game.faction(i); if (f != null) out.append(f) }
    } catch (e) {}
    return out
}
local function fname(f) { try { return f.name } catch (e) { return null } }
local function alive(f) {
    if (f == null) return false
    try { if (!f.valid) return false } catch (e) {}
    try { if (f.isDead) return false } catch (e) {}
    try { return f.settlementCount > 0 } catch (e) {}
    return true
}
local function isPlayer(f) { try { return f.isPlayerControlled == 1 || f.isPlayerControlled == true } catch (e) { return false } }
local function faithOf(f) {
    if (f == null) return null
    try { local n = ::game.religionName(f.religionId); if (n != null && n != "") return n.tostring().tolower() } catch (e) {}
    try { local n = f.religionName; if (n != null) return n.tostring().tolower() } catch (e) {}
    try { return ::campaign.religionName(f.religion).tostring().tolower() } catch (e) {}
    return null
}
local function faithId(f) { try { return f.religionId } catch (e) { return null } }
local function cultureOf(f) {
    try { local c = ::game.cultureName(f.cultureId); if (c != null && c != "") return c.tostring().tolower() } catch (e) {}
    try { local c = f.cultureName; if (c != null) return c.tostring().tolower() } catch (e) {}
    try { return ::game.cultureName(f.culture).tostring().tolower() } catch (e) {}
    return null
}
local function factionByName(name) {
    foreach (f in factions()) if (fname(f) == name) return f
    return null
}
local cache = { region = null, relId = {} }
local function regionByName(name) {
    if (cache.region == null) {
        cache.region = {}
        try {
            local n = ::stratMap.regionCount()
            for (local i = 0; i < n; i++) {
                local r = ::stratMap.region(i)
                if (r == null) continue
                try { cache.region[r.name] <- i } catch (e) {}
            }
        } catch (e) { log("region scan failed: " + e) }
    }
    if (!(name in cache.region)) return null
    try { return ::stratMap.region(cache.region[name]) } catch (e) { return null }
}
local function regionSettlement(r) {
    if (r == null) return null
    try { return r.settlement } catch (e) {}
    try { return r.settlementAt(0) } catch (e) {}
    return null
}
local function ownerOf(st) { try { return st.owner } catch (e) { return null } }
local function religionId(name) {
    if (name in cache.relId) return cache.relId[name]
    for (local i = 0; i < 32; i++) {
        local n = null
        try { n = ::campaign.religionName(i) } catch (e) {}
        if (n == null) try { n = ::game.religionName(i) } catch (e) {}
        if (n == null) break
        if (n.tostring().tolower() == name) { cache.relId[name] <- i; return i }
    }
    cache.relId[name] <- null
    return null
}
// share of one religion in a settlement's region, 0..1 (null if the engine refuses every form)
local function shareOf(st, rid) {
    try { return st.religion(rid).tofloat() } catch (e) {}
    try { return st.religionShare(rid).tofloat() } catch (e) {}
    try { return st.getReligion(rid).tofloat() } catch (e) {}
    return null
}
local API = { setForm = null }
local function trySet(form, st, rid, x) {
    if (form == 0) st.setReligion(rid, x)
    else if (form == 1) st.setReligionShare(rid, x)
    else st.region.setReligion(rid, x)
}
local function setShare(st, rid, v) {
    local x = v < 0.0 ? 0.0 : (v > 1.0 ? 1.0 : v)
    if (API.setForm != null) { try { trySet(API.setForm, st, rid, x); return true } catch (e) { log("set share failed: " + e); return false } }
    for (local form = 0; form < 3; form++) { try { trySet(form, st, rid, x); API.setForm = form; log("religion share setter: form " + form); return true } catch (e) {} }
    log("no religion share setter accepted")
    return false
}
local function script(cmd, rest) { try { ::game.runScriptCommand(cmd, rest); return true } catch (e) { log(cmd + " failed: " + e) } return false }
local function techHas(fn, tid) {
    try { local h = ::persistent.dlvaTech.has; return (fn in h) && (tid in h[fn]) } catch (e) {}
    return false
}
local function news(text) {
    local s = store(); s.news.insert(0, S(yearNow()) + ": " + text)
    while (s.news.len() > 30) s.news.pop()
    log(text)
    try { if ("showHistoricEvent" in ::game) ::game.showHistoricEvent("points", "Faith and Mission", text) } catch (e) { log("popup failed: " + e) }
}

// ---------------------------------------------------------------- Reformation
local function reformStart() {
    local s = store()
    if (s.reform != null || yearNow() < REFORM_YEAR) return
    local first = null, hre = null
    foreach (f in factions()) {
        if (!alive(f) || faithOf(f) != "catholic" || !techHas(fname(f), PRESS)) continue
        local c = cultureOf(f), ok = false
        foreach (rc in REFORM_CULTURES) if (rc == c) ok = true
        if (!ok) continue
        if (first == null) first = f
        if (fname(f) == "holy_roman_empire") hre = f
    }
    local o = hre != null ? hre : first
    if (o == null) return
    s.reform = { start = turnNow(), origin = fname(o) }
    news(hre != null ? "A monk at Wittenberg posts ninety-five theses. The printing presses carry them across the Empire: the Reformation has begun."
                     : "Printed pamphlets attacking Rome spread through the lands of the " + S(fname(o)) + ": the Reformation has begun.")
}
local function reformTick() {
    local s = store()
    if (s.reform == null || turnNow() - s.reform.start > REFORM_TURNS) return
    local prot = religionId("protestant"), cath = religionId("catholic")
    if (prot == null || cath == null) { log("protestant or catholic religion id not found"); return }
    local byFaction = {}
    foreach (rn in PROTESTANT_ZONE) {
        local st = regionSettlement(regionByName(rn)), o = ownerOf(st)
        if (st == null || o == null) continue
        local fn = fname(o), pr = shareOf(st, prot)
        if (pr == null) continue
        local fa = faithOf(o)
        if ((fa == "catholic" || fa == "protestant") && techHas(fn, PRESS)) {
            local cap = fa == "protestant" ? REFORM_CAP_PROTESTANT_OWNER : REFORM_CAP
            if (pr < cap) { setShare(st, prot, pr + REFORM_STEP); pr += REFORM_STEP }
        }
        if (!(fn in byFaction)) byFaction[fn] <- [0.0, 0]
        byFaction[fn][0] += pr; byFaction[fn][1] += 1
    }
    foreach (fn, v in byFaction) {
        local f = factionByName(fn)
        if (f == null || faithOf(f) != "catholic" || v[1] == 0 || v[0] / v[1] < CONVERT_AT) continue
        if (isPlayer(f)) {
            if (!(("told_" + fn) in s.held)) { s.held["told_" + fn] <- 1; news("Most of your people now follow the reformed faith. To adopt it, type sq ::dlva_missions_convert() in the console.") }
        } else if (script("set_religion", fn + " protestant")) news("The " + fn + " break with Rome and adopt the reformed faith.")
    }
}

// ---------------------------------------------------------------- colonial missions
local function missionTick() {
    local s = store(), t = turnNow()
    foreach (rn in AMERICAS) {
        local st = regionSettlement(regionByName(rn)), o = ownerOf(st)
        if (st == null || o == null) continue
        local fn = fname(o), key = rn
        if (!(key in s.held) || s.held[key][0] != fn) { s.held[key] <- [fn, t]; continue }
        if (t - s.held[key][1] < MISSION_TURNS) continue
        local rid = faithId(o)
        if (rid == null) continue
        local sh = shareOf(st, rid)
        if (sh == null || sh >= MISSION_CAP) continue
        setShare(st, rid, sh + MISSION_STEP)
        if (sh + MISSION_STEP >= SYNCRETIC_AT && !(rn in s.syncretic)) {
            s.syncretic[rn] <- [fn, faithOf(o), yearNow()]
            log(rn + " syncretic: " + S(faithOf(o)) + " under " + fn)
        }
    }
}

local function onTurn() {
    local s = store(), t = turnNow()
    if (s.lastTurn == t) return
    s.lastTurn = t
    cache.region = null
    try { reformStart(); reformTick(); missionTick() } catch (e) { log("turn failed: " + e) }
}
::events.on("FactionTurnStart", function(e) { try { if (isPlayer(e.faction)) onTurn() } catch (x) { onTurn() } })
::events.on("turnChanged", @(...) onTurn())

// ---------------------------------------------------------------- console helpers
function dlva_missions_probe() {
    log("turn " + S(turnNow()) + " year " + S(yearNow()) + " zone " + PROTESTANT_ZONE.len() + " americas " + AMERICAS.len())
    local prot = religionId("protestant"), cath = religionId("catholic")
    log("religion ids: protestant " + S(prot) + " catholic " + S(cath))
    local rn = PROTESTANT_ZONE.len() > 0 ? PROTESTANT_ZONE[0] : null
    local st = rn == null ? null : regionSettlement(regionByName(rn))
    log("sample " + S(rn) + " found " + S(st != null) + " catholic share " + S(st == null ? null : shareOf(st, cath)) + " protestant share " + S(st == null ? null : shareOf(st, prot)))
    log("reform " + S(store().reform == null ? "not started" : store().reform.origin) + ", syncretic regions " + store().syncretic.len())
    return "see system.log.txt"
}
function dlva_missions_force_turn() { store().lastTurn = -1; onTurn() }
function dlva_missions_convert() {
    local me = null
    foreach (f in factions()) if (isPlayer(f)) { me = f; break }
    if (me == null) return "no player faction"
    return script("set_religion", fname(me) + " protestant") ? "converted" : "failed, see log"
}
log("loaded")
