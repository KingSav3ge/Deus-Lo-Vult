// ============================================================================
// Faction Revival - fallen realms can return. Own M2EX script (DLVA, T!DEMARCH),
// free for other modders. Needs the event engine (::dlvaInc).
//   Restore: the player holds the old capital of a dead realm of a kindred faith.
//     A card offers to restore it for a price: the town is handed back, a new lord
//     and a small army appear, and the realm returns as an ally.
//   Exile:   a dead realm may rise by itself when its old capital is held by a
//     restless: rebel held, in turmoil, or of low order under another faith. It must not
//     be besieged or be a capital. At most one exile returns per quarter.
//   Limits:  each realm returns once, never sooner than CFG.waitQuarters after its fall.
// HOMES: faction = [old capital region, field units...]; generated from descr_strat
// and export_descr_buildings. Realms that start without land are not listed.
// Console: sq ::dlva_revival_status()   sq ::dlva_revival_force("leon")   Log: "[REVIVE]".
// ============================================================================
local CFG = { price = 8000, purse = 5000, waitQuarters = 8, askEvery = 8, exilePct = 2, turmoil = 4, order = 80, lordAge = 28 }
local HOMES = {
    antioch = ["Antioch_Province", "Sergeant Spearmen", "Sergeant Spearmen", "Sergeant Spearmen", "Sergeant Spearmen", "Peasant Archers", "Peasant Archers", "Seljuk Auxiliary", "Seljuk Auxiliary"],
    aragon = ["Zaragoza_Province", "Swordsmen Militia", "Swordsmen Militia", "Swordsmen Militia", "Swordsmen Militia", "DLVA aragon Crossbow Militia", "DLVA aragon Crossbow Militia", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    cilicia = ["Anazarbus_Province", "Byzantine Spearmen", "Byzantine Spearmen", "Byzantine Spearmen", "Byzantine Spearmen", "S Archer Militia", "S Archer Militia", "Byzantine Cavalry", "Byzantine Cavalry"],
    berbers = ["Palma_Province", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "Desert Archers", "Desert Archers", "Granadine Jinetes", "Granadine Jinetes"],
    byzantine_empire = ["Constantinople_Province", "Acritae", "Acritae", "Acritae", "Acritae", "S Archer Militia", "S Archer Militia", "Greek Militia Cavalry", "Greek Militia Cavalry"],
    cumans = ["Ojum_Province", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "ME Peasant Archers", "ME Peasant Archers", "Cuman Lancers", "Cuman Lancers"],
    denmark = ["Hedmark_Province", "Viking Raiders", "Viking Raiders", "Viking Raiders", "Viking Raiders", "Peasant Archers", "Peasant Archers", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    ayyubids = ["Damascus_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Naffatun", "Naffatun", "Sibyan al Khass", "Sibyan al Khass"],
    jerusalem = ["Jerusalem_Province", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Crossbow Militia", "Crossbow Militia", "Knights of Jerusalem", "Knights of Jerusalem"],
    england = ["London_Province", "Heavy Bill Militia", "Heavy Bill Militia", "Heavy Bill Militia", "Heavy Bill Militia", "Archer Militia", "Archer Militia", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    flanders = ["Flanders_Province", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Peasant Archers", "Peasant Archers", "Mounted Sergeants", "Mounted Sergeants"],
    france = ["Ile_de_France_Province", "DLVA france Armored Sergeants", "DLVA france Armored Sergeants", "DLVA france Armored Sergeants", "DLVA france Armored Sergeants", "Crossbow Militia", "Crossbow Militia", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    hejaz = ["Mecca_Province", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "ME Archer Militia", "ME Archer Militia", "Bedouin Camel Archers", "Bedouin Camel Archers"],
    holy_roman_empire = ["New_Province20", "Swabian Swordsmen", "Swabian Swordsmen", "Swabian Swordsmen", "Swabian Swordsmen", "Crossbow Militia", "Crossbow Militia", "Mounted Crossbowmen", "Mounted Crossbowmen"],
    hungary = ["Porolissum_Alt_Province", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "Pavise Crossbow Militia", "Pavise Crossbow Militia", "Magyar Cavalry", "Magyar Cavalry"],
    ireland = ["ne_ireland_region", "Galloglaich", "Galloglaich", "Galloglaich", "Galloglaich", "Irish Bowmen", "Irish Bowmen", "Irish Cavalry", "Irish Cavalry"],
    kyiv = ["Vicus_Venedae_Province", "Axemen", "Axemen", "Axemen", "Axemen", "EE Peasant Archers", "EE Peasant Archers", "Kazaks", "Kazaks"],
    khwarezm = ["Urgench_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    lithuania = ["Kaunas_Province", "Lithuanian Axemen", "Lithuanian Axemen", "Lithuanian Axemen", "Lithuanian Axemen", "Lithuanian Regular Crossbowmans", "Lithuanian Regular Crossbowmans", "Lithuanian Cavalry", "Lithuanian Cavalry"],
    makuria = ["Dongola_Province", "Habesha Spearmen", "Habesha Spearmen", "Habesha Spearmen", "Habesha Spearmen", "ME Archer Militia", "ME Archer Militia", "Arab Cavalry", "Arab Cavalry"],
    mayans = ["Quirigua_Ha_province", "Mayan Peasants", "Mayan Peasants", "Mayan Peasants", "Mayan Peasants", "Native Archers", "Native Archers"],
    lombard_league = ["Milan_Province", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Peasant Archers", "Peasant Archers", "Italian Cavalry Militia", "Italian Cavalry Militia"],
    almohads = ["Dorath_Province", "Berber Spearmen", "Berber Spearmen", "Berber Spearmen", "Berber Spearmen", "ME Crossbow Militia", "ME Crossbow Militia", "Granadine CB Cav", "Granadine CB Cav"],
    norway = ["Hordaland_Province", "Norse Swordsmen", "Norse Swordsmen", "Norse Swordsmen", "Norse Swordsmen", "Peasant Archers", "Peasant Archers", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    persians = ["Hamadan_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    poland = ["Krakow_Province", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "EE Crossbow Militia", "EE Crossbow Militia", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    portugal = ["Coimbra_Province", "Lusitanian Javelinmen", "Lusitanian Javelinmen", "Lusitanian Javelinmen", "Lusitanian Javelinmen", "DLVA portugal Crossbow Militia", "DLVA portugal Crossbow Militia", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    novgorod = ["Novgorod_Province", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "EE Peasant Archers", "EE Peasant Archers", "Kazaks", "Kazaks"],
    scotland = ["Perth_Province", "Highlanders", "Highlanders", "Highlanders", "Highlanders", "Peasant Archers", "Peasant Archers", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    sicily = ["Palermo_Province", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Pavise Crossbow Militia", "Pavise Crossbow Militia", "Italian Cavalry Militia", "Italian Cavalry Militia"],
    castile = ["Burgos_Province", "Swordsmen Militia", "Swordsmen Militia", "Swordsmen Militia", "Swordsmen Militia", "Crossbow Militia", "Crossbow Militia", "Mounted Crossbowmen", "Mounted Crossbowmen"],
    georgia = ["Tbilisi_Province", "Caucasian Mountaineers", "Caucasian Mountaineers", "Caucasian Mountaineers", "Caucasian Mountaineers", "EE Archer Militia", "EE Archer Militia", "Monaspa Lancers", "Monaspa Lancers"],
    rum = ["Konya_Province", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Naffatun", "Naffatun", "iqta'dar", "iqta'dar"],
    venice = ["Venice_Province", "Pisan and Geonese sailors", "Pisan and Geonese sailors", "Pisan and Geonese sailors", "Pisan and Geonese sailors", "Peasant Archers", "Peasant Archers", "Italian Cavalry Militia", "Italian Cavalry Militia"],
    vladimir = ["Agathyrsi_Province", "Axemen", "Axemen", "Axemen", "Axemen", "EE Peasant Archers", "EE Peasant Archers", "Kazaks", "Kazaks"],
    wales = ["Powys_Province", "Morgannwg Spearmen", "Morgannwg Spearmen", "Morgannwg Spearmen", "Morgannwg Spearmen", "Archer Militia", "Archer Militia", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    leon = ["Leon_Province", "Swordsmen Militia", "Swordsmen Militia", "Swordsmen Militia", "Swordsmen Militia", "Crossbow Militia", "Crossbow Militia", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    navarre = ["Pamplona_Province", "Javelinmen", "Javelinmen", "Javelinmen", "Javelinmen", "Crossbow Militia", "Crossbow Militia", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    cahokia = ["Quarai_Bikeyand_province", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Island Bowmen", "Island Bowmen"],
    caddo_communities = ["Chish_Bikeyand_province", "Holkan Spearmen", "Holkan Spearmen", "Holkan Spearmen", "Holkan Spearmen", "DLVA caddo_communities Sinew-Backed Archers", "DLVA caddo_communities Sinew-Backed Archers"],
    ancestral_wichita_communities = ["Zia_Bikeyand_province", "Plains War Party", "Plains War Party", "Plains War Party", "Plains War Party", "Plains Bowmen", "Plains Bowmen"],
    ancestral_pawnee_communities = ["DLVA_Central_Plains_Region", "Bolas Hunters", "Bolas Hunters", "Bolas Hunters", "Bolas Hunters", "Plains Bowmen", "Plains Bowmen"],
    ancestral_pueblo_communities = ["Verde_Valley_province", "Poison Dart Hunters", "Poison Dart Hunters", "Poison Dart Hunters", "Poison Dart Hunters", "Plains Bowmen", "Plains Bowmen"],
    iroquoian_communities = ["DLVA_New_York_Woodlands_Region", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Island Bowmen", "Island Bowmen"],
    mikmaq_communities = ["DLVA_Maritime_Woodlands_Region", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Island Bowmen", "Island Bowmen"],
    abenaki_communities = ["DLVA_Northern_New_England_Region", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Island Bowmen", "Island Bowmen"],
    taino_chiefdoms = ["Matanzas_Lu_province", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Native Archers", "Native Archers"],
    timucua_communities = ["Mayaimi_Lu_province", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Island Bowmen", "Island Bowmen"],
    sweden = ["Uppland_Province", "Viking Raiders", "Viking Raiders", "Viking Raiders", "Viking Raiders", "Peasant Archers", "Peasant Archers", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    cree_communities = ["DLVA_James_Bay_Region", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Island Bowmen", "Island Bowmen"],
    ancestral_anishinaabe_communities = ["DLVA_Great_Lakes_Region", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Island Bowmen", "Island Bowmen"],
    ottawa_valley_communities = ["DLVA_Ottawa_Valley_Region", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Island Bowmen", "Island Bowmen"],
    ancestral_innu_communities = ["DLVA8_Manicouagan_Coastal_District_West_District_Region", "Holkan Spearmen", "Holkan Spearmen", "Holkan Spearmen", "Holkan Spearmen", "Americas Bowmen", "Americas Bowmen"],
    northern_plains_communities = ["DLVA8_Assiniboine_Interior_South_District_Region", "Plains War Party", "Plains War Party", "Plains War Party", "Plains War Party", "DLVA northern_plains_communities Sinew-Backed Archers", "DLVA northern_plains_communities Sinew-Backed Archers"],
    upper_mississippi_communities = ["DLVA_Upper_Mississippi_Region", "DLVA upper_mississippi_communities Americas Club Warriors", "DLVA upper_mississippi_communities Americas Club Warriors", "DLVA upper_mississippi_communities Americas Club Warriors", "DLVA upper_mississippi_communities Americas Club Warriors", "Island Bowmen", "Island Bowmen"],
    cundiboyacense_communities = ["DLVA_Cundiboyacense_Region", "Heavy Atlatl Warriors", "Heavy Atlatl Warriors", "Heavy Atlatl Warriors", "Heavy Atlatl Warriors", "Americas Bowmen", "Americas Bowmen"],
    sierra_nevada_communities = ["DLVA_Sierra_Nevada_Region", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Bowmen", "Americas Bowmen"],
    sinu_san_jorge_chiefdoms = ["DLVA_Sinu_San_Jorge_Region", "Heavy Atlatl Warriors", "Heavy Atlatl Warriors", "Heavy Atlatl Warriors", "Heavy Atlatl Warriors", "Americas Bowmen", "Americas Bowmen"],
    marajoara_chiefdoms = ["DLVA_Marajo_Region", "Blowgun Hunters", "Blowgun Hunters", "Blowgun Hunters", "Blowgun Hunters", "Native Archers", "Native Archers"],
    bohemia = ["Prague_Province", "Halberd Militia", "Halberd Militia", "Halberd Militia", "Halberd Militia", "Crossbow Militia", "Crossbow Militia", "Mounted Sergeants", "Mounted Sergeants"],
    serbia = ["Ras_Province", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "Pavise Crossbow Militia", "Pavise Crossbow Militia", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    bosnia = ["Sarajevo_Province", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "Pavise Crossbow Militia", "Pavise Crossbow Militia", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    brittany = ["Maine_Province", "Sergeant Swordsmen", "Sergeant Swordsmen", "Sergeant Swordsmen", "Sergeant Swordsmen", "Crossbow Militia", "Crossbow Militia", "Mounted Sergeants", "Mounted Sergeants"],
    toulouse = ["Toulouse_Province", "Sergeant Swordsmen", "Sergeant Swordsmen", "Sergeant Swordsmen", "Sergeant Swordsmen", "Crossbow Militia", "Crossbow Militia", "Mounted Sergeants", "Mounted Sergeants"],
    genoa = ["Genoa_Province", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Peasant Archers", "Peasant Archers", "Italian Cavalry Militia", "Italian Cavalry Militia"],
    florence = ["Florence_Province", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Peasant Archers", "Peasant Archers", "DLVA florence Italian Cavalry Militia", "DLVA florence Italian Cavalry Militia"],
    pisa = ["Pisa_Province", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Peasant Archers", "Peasant Archers", "Italian Cavalry Militia", "Italian Cavalry Militia"],
    siena = ["Siena_Province", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Peasant Archers", "Peasant Archers", "Italian Cavalry Militia", "Italian Cavalry Militia"],
    iceland = ["Islanda_Province", "Swordstaff Militia", "Swordstaff Militia", "Swordstaff Militia", "Swordstaff Militia", "Peasant Archers", "Peasant Archers", "Svenner", "Svenner"],
    abbasids = ["Baghdad_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Arab Cavalry", "Arab Cavalry"],
    zengids_aleppo = ["Aleppo_Province", "al Ashair", "al Ashair", "al Ashair", "al Ashair", "Naffatun", "Naffatun", "iqta'dar", "iqta'dar"],
    zengids_mosul = ["Mosul_Province", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Naffatun", "Naffatun", "iqta'dar", "iqta'dar"],
    tripoli = ["Tartus_Province", "DLVA tripoli Sergeant Spearmen", "DLVA tripoli Sergeant Spearmen", "DLVA tripoli Sergeant Spearmen", "DLVA tripoli Sergeant Spearmen", "Peasant Archers", "Peasant Archers", "Seljuk Auxiliary", "Seljuk Auxiliary"],
    qara_khitai = ["DLVA9_East_Samarkand_Region", "ME Halberd Militia", "ME Halberd Militia", "ME Halberd Militia", "ME Halberd Militia", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    ghurids = ["DLVA9_East_Ghor_Region", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    volga_bulgaria = ["Iyrkae_Province", "ME Peasants", "ME Peasants", "ME Peasants", "ME Peasants", "ME Archer Militia", "ME Archer Militia", "Cuman Lancers", "Cuman Lancers"],
    zagwe = ["Lalibela_Province", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "ME Archer Militia", "ME Archer Militia", "Arab Cavalry", "Arab Cavalry"],
    kanem = ["Ischeri_Province", "ME Peasants", "ME Peasants", "ME Peasants", "ME Peasants", "Desert Archers", "Desert Archers", "Saharan Horsemen", "Saharan Horsemen"],
    halych = ["Bulanes_Province", "Axemen", "Axemen", "Axemen", "Axemen", "EE Peasant Archers", "EE Peasant Archers", "Druzhina", "Druzhina"],
    polotsk = ["Region_320_province", "Axemen", "Axemen", "Axemen", "Axemen", "EE Peasant Archers", "EE Peasant Archers", "Kazaks", "Kazaks"],
    smolensk = ["Savari_Province", "Axemen", "Axemen", "Axemen", "Axemen", "EE Peasant Archers", "EE Peasant Archers", "Kazaks", "Kazaks"],
    volhynia = ["Region_321_province", "Axemen", "Axemen", "Axemen", "Axemen", "EE Peasant Archers", "EE Peasant Archers", "Druzhina", "Druzhina"],
    chernihiv = ["Gerrhos_Province", "Axemen", "Axemen", "Axemen", "Axemen", "EE Peasant Archers", "EE Peasant Archers", "DLVA chernihiv Druzhina", "DLVA chernihiv Druzhina"],
    ryazan = ["Melanchlainopolis_Province", "Axemen", "Axemen", "Axemen", "Axemen", "EE Peasant Archers", "EE Peasant Archers", "Kazaks", "Kazaks"],
    salghurids = ["Shiraz_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    kerman_seljuks = ["Kerman_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    ahlatshahs = ["Van_Province", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Naffatun", "Naffatun", "Turkomans", "Turkomans"],
    bavandids = ["Amol_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    shirvan = ["Chadacha_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    kilwa = ["DLVA8_EA_Horn_11_Region", "Yemani Javelinmen", "Yemani Javelinmen", "Yemani Javelinmen", "Yemani Javelinmen", "ME Archer Militia", "ME Archer Militia", "Arab Cavalry", "Arab Cavalry"],
    ghana = ["DLVA8_EA_Upper_Guinea_02_Region", "ME Peasants", "ME Peasants", "ME Peasants", "ME Peasants", "Desert Archers", "Desert Archers", "Tuareg Camel Spearmens", "Tuareg Camel Spearmens"],
    pomerania = ["Stettin_Province", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "EE Crossbow Militia", "EE Crossbow Militia", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    thomond = ["Leinster_Province", "Galloglaich", "Galloglaich", "Galloglaich", "Galloglaich", "Irish Bowmen", "Irish Bowmen", "Irish Scouts", "Irish Scouts"],
    desmond = ["Kerry_Province", "Viking Raiders", "Viking Raiders", "Viking Raiders", "Viking Raiders", "Irish Bowmen", "Irish Bowmen", "Irish Scouts", "Irish Scouts"],
    austria = ["Linz_Province", "Halberd Militia", "Halberd Militia", "Halberd Militia", "Halberd Militia", "Crossbow Militia", "Crossbow Militia", "Mounted Sergeants", "Mounted Sergeants"],
    cenel_neogain = ["Cheruscium_Province", "Cruitearan Gorm", "Cruitearan Gorm", "Cruitearan Gorm", "Cruitearan Gorm", "Irish Bowmen", "Irish Bowmen", "Irish Scouts", "Irish Scouts"],
    carinthia = ["Klagenfurt_Province", "Halberd Militia", "Halberd Militia", "Halberd Militia", "Halberd Militia", "Crossbow Militia", "Crossbow Militia", "Mounted Sergeants", "Mounted Sergeants"],
    hainaut = ["Hainaut_Province", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Peasant Archers", "Peasant Archers", "Mounted Sergeants", "Mounted Sergeants"],
    sinjar = ["Gorbatha_Province", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Naffatun", "Naffatun", "Turkomans", "Turkomans"],
    saltuqids = ["Erzurum_Province", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Naffatun", "Naffatun", "Turkomans", "Turkomans"],
    mengujekids = ["Erzincan_Province", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Naffatun", "Naffatun", "Turkomans", "Turkomans"],
    inalids = ["Diyarbakir_Province", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Turkish Javelinmen", "Naffatun", "Naffatun", "Turkomans", "Turkomans"],
    derbent = ["Derbent_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkmen Tribesmen", "Turkmen Tribesmen"],
    ahmadilis = ["Maragheh_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    khuzestan = ["Ahvaz_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    yazd = ["Yazd_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    kish = ["Kish_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    hormuz = ["Hormuz_Province", "DLVA hormuz Kurdish Javelinmen", "DLVA hormuz Kurdish Javelinmen", "DLVA hormuz Kurdish Javelinmen", "DLVA hormuz Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    nishapur = ["Nishapur_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Turkomans", "Turkomans"],
    sultan_shah = ["Merv_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "DLVA sultan_shah Turkomans", "DLVA sultan_shah Turkomans"],
    uyunids = ["Al_Hasa_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Bedouin Horsemen", "Bedouin Horsemen"],
    uyunids_qatif = ["Bahrain_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Bedouin Horsemen", "Bedouin Horsemen"],
    nabhani = ["Rhegma_Province", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "ME Archer Militia", "ME Archer Militia", "Bedouin Horsemen", "Bedouin Horsemen"],
    hadramawt = ["Sadasara_Province", "DLVA hadramawt Yemani Javelinmen", "DLVA hadramawt Yemani Javelinmen", "DLVA hadramawt Yemani Javelinmen", "DLVA hadramawt Yemani Javelinmen", "ME Archer Militia", "ME Archer Militia", "Bedouin Horsemen", "Bedouin Horsemen"],
    hamdanids = ["Sanaa_Province", "Yemani Javelinmen", "Yemani Javelinmen", "Yemani Javelinmen", "Yemani Javelinmen", "ME Archer Militia", "ME Archer Militia", "Bedouin Horsemen", "Bedouin Horsemen"],
    alania = ["Abunis_Province", "Circassian Foot", "Circassian Foot", "Circassian Foot", "Circassian Foot", "EE Archer Militia", "EE Archer Militia", "Alan Horse Archers", "Alan Horse Archers"],
    turov_pinsk = ["Igyllionium_Province", "Axemen", "Axemen", "Axemen", "Axemen", "EE Peasant Archers", "EE Peasant Archers", "Kazaks", "Kazaks"],
    pereyaslavl = ["Amadoca_Province", "Axemen", "Axemen", "Axemen", "Axemen", "EE Peasant Archers", "EE Peasant Archers", "Kazaks", "Kazaks"],
    ancona = ["Ancona_Province", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Armored Sergeants", "Peasant Archers", "Peasant Archers", "Italian Cavalry Militia", "Italian Cavalry Militia"],
    fezzan = ["Sabae_Africa_Province", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "Kurdish Javelinmen", "ME Archer Militia", "ME Archer Militia", "Saharan Horsemen", "Saharan Horsemen"],
    gao = ["Nigira_Province", "ME Peasants", "ME Peasants", "ME Peasants", "ME Peasants", "Desert Archers", "Desert Archers", "Tuareg Camel Spearmens", "Tuareg Camel Spearmens"],
    soso = ["DLVA8_EA_Upper_Guinea_04_Region", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "Desert Archers", "Desert Archers", "Tuareg Camel Spearmens", "Tuareg Camel Spearmens"],
    kano = ["DLVA8_EA_Cameroon_Chad_01_Region", "ME Peasants", "ME Peasants", "ME Peasants", "ME Peasants", "DLVA kano Desert Archers", "DLVA kano Desert Archers", "Tuareg Camel Spearmens", "Tuareg Camel Spearmens"],
    ife = ["DLVA8R_Ife_Core_Region", "ME Peasants", "ME Peasants", "ME Peasants", "ME Peasants", "ME Archer Militia", "ME Archer Militia"],
    benin = ["DLVA8R_Benin_Core_Region", "ME Peasants", "ME Peasants", "ME Peasants", "ME Peasants", "ME Archer Militia", "ME Archer Militia"],
    daju = ["DLVA8_EA_Sudan_Fringe_02_Region", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "Forest Archers", "Forest Archers", "Tuareg Camel Spearmens", "Tuareg Camel Spearmens"],
    mixtec = ["Moncaes_region", "Heavy Atlatl Warriors", "Heavy Atlatl Warriors", "Heavy Atlatl Warriors", "Heavy Atlatl Warriors", "Aztec Archers", "Aztec Archers"],
    tututepec = ["Region_640_province", "Poison Dart Hunters", "Poison Dart Hunters", "Poison Dart Hunters", "Poison Dart Hunters", "Aztec Archers", "Aztec Archers"],
    zapotecs = ["Tetzco_Milli_province", "Heavy Atlatl Warriors", "Heavy Atlatl Warriors", "Heavy Atlatl Warriors", "Heavy Atlatl Warriors", "Americas Bowmen", "Americas Bowmen"],
    culhuacan = ["Chiapan_Milli_province", "Poison Dart Hunters", "Poison Dart Hunters", "Poison Dart Hunters", "Poison Dart Hunters", "Aztec Archers", "Aztec Archers"],
    cholula = ["Amaxac_Tlalli_province", "Aztec Spear Throwers", "Aztec Spear Throwers", "Aztec Spear Throwers", "Aztec Spear Throwers", "Tlaxcalan Spear Throwers", "Tlaxcalan Spear Throwers"],
    mayapan = ["Matlat_Milli_province", "Mayan Peasants", "Mayan Peasants", "Mayan Peasants", "Mayan Peasants", "Native Archers", "Native Archers"],
    cihuatan = ["Cholollan_Milli_province", "DLVA cihuatan Americas Spear Warriors", "DLVA cihuatan Americas Spear Warriors", "DLVA cihuatan Americas Spear Warriors", "DLVA cihuatan Americas Spear Warriors", "Native Archers", "Native Archers"],
    etowah = ["Placetas_Lu_province", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Island Bowmen", "Island Bowmen"],
    moundville = ["Quivira_Bikeyand_province", "Holkan Spearmen", "Holkan Spearmen", "Holkan Spearmen", "Holkan Spearmen", "Island Bowmen", "Island Bowmen"],
    santarem = ["DLVA8_Lower_Amazon_Region", "Blowgun Hunters", "Blowgun Hunters", "Blowgun Hunters", "Blowgun Hunters", "Americas Bowmen", "Americas Bowmen"],
    norse_greenland = ["DLVA8_Eiriksfjord_District_Region", "Swordstaff Militia", "Swordstaff Militia", "Swordstaff Militia", "Swordstaff Militia", "Peasant Archers", "Peasant Archers", "Svenner", "Svenner"],
    duklja = ["Kotor_Province", "EE Peasants", "EE Peasants", "EE Peasants", "EE Peasants", "Pavise Crossbow Militia", "Pavise Crossbow Militia", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    estonians = ["Tartu_Province", "EE Peasants", "EE Peasants", "EE Peasants", "EE Peasants", "Baltic Archers", "Baltic Archers", "Lithuanian Cavalry", "Lithuanian Cavalry"],
    semigallians = ["Region_316_province", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "Baltic Archers", "Baltic Archers", "L Cavalry Militia", "L Cavalry Militia"],
    prussians = ["Gepidae_Kome_Province", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "EE Spear Militia", "Baltic Archers", "Baltic Archers", "DLVA prussians Lithuanian Cavalry", "DLVA prussians Lithuanian Cavalry"],
    perm = ["DLVA8_EA_Eastern_Highland_Fringe_01_Region", "EE Peasants", "EE Peasants", "EE Peasants", "EE Peasants", "DLVA perm Baltic Hunters", "DLVA perm Baltic Hunters", "Lithuanian Cavalry", "Lithuanian Cavalry"],
    mordvins = ["Boudini_Province", "EE Peasants", "EE Peasants", "EE Peasants", "EE Peasants", "Baltic Hunters", "Baltic Hunters", "Lithuanian Cavalry", "Lithuanian Cavalry"],
    damot = ["DLVA8_EA_Horn_01_Region", "ME Peasants", "ME Peasants", "ME Peasants", "ME Peasants", "ME Archer Militia", "ME Archer Militia", "Desert Cavalry", "Desert Cavalry"],
    shewa = ["DLVA8_EA_Horn_06_Region", "Muslim Swordsmen", "Muslim Swordsmen", "Muslim Swordsmen", "Muslim Swordsmen", "ME Archer Militia", "ME Archer Militia", "Desert Cavalry", "Desert Cavalry"],
    manden = ["DLVA8_EA_Upper_Guinea_03_Region", "ME Peasants", "ME Peasants", "ME Peasants", "ME Peasants", "Desert Archers", "Desert Archers", "Tuareg Camel Spearmens", "Tuareg Camel Spearmens"],
    djenne = ["DLVA8_EA_Gold_Coast_Bight_01_Region", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "ME Spear Militia", "Desert Archers", "Desert Archers", "Tuareg Camel Spearmens", "Tuareg Camel Spearmens"],
    champagne = ["Naix_Province", "Sergeant Swordsmen", "Sergeant Swordsmen", "Sergeant Swordsmen", "Sergeant Swordsmen", "Peasant Archers", "Peasant Archers", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    savoy = ["Turin_Province", "Sergeant Swordsmen", "Sergeant Swordsmen", "Sergeant Swordsmen", "Sergeant Swordsmen", "Pavise Crossbow Militia", "Pavise Crossbow Militia", "Italian Cavalry Militia", "Italian Cavalry Militia"],
    cajamarca = ["DLVA8_Lower_Negro_Region", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Bowmen", "Americas Bowmen"],
    burgundy = ["Burgundy_Province", "Sergeant Swordsmen", "Sergeant Swordsmen", "Sergeant Swordsmen", "Sergeant Swordsmen", "Crossbow Militia", "Crossbow Militia", "Mounted Sergeants", "Mounted Sergeants"],
    montferrat = ["Montferrat_Province", "Halberd Militia", "Halberd Militia", "Halberd Militia", "Halberd Militia", "Pavise Crossbow Militia", "Pavise Crossbow Militia", "Italian Cavalry Militia", "Italian Cavalry Militia"],
    brandenburg = ["Brandenburg_Province", "Swabian Swordsmen", "Swabian Swordsmen", "Swabian Swordsmen", "Swabian Swordsmen", "Crossbow Militia", "Crossbow Militia", "Mounted Crossbowmen", "Mounted Crossbowmen"],
    chimor = ["Chimor_Province", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Dart Throwers", "Americas Bowmen", "Americas Bowmen"],
    igbo_ukwu_communities = ["DLVA8_EA_Congo_Basin_07_Region", "ME Peasants", "ME Peasants", "ME Peasants", "ME Peasants", "ME Archer Militia", "ME Archer Militia"],
    ntusi_communities = ["DLVA8_EA_African_Great_Lakes_02_Region", "ME Peasants", "ME Peasants", "ME Peasants", "ME Peasants", "ME Archer Militia", "ME Archer Militia"],
    aztalan_communities = ["DLVA8_Illinois_Wabash_Region", "Holkan Spearmen", "Holkan Spearmen", "Holkan Spearmen", "Holkan Spearmen", "Island Bowmen", "Island Bowmen"],
    guayabo_communities = ["Region_774_province", "Holkan Spearmen", "Holkan Spearmen", "Holkan Spearmen", "Holkan Spearmen", "Americas Bowmen", "Americas Bowmen"]
}
local function I() { return ::dlvaInc }
local function wanted(id) { try { return ::dlvaOptionOn(id) } catch (e) { return true } }      // dlva_02_options, when present
local function log(m) { try { println("[REVIVE] " + m) } catch (e) {} }
local function st() { return I().store("revival", { fell = {}, asked = {}, back = {} }) }
local function byName(n) { foreach (f in I().factions()) { try { if (f.name == n) return f } catch (e) {} } return null }
local function dead(f) { try { return f != null && f.settlementCount == 0 && f.characterCount == 0 } catch (e) { return false } }
local MUSLIM = { islam = true, shia = true, ibadi = true }
local CHRISTIAN = { catholic = true, orthodox = true, oriental = true, nestorian = true, protestant = true }
local function kin(f) {
    local n = ""
    try { n = ::game.religionName(f.religionId).tolower() } catch (e) {}
    return n in MUSLIM ? "muslim" : (n in CHRISTIAN ? "christian" : n)
}
local function isSlave(f) { try { return f.name == "slave" } catch (e) { return false } }
local function relate(a, b, word) {
    try { return ::Campaign.current().setStance(::Enum.DiplomaticRelation[word], a, b) } catch (e) { log(word + " failed: " + e) }
    return false
}
local RING = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1], [2, 0], [-2, 0], [0, 2], [0, -2], [2, 2], [-2, -2], [3, 0], [-3, 0], [0, 3], [0, -3]]
// A free tile of the town's own region, or null.
local function freeTile(s) {
    foreach (d in RING) {
        local x = s.tileX + d[0], y = s.tileY + d[1]
        try { if (::game.isTileFree(x, y) && ::game.tileRegionId(x, y) == s.regionId) return [x, y] } catch (e) {}
    }
    return null
}
local function lordName(f) {          // a name from the realm's own dead, so it is always in its name list
    local out = null
    try {
        for (local i = 0; i < f.characterRecordCount && i < 60; i++) {
            local r = f.characterRecord(i)
            if (r != null && r.isMale && r.shortName != "") { out = [r.shortName, r.lastName == null ? "" : r.lastName]; if (I().roll100() < 30) break }
        }
    } catch (e) { log("name search: " + e) }
    return out
}
local function revive(f, s, patron) {
    local home = HOMES[f.name], tile = freeTile(s), who = lordName(f), guard = -1, ctype = 7, old = null, was = 2
    try { guard = ::units.generalUnit(f.id, false).index } catch (e) {}
    if (tile == null || who == null || guard < 0) { log(f.name + " cannot return now: no free tile, name or bodyguard"); return false }
    try { ctype = ::Enum.CharacterType.namedCharacter } catch (e) {}
    try { old = s.owner; was = f.status; f.status = 0 } catch (e) { log("status: " + e); return false }
    local army = null
    try { army = f.spawnArmy(who[0], who[1], ctype, "", "", tile[0], tile[1], CFG.lordAge, true, 0, guard, 2, 0, 0, -1) } catch (e) { log("army: " + e) }
    if (army == null) { try { f.status = was } catch (e) {} log(f.name + ": no army, nothing changed"); return false }
    local given = false
    try { given = s.changeOwner(f, false) != false && s.owner.id == f.id } catch (e) { log("town: " + e) }
    if (!given) {                     // undo: leave no landless ghost behind
        try { army.leader.kill() } catch (e) {}
        try { f.status = was } catch (e) {}
        log(f.name + ": town not handed over, undone")
        return false
    }
    for (local i = 1; i < home.len(); i++) { try { army.createUnit(home[i], 1, 0, 0, -1) } catch (e) { log(home[i] + ": " + e) } }
    try { if (army.leader != null) f.setLeader(army.leader.record, true) } catch (e) { log("leader: " + e) }
    try { f.money = CFG.purse } catch (e) {}
    st().back[f.name] <- I().quarter()
    if (patron != null) {
        relate(f, patron, "peace"); relate(f, patron, "alliance")
        try { f.setStandingTowards(patron, 0.8); patron.setStandingTowards(f, 0.6) } catch (e) {}
    } else if (old != null && !isSlave(old)) relate(f, old, "war")
    local text = I().fname(f) + " lives again. " + who[0] + " has been acclaimed lord at " + I().townName(s) +
        (patron != null ? (", restored by " + I().fname(patron) + ".") : ", and the exiles have come home under arms.")
    local ids = [f.id]
    if (patron != null) ids.append(patron.id)
    if (old != null) ids.append(old.id)
    I().news("A fallen realm returns", text, ids, s.regionId)
    log(text)
    return true
}
// The town, when this realm is dead and may return; else null.
local function ready(name, q) {
    local S = st()
    if (name in S.back || !(name in S.fell) || q - S.fell[name] < CFG.waitQuarters) return null
    local s = I().settlementOf(I().region(HOMES[name][0]))
    if (s == null) return null
    try { if (s.siegeCount > 0 || s.isCapital) return null } catch (e) { return null }
    return s
}
I().handle("revival", {
    function accept(d) {
        local f = byName(d.name), p = I().factionById(d.fid), s = ready(d.name, I().quarter())
        if (f == null || p == null || s == null || I().ownerId(s) != p.id || !dead(f)) return
        if (p.money < CFG.price) { I().news("The treasury is short", "There is not enough gold to restore " + I().fname(f) + ".", [p.id]); return }
        if (revive(f, s, p)) p.money = p.money - CFG.price
        else I().news("The restoration fails", "No lord of " + I().fname(f) + " could be found to take up the crown. Your gold is not spent.", [p.id])
    },
    function decline(d) {},
    function ai(d) { return false }
})
local function step(q) {
    local S = st(), p = I().player(), asked = false, risen = false
    foreach (name, home in HOMES) {
        if (name in S.back) continue
        local f = byName(name)
        if (f == null || !dead(f)) { if (name in S.fell) S.fell.$rawdelete(name); continue }
        if (!(name in S.fell)) { S.fell[name] <- q; continue }
        local s = ready(name, q)
        if (s == null) continue
        local o = s.owner
        if (p != null && o.id == p.id && kin(o) == kin(f)) {
            if (asked || p.money < CFG.price || (name in S.asked && q - S.asked[name] < CFG.askEvery)) continue
            S.asked[name] <- q; asked = true
            I().ask("revival", p.id, "Restore " + I().fname(f) + "?",
                "You hold " + I().townName(s) + ", once the seat of " + I().fname(f) + ". Its last followers ask you to raise a lord of the old house.\n\nAccept: pay " + CFG.price +
                " florins and give up the town. The realm returns as your ally.\nDecline: keep the town.", { name = name, fid = p.id })
            continue
        }
        local angry = false
        try { angry = isSlave(o) || s.turmoil >= CFG.turmoil || (kin(o) != kin(f) && s.publicOrderLastTurn < CFG.order) } catch (e) {}
        if (angry && !risen && wanted("exiles") && I().roll100() < CFG.exilePct) risen = revive(f, s, null)
    }
}
I().onQuarter(function(q) { try { step(q) } catch (e) { log("step: " + e) } })
::dlva_revival_status <- function() {
    local out = ""
    foreach (n, q in st().fell) out += n + " fell " + I().label(q) + (n in st().back ? ", returned" : "") + "\n"
    log(out); return out
}
::dlva_revival_force <- function(name) {
    local f = byName(name)
    if (!(name in HOMES) || !dead(f)) return "not a fallen realm"
    local s = I().settlementOf(I().region(HOMES[name][0]))
    return s != null && revive(f, s, null) ? "returned" : "failed, see the log"
}
log("loaded: " + HOMES.len() + " realms")
