// ============================================================================
// Unit Upgrades - veterans can be re-equipped as better troops, and regiments can
// be named. Own M2EX script (DLVA, T!DEMARCH), free for other modders.
// Needs the event engine (::dlvaInc) and the panel kit (::dlvaUI.kit).
//   A unit qualifies when it stands in one of your towns, the town has at least one
//   of the better unit ready to recruit, the realm may field it, the men have enough
//   chevrons, and you can pay: the difference in recruitment cost plus a fee.
//   It keeps its losses, spends the chevrons, and uses up one unit from the town's pool.
//   AI realms follow the same rules at a low rate.
// PATHS: unit = [[better unit, chevrons needed], ...], nearest step first. Drafted from
// export_descr_unit by tools/build_upgrades.py; edit freely.
// Console: sq ::dlva_upgrades_status()   Log: "[UPGRADE]".
// ============================================================================
local MOD = "Deus_Lo_Vult_Ascendance_Beta_1180"     // AI upgrades run under this mod only
local CFG = { fee = 0.2, least = 150, shown = 3, aiFrom = 1184, aiPct = 25, aiMax = 2, aiReserve = 4 }
local PATHS = {
    ["Mailed Knights"] = [["Feudal Knights", 2], ["Norman Knights", 2], ["DLVA france Feudal Knights", 2], ["DLVA antioch Feudal Knights", 2], ["DLVA papal_states Feudal Knights", 2], ["Broken Lances", 2], ["Knights of Tripoli", 2], ["English Knights", 4], ["Chivalric Knights", 4], ["Portuguese Knights", 4], ["Constable of Jerusalem", 4], ["DLVA montferrat Chivalric Knights", 4], ["Ritterbruder", 4], ["Imperial Knights", 4], ["TO Bodyguard", 6], ["Famiglia Ducale", 6], ["Gendarmes", 6]],
    ["Feudal Knights"] = [["Knights of Tripoli", 2], ["E Chivalric Knights", 2], ["English Knights", 2], ["Chivalric Knights", 2], ["Portuguese Knights", 2], ["Constable of Jerusalem", 2], ["Ritterbruder", 2], ["Imperial Knights", 4], ["TO Bodyguard", 4], ["Famiglia Ducale", 4], ["Gendarmes", 4], ["Royal Banderium", 6], ["DLVA burgundy Gendarmes", 6], ["Gothic Knights", 6]],
    ["Norman Knights"] = [["Chivalric Knights", 2]],
    ["Chivalric Knights"] = [["Gendarmes", 2], ["DLVA burgundy Gendarmes", 4], ["Lancers", 4]],
    ["Imperial Knights"] = [["Gothic Knights", 4]],
    ["Noble Knights"] = [["Gendarmes", 2], ["DLVA burgundy Gendarmes", 2], ["Lancers", 4]],
    ["Demi Lancers"] = [["Feudal Knights", 4], ["English Knights", 6]],
    ["Gendarmes"] = [["Lancers", 2]],
    ["Italian MAA"] = [["Famiglia Ducale", 4]],
    ["Broken Lances"] = [["Famiglia Ducale", 4]],
    ["Italian Cavalry Militia"] = [["Stradiots", 2], ["Mailed Knights", 4], ["Italian MAA", 6], ["DLVA papal_states Feudal Knights", 6]],
    ["Druzhina"] = [["Polish Knights", 4]],
    ["EE Cavalry Militia"] = [["Druzhina", 6], ["DLVA moscow Druzhina", 6], ["DLVA chernihiv Druzhina", 6]],
    ["E Chivalric Knights"] = [["Royal Banderium", 2]],
    ["Polish Nobles"] = [["Polish Guard", 2]],
    ["Polish Knights"] = [["Polish Guard", 2]],
    ["Polish Retainers"] = [["Lithuanian Regular Cavalry", 2], ["Dievas Guard", 4], ["Polish Knights", 6]],
    ["Conquistadores"] = [["English Knights", 2], ["Chivalric Knights", 2], ["Portuguese Knights", 2], ["DLVA new_spain Chivalric Knights", 4], ["Gendarmes", 6]],
    ["Huscarls"] = [["Feudal Knights", 2], ["Armored Clergy", 4], ["Chivalric Knights", 4]],
    ["Knights Templar"] = [["Famiglia Ducale", 2], ["Gendarmes", 2], ["Polish Guard", 4], ["Royal Banderium", 4], ["DLVA burgundy Gendarmes", 4], ["Lancers", 6]],
    ["Knights Hospitaller"] = [["Famiglia Ducale", 2], ["Gendarmes", 2], ["Polish Guard", 4], ["Royal Banderium", 4], ["DLVA burgundy Gendarmes", 4], ["Lancers", 6]],
    ["Merchant Cavalry Militia"] = [["Hussars", 2], ["Polish Retainers", 2], ["Ducal Cavalry", 2], ["Huscarls", 4], ["Mailed Knights", 4], ["Mesnaderos", 4], ["Mathrafal Horsemen", 4], ["Knechten", 4], ["Druzhina", 4], ["Knights of Jerusalem", 4], ["Knights of Antioch", 4], ["DLVA bohemia Mailed Knights", 4], ["DLVA hainaut Mailed Knights", 4], ["Lithuanian Regular Cavalry", 6], ["Halbbruder", 6], ["DLVA holy_roman_empire Mailed Knights", 6], ["Christian Guard", 6], ["Knights of Edessa", 6], ["DLVA england Mailed Knights", 6]],
    ["Teutonic Knights"] = [["Gothic Knights", 4]],
    ["Knights of Santiago"] = [["Gendarmes", 4]],
    ["Mounted Sergeants"] = [["Mailed Knights", 4], ["Knechten", 4], ["Knights of Jerusalem", 4], ["DLVA bohemia Mailed Knights", 4], ["Knights of Antioch", 4], ["DLVA hainaut Mailed Knights", 4], ["Halbbruder", 4], ["DLVA holy_roman_empire Mailed Knights", 4], ["Christian Guard", 4], ["Knights of Edessa", 4], ["Italian MAA", 6]],
    ["Border Horse"] = [["Mailed Knights", 4]],
    ["Hobilars"] = [["Mathrafal Horsemen", 4]],
    ["Stradiots"] = [["Mailed Knights", 2], ["Feudal Knights", 4], ["Italian MAA", 4]],
    ["Hussars"] = [["Lithuanian Regular Cavalry", 4], ["Feudal Knights", 4], ["Dievas Guard", 4], ["E Chivalric Knights", 6], ["Polish Knights", 6]],
    ["Scouts"] = [["Huscarls", 6]],
    ["Kazaks"] = [["Cossack Cavalry", 2]],
    ["Boyar Sons"] = [["Tsars Guard", 2]],
    ["Cossack Cavalry"] = [["Dvor Cavalry", 6]],
    ["Magyar Cavalry"] = [["Hungarian Nobles", 4]],
    ["Peasant Archers"] = [["Highland Archers", 6], ["Longbowmen", 6], ["Prussian Archers", 6], ["Maronites of Lebanon", 6], ["Helwyr", 6]],
    ["S Peasant Archers"] = [["S Archer Militia", 2], ["Toxotae", 6], ["Armount Archers", 6], ["Bosnian Archers", 6]],
    ["S Archer Militia"] = [["Armount Archers", 4], ["Armenians of Celicia", 6]],
    ["Longbowmen"] = [["Yeoman Archers", 2], ["Dismounted Longbowmen", 6]],
    ["Yeoman Archers"] = [["Dismounted Longbowmen", 4], ["Sherwood Archers", 6]],
    ["Highland Archers"] = [["Noble Highland Archers", 6]],
    ["Peasant Crossbowmen"] = [["Crossbowmen", 4], ["DLVA champagne Crossbowmen", 6], ["Pavise Crossbow Militia", 6], ["DLVA venice Pavise Crossbow Militia", 6]],
    ["Crossbowmen"] = [["Pavise Crossbow Militia", 2], ["Pavise Crossbowmen", 4], ["Aventurier", 6], ["DLVA toulouse Aventurier", 6]],
    ["Pavise Crossbow Militia"] = [["Pavise Crossbowmen", 2]],
    ["Genoese Crossbow Militia"] = [["Genoese Crossbowmen", 4], ["DLVA genoa Genoese Crossbowmen", 4]],
    ["Archer Militia"] = [["Longbowmen", 4], ["Helwyr", 6]],
    ["Crossbow Militia"] = [["Crossbowmen", 4], ["DLVA champagne Crossbowmen", 4]],
    ["EE Peasant Archers"] = [["EE Archer Militia", 2], ["Baltic Hunters", 6], ["DLVA perm Baltic Hunters", 6], ["Baltic Archers", 6]],
    ["EE Crossbow Militia"] = [["Letts Crossbowmen", 2]],
    ["Arquebusiers"] = [["Musketeers", 4], ["DLVA brazil Musketeers", 6], ["DLVA usa Musketeers", 6], ["DLVA peru Musketeers", 6], ["Cossack Musketeers", 6], ["DLVA russia Cossack Musketeers", 6]],
    ["Portuguese Arquebusiers"] = [["Musketeers", 2], ["DLVA brazil Musketeers", 2]],
    ["Dismounted French Archers"] = [["Scots Guard", 4]],
    ["Dismounted Lithuanian Cavalry"] = [["Letts Crossbowmen", 2], ["Ruthenian Archers", 4], ["Lithuanian Regular Crossbowmans", 6]],
    ["Peasants"] = [["Pisan and Geonese sailors", 2], ["DLVA pisa Pisan and Geonese sailors", 2], ["Italian Militia", 4], ["Goedendag Militia", 4], ["Bill Militia", 4], ["Halberd Militia", 4], ["DLVA lombard_league Italian Militia", 4], ["Highlanders", 6], ["Viking Raiders", 6], ["Swordsmen Militia", 6], ["Partisan Militia", 6], ["Flemish Badelaar Militia", 6]],
    ["Southern Peasants"] = [["Pisan and Geonese sailors", 2], ["EE Spear Militia", 4], ["Italian Militia", 4], ["Halberd Militia", 4], ["Slav Levies", 6]],
    ["Highland Rabble"] = [["Highlanders", 6]],
    ["Highlanders"] = [["Dismounted Mailed Knights", 6]],
    ["Javelinmen"] = [["Irish Swordsmen", 4], ["Deisi Javelinmen", 4], ["Cruitearan Gorm", 6]],
    ["Lusitanian Javelinmen"] = [["Almughavars", 4]],
    ["Sword and Buckler Men"] = [["Dismounted Feudal Knights", 2], ["Dismounted Conquistadores", 4], ["Dismounted Norman Knights", 4], ["Dismounted Chivalric Knights", 6]],
    ["Swordsmen Militia"] = [["Sword and Buckler Men", 4], ["Dismounted Mailed Knights", 6]],
    ["EE Peasants"] = [["EE Spear Militia", 4], ["Eri Militia", 4], ["Halberd Militia", 4], ["Slav Levies", 6]],
    ["Woodsmen"] = [["Halberd Militia", 2], ["Lithuanian Axemen", 6], ["Sudovian Tribesmen", 6], ["Axemen", 6], ["Followers of Perkunas", 6], ["DLVA mordvins Lithuanian Axemen", 6]],
    ["Slav Levies"] = [["Croat Axemen", 2], ["Dismounted Byzantine Lancers", 4], ["Battlefield Assassins", 6]],
    ["Croat Axemen"] = [["Dismounted Byzantine Lancers", 2], ["Battlefield Assassins", 4], ["Dismounted Feudal Knights", 6]],
    ["Transilvanian Peasants"] = [["Halberd Militia", 2], ["Slav Levies", 4], ["Croat Axemen", 4]],
    ["EE Town Militia"] = [["Halberd Militia", 2], ["Slav Levies", 2], ["Croat Axemen", 4], ["Lithuanian Axemen", 6], ["Sudovian Tribesmen", 6], ["Followers of Perkunas", 6], ["DLVA mordvins Lithuanian Axemen", 6]],
    ["Viking Raiders"] = [["Ulster Swordsmen", 4], ["Norse Swordsmen", 4], ["Ostmen", 4], ["Galloglaich", 4], ["Dismounted Huscarls", 6], ["Dismounted Feudal Knights", 6]],
    ["Irish Kerns"] = [["Javelinmen", 2], ["Irish Swordsmen", 6], ["Deisi Javelinmen", 6]],
    ["Levy Spearmen"] = [["Armored Sergeants", 2], ["Sergeant Swordsmen", 2], ["Gwent Raiders", 2], ["Heavy Billmen", 4]],
    ["Highland Pikemen"] = [["Heavy Pike Militia", 2], ["Noble Pikemen", 6]],
    ["Sergeant Spearmen"] = [["Armored Sergeants", 2], ["DLVA france Armored Sergeants", 2], ["Sergeant Swordsmen", 2], ["Armored Goedendag Militia", 2], ["Order Militia", 2], ["Antioch Militia", 2], ["Swabian Swordsmen", 2], ["Frankish Axemen", 2], ["Sword and Buckler Men", 2], ["Clergymen", 2], ["Frankish Swordsmen", 2], ["Sword Brethren", 2], ["Tripolitan Squires", 4], ["Voulgier", 4], ["Edessan Squires", 4], ["Venetian Heavy Infantry", 4], ["Dismounted Mailed Knights", 4], ["Papal Guard", 6]],
    ["Armored Sergeants"] = [["Edessan Squires", 2], ["Venetian Heavy Infantry", 2], ["Dismounted Mailed Knights", 2], ["Papal Guard", 4], ["Dismounted Feudal Knights", 2], ["Dismounted Halbbruder", 2], ["Dismounted Knights of Antioch", 2], ["Dismounted Christian Guard", 2], ["Rhyfelwyr", 4], ["Dismounted Italian MAA", 4], ["Armored Swordsmen", 4], ["Dismounted Imperial Knights", 4], ["Forlorn Hope", 4], ["Dismounted Noble Knights", 6]],
    ["Town Militia"] = [["Halberd Militia", 2], ["Highlanders", 2], ["Viking Raiders", 2], ["Swordsmen Militia", 4], ["Partisan Militia", 4], ["Flemish Badelaar Militia", 4], ["Swordstaff Militia", 4], ["Heavy Bill Militia", 4], ["Billmen", 4], ["Sergeant Swordsmen", 6], ["Armored Goedendag Militia", 6], ["Axemen", 6], ["Order Militia", 6], ["Antioch Militia", 6], ["Swabian Swordsmen", 6], ["Frankish Axemen", 6]],
    ["Spear Militia"] = [["Italian Spear Militia", 2], ["DLVA savoy Italian Spear Militia", 2], ["Levy Spearmen", 4], ["Highlanders", 2], ["Sergeant Spearmen", 4], ["DLVA tripoli Sergeant Spearmen", 4], ["Viking Raiders", 2], ["Meirionnydd Spearmen", 4], ["Swordsmen Militia", 2], ["Morgannwg Spearmen", 4], ["Partisan Militia", 2], ["Flemish Badelaar Militia", 4], ["Swordstaff Militia", 4], ["Heavy Bill Militia", 4], ["Armored Sergeants", 6], ["DLVA france Armored Sergeants", 6], ["Sergeant Swordsmen", 6], ["Axemen", 6], ["Order Militia", 6], ["Antioch Militia", 6], ["Swabian Swordsmen", 6], ["Frankish Axemen", 6], ["Clergymen", 6], ["Norse Swordsmen", 6]],
    ["Scots Pike Militia"] = [["Highland Pikemen", 2], ["Heavy Pike Militia", 4]],
    ["Heavy Pike Militia"] = [["Noble Pikemen", 4]],
    ["Pike Militia"] = [["Pikemen", 2], ["Tercio Pikemen", 6]],
    ["Aventuros"] = [["Dismounted Portuguese Knights", 6]],
    ["EE Spear Militia"] = [["Slav Levies", 2], ["Croat Axemen", 4], ["Lithuanian Axemen", 6], ["Sudovian Tribesmen", 6], ["Axemen", 6], ["Followers of Perkunas", 6], ["DLVA mordvins Lithuanian Axemen", 6]],
    ["SE Spear Militia"] = [["Scoutatoi", 6], ["Scoutatoi Swordsmen", 6]],
    ["Pavise Spearmen"] = [["Battlefield Assassins", 2], ["Dismounted Feudal Knights", 2], ["Dismounted E Chivalric Knights", 6]],
    ["EE Spearmen"] = [["Norse Swordsmen_2", 2], ["Berdiche Axemen", 4], ["Dismounted Druchima", 4]],
    ["Italian Militia"] = [["Sergeant Swordsmen", 6]],
    ["Italian Spear Militia"] = [["Sword and Buckler Men", 4], ["Venetian Heavy Infantry", 6]],
    ["Armored Swordsmen"] = [["Dismounted English Knights", 2]],
    ["Billmen"] = [["Heavy Billmen", 4], ["Dismounted Mailed Knights", 4], ["Dismounted Feudal Knights", 6]],
    ["Heavy Billmen"] = [["Dismounted Mailed Knights", 2], ["Dismounted Feudal Knights", 2], ["Armored Swordsmen", 4], ["Noble Swordsmen", 6]],
    ["Highland Nobles"] = [["DLVA cenel_neogain Irish Hammermen", 2], ["Muire", 2], ["Noble Swordsmen", 4]],
    ["Voulgier"] = [["Dismounted Feudal Knights", 2], ["Dismounted Noble Knights", 4], ["Dismounted Chivalric Knights", 6]],
    ["Zweihander"] = [["Dismounted Feudal Knights", 2], ["Dismounted Imperial Knights", 4], ["Dismounted Ritterbruder", 4]],
    ["Forlorn Hope"] = [["Dismounted Gothic Knights", 4]],
    ["Bill Militia"] = [["Heavy Bill Militia", 4], ["Billmen", 4], ["Sergeant Swordsmen", 6]],
    ["Goedendag Militia"] = [["Flemish Badelaar Militia", 2], ["Armored Goedendag Militia", 6]],
    ["Heavy Bill Militia"] = [["Sergeant Swordsmen", 2], ["Heavy Billmen", 4], ["Dismounted Mailed Knights", 4]],
    ["Armored Goedendag Militia"] = [["Dismounted Feudal Knights", 4], ["Dismounted Noble Knights", 6]],
    ["Swordstaff Militia"] = [["Axemen", 2], ["Norse Swordsmen", 2], ["Ostmen", 2], ["Dismounted Huscarls", 4], ["Dismounted Feudal Knights", 6]],
    ["Partisan Militia"] = [["Sergeant Swordsmen", 2], ["Voulgier", 4], ["Dismounted Mailed Knights", 6]],
    ["Halberd Militia"] = [["Flemish Badelaar Militia", 2], ["Croat Axemen", 2], ["Sergeant Swordsmen", 4], ["Armored Goedendag Militia", 4], ["Order Militia", 4], ["Swabian Swordsmen", 4], ["Sword and Buckler Men", 6], ["Clergymen", 6], ["Followers of Perkunas", 6], ["Ducal Sword Infantry", 6], ["Sword Brethren", 6], ["Dismounted Byzantine Lancers", 6], ["Zweihander", 6]],
    ["Berdiche Axemen"] = [["Dismounted Boyar Sons", 2]],
    ["Battlefield Assassins"] = [["Dismounted E Chivalric Knights", 4]],
    ["Norse Swordsmen"] = [["Dismounted Huscarls", 2], ["Dismounted Feudal Knights", 2], ["Sami Axemen", 2], ["DLVA iceland Dismounted Huscarls", 2], ["Norse Axemen", 4], ["Gotland Footmen", 6]],
    ["Norse Swordsmen_2"] = [["Berdiche Axemen", 2], ["Dismounted Druchima", 2], ["DLVA polotsk Berdiche Axemen", 2], ["DLVA vladimir Dismounted Druchima", 2], ["Dismounted Boyar Sons", 4]],
    ["Flemish Badelaar Militia"] = [["Armored Goedendag Militia", 2], ["Dismounted Feudal Knights", 6]],
    ["Norse Axemen"] = [["Dismounted Chivalric Knights", 2]],
    ["Dismounted Feudal Knights"] = [["Armored Swordsmen", 2], ["Teulu", 2], ["Dismounted Imperial Knights", 2], ["Swiss Guard", 2], ["Gotland Footmen", 2], ["Dismounted Ritterbruder", 2], ["Dismounted Noble Knights", 2], ["Dismounted Portuguese Knights", 2], ["Dismounted English Knights", 2], ["Obudshaer", 2], ["Dismounted Chivalric Knights", 4], ["Dismounted E Chivalric Knights", 4], ["Noble Swordsmen", 4], ["Dismounted Gothic Knights", 6]],
    ["Dismounted Imperial Knights"] = [["Dismounted Gothic Knights", 4]],
    ["Dismounted Huscarls"] = [["Norse Axemen", 2], ["Gotland Footmen", 4], ["Obudshaer", 4], ["Dismounted Chivalric Knights", 4]],
    ["Dismounted Conquistadores"] = [["Dismounted Portuguese Knights", 2], ["Dismounted Chivalric Knights", 2]],
    ["Dismounted Italian MAA"] = [["Dismounted Broken Lances", 4]],
    ["Dismounted Norman Knights"] = [["Dismounted Broken Lances", 2]],
    ["Dismounted Druchima"] = [["Dismounted Boyar Sons", 2]],
    ["Galloglaich"] = [["Highland Nobles", 2], ["Irish Hammermen", 2], ["DLVA thomond Irish Hammermen", 4], ["DLVA cenel_neogain Irish Hammermen", 4], ["Muire", 4]],
    ["Turkish Horse Archers"] = [["Turkmen Tribesmen", 2], ["Kipchak Tribal Horse Archers", 2], ["Turkomans", 2], ["DLVA sultan_shah Turkomans", 2], ["DLVA sinjar Turkomans", 2], ["iqta'dar", 6], ["Sipahis", 6], ["DLVA khwarezm Sipahis", 6], ["DLVA saltuqids Sipahis", 6]],
    ["Turkomans"] = [["Mongol Horse Archers", 2], ["Sipahis", 4], ["DLVA khwarezm Sipahis", 4], ["DLVA saltuqids Sipahis", 4]],
    ["Sipahi Lancers"] = [["Quapukulu", 6]],
    ["Desert Cavalry"] = [["Tuareg Camel Spearmens", 2], ["Bedouin Horsemen", 4], ["Saharan Horsemen", 4], ["Granadine Jinetes", 4], ["Zenata Horsemen", 4], ["Arab Cavalry", 2], ["DLVA gao Arab Cavalry", 4], ["Christian Guard", 6]],
    ["Arab Cavalry"] = [["Granadine Lancers", 2], ["Mamluks", 2], ["Ghulams", 4]],
    ["Mamluks"] = [["Royal Mamluks", 4], ["Khassaki", 4]],
    ["Granadine Jinetes"] = [["Christian Guard", 2]],
    ["Christian Guard"] = [["Knights of Tripoli", 2], ["Constable of Jerusalem", 4]],
    ["Tuareg Camel Spearmens"] = [["DLVA gao Arab Cavalry", 2], ["DLVA ghana Arab Cavalry", 2], ["Granadine Lancers", 2], ["Christian Guard", 4]],
    ["ME Peasant Archers"] = [["Nubian Archers", 6], ["Desert Archers", 6], ["Bedouin Archers", 6], ["Habesha Archers", 6], ["Turkish Archers", 6]],
    ["Turkish Archers"] = [["Ottoman Infantry", 4], ["Janissary Archers", 4], ["Turkish Crossbowmen", 6]],
    ["Desert Archers"] = [["Abid al Shira", 2]],
    ["Nubian Archers"] = [["Abid al Shira", 2]],
    ["ME Archer Militia"] = [["Nubian Archers", 6], ["Desert Archers", 6], ["Bedouin Archers", 6], ["Habesha Archers", 6], ["Turkish Archers", 6], ["Yemeni Archers", 6], ["Forest Archers", 6], ["DLVA salghurids Turkish Archers", 6]],
    ["ME Peasant Crossbowmen"] = [["ME Crossbow Militia", 2]],
    ["ME Peasants"] = [["al Ashair", 6], ["Ahdath", 6], ["Jihadawwi'a", 6]],
    ["Azabs"] = [["ME Halberd Militia", 2], ["Muslim Swordsmen", 6]],
    ["Nubian Spearmen"] = [["Dismounted Tuareg", 2], ["Dismounted Arab Cavalry", 2], ["Al Haqa Infantry", 2], ["Khasseki", 2], ["DLVA ife Muslim Swordsmen", 4], ["Dismounted Ghulams", 4], ["Mubarizun", 4], ["Dismounted Christian Guard", 4]],
    ["ME Town Militia"] = [["al Ashair", 2], ["Ahdath", 2], ["Saracen Militia", 4], ["Berber Spearmen", 4], ["ME Levy Spearmen", 4], ["ME Halberd Militia", 4], ["Nubian Spearmen", 6], ["Forest Shield Warriors", 6], ["DLVA ntusi_communities Nubian Spearmen", 6], ["Lamtuna Spearmen", 6]],
    ["ME Spear Militia"] = [["Saracen Militia", 2], ["Jihadawwi'a", 2], ["DLVA abbasids Saracen Militia", 4], ["Berber Spearmen", 4], ["DLVA derbent Saracen Militia", 4], ["ME Levy Spearmen", 4], ["DLVA ghurids Saracen Militia", 4], ["ME Halberd Militia", 2], ["Nubian Spearmen", 4], ["Habesha Spearmen", 6], ["Forest Shield Warriors", 6], ["DLVA ntusi_communities Nubian Spearmen", 6], ["Abbysini Tribesmen", 4], ["Lamtuna Spearmen", 6], ["Iron Spear Guard", 6], ["DLVA djenne Lamtuna Spearmen", 6], ["Yemeni Highlanders", 6]],
    ["Berber Spearmen"] = [["Nubian Spearmen", 2], ["Lamtuna Spearmen", 2], ["DLVA djenne Lamtuna Spearmen", 2], ["Dismounted Tuareg", 4], ["Dismounted Arab Cavalry", 4], ["Muslim Swordsmen", 4]],
    ["Lamtuna Spearmen"] = [["Dismounted Arab Cavalry", 2], ["Dismounted Christian Guard", 4], ["Hashishim", 6]],
    ["ME Levy Spearmen"] = [["Dismounted Light Lancers", 4], ["Mongol Infantry", 6]],
    ["Dismounted Arab Cavalry"] = [["Mubarizun", 2], ["Arabguard", 4], ["Tabardariyya", 4], ["DLVA hamdanids Arabguard", 4], ["Hashishim", 4]],
    ["Dismounted Tuareg"] = [["Hashishim", 6]],
    ["Saracen Militia"] = [["Nubian Spearmen", 2], ["Dismounted Arab Cavalry", 4], ["Dismounted Sipahi Lancers", 6], ["Muslim Swordsmen", 4], ["DLVA inalids Dismounted Sipahi Lancers", 6], ["Kurdish Auxiliaries", 4], ["Dismounted Ghulams", 6], ["Mubarizun", 6], ["DLVA mengujekids Muslim Swordsmen", 6]],
    ["ME Halberd Militia"] = [["Muslim Swordsmen", 4], ["Al Haqa Infantry", 4], ["Khasseki", 4], ["Kurdish Auxiliaries", 4], ["Dismounted Ghulams", 6], ["Mubarizun", 6], ["DLVA mengujekids Muslim Swordsmen", 6]],
    ["Urban Militia"] = [["Muslim Swordsmen", 4], ["Dismounted Christian Guard", 6]],
    ["Dismounted Christian Guard"] = [["Dismounted Noble Knights", 2], ["Hashishim", 2]],
    ["Dismounted Sipahi Lancers"] = [["Dismounted Hasham", 2], ["Janissary Heavy Inf", 2], ["DLVA zengids_aleppo Dismounted Hasham", 4], ["Hashishim", 4]],
    ["Mongol Horse Archers"] = [["Mongol Heavy Archers", 2]],
    ["Mongol Light Lancers"] = [["Mongol Heavy Lancers", 4], ["Khan's Guard", 6]],
    ["Mongol Heavy Lancers"] = [["Khan's Guard", 2], ["DLVA ilkhanate Khan's Guard", 2]],
    ["Mongol Foot Archers"] = [["Dismounted Archers", 2], ["Dismounted Heavy Archers", 4]],
    ["Dismounted Archers"] = [["Dismounted Heavy Archers", 2]],
    ["Dismounted Light Lancers"] = [["Mongol Infantry", 2], ["Dismounted Heavy Lancers", 4]],
    ["Aztec Spearmen"] = [["DLVA tlaxcalans Aztec Spearmen", 2], ["Tlaxcalan Peasants", 2], ["Tlaxcalan Warriors", 2], ["Tarascan Peasants", 2], ["Tarascan Warriors", 2]],
    ["Aztec Warriors"] = [["DLVA mexica Aztec Warriors", 2], ["Jaguar Warriors", 2], ["Otomi Warriors", 2], ["Cuahchiqueh", 2]],
    ["Jaguar Warriors"] = [["DLVA mixtec Jaguar Warriors", 2], ["Eagle Warriors", 2], ["DLVA tututepec Cuahchiqueh", 2], ["Bronze Axe Nobles", 2], ["Coyote Priests", 2]],
    ["Cuahchiqueh"] = [["DLVA cholula Coyote Priests", 2], ["Purepecha Copper Axemen", 2]],
    ["Native Archers"] = [["Holkans", 2], ["Mayan Archers", 2], ["DLVA santarem Americas Bowmen", 2], ["Island Bowmen", 2], ["Sinew-Backed Archers", 2]],
    ["Sergeant Swordsmen"] = [["Heavy Billmen", 2], ["Voulgier", 2], ["Venetian Heavy Infantry", 2], ["Dismounted Mailed Knights", 2], ["Dismounted Feudal Knights", 4], ["Rhyfelwyr", 4], ["Dismounted Italian MAA", 4]],
    ["Dismounted Mailed Knights"] = [["Dismounted Conquistadores", 2], ["Dismounted Norman Knights", 2], ["Armored Swordsmen", 2], ["Teulu", 2], ["Dismounted Imperial Knights", 2], ["Swiss Guard", 2], ["Dismounted Ritterbruder", 2], ["Dismounted Noble Knights", 4], ["Dismounted Portuguese Knights", 4], ["Dismounted English Knights", 4], ["Dismounted Chivalric Knights", 4], ["Noble Swordsmen", 4], ["Dismounted Broken Lances", 4]],
    ["Andalusian Infantry"] = [["Hashishim", 2]],
    ["Axemen"] = [["Norse Swordsmen_2", 2], ["Dismounted Huscarls", 2], ["Dismounted Feudal Knights", 4], ["Berdiche Axemen", 4], ["Dismounted Druchima", 4], ["Norse Axemen", 6]],
    ["Swabian Swordsmen"] = [["Zweihander", 2], ["Dismounted Mailed Knights", 2], ["Dismounted Feudal Knights", 4]],
    ["Dismounted Knights Templar"] = [["Dismounted Broken Lances", 2]],
    ["Dismounted Knights Hospitaller"] = [["Dismounted Broken Lances", 2]],
    ["Dismounted Teutonic Knights"] = [["Dismounted Gothic Knights", 4]],
    ["Flemish Merchant Macemen"] = [["Dismounted Noble Knights", 2]],
    ["Irish Bowmen"] = [["Irish Archers", 2]],
    ["Irish Swordsmen"] = [["Cruitearan Gorm", 2], ["Irish Spearmen", 2]],
    ["Irish Warrior Monks"] = [["DLVA cenel_neogain Irish Hammermen", 2]],
    ["Irish Scouts"] = [["Irish Missile Cavalry", 4]],
    ["Irish Cavalry"] = [["Hobiguir", 2], ["Lords Retinue", 6]],
    ["Muslim Swordsmen"] = [["Dismounted Ghulams", 2], ["Mubarizun", 2], ["DLVA mengujekids Muslim Swordsmen", 2], ["Dismounted Christian Guard", 2], ["DLVA kerman_seljuks Dismounted Ghulams", 2], ["Dismounted Hasham", 4], ["Janissary Heavy Inf", 4], ["Tabardariyya", 4], ["Hashishim", 6]],
    ["Turkish Cavalry"] = [["DLVA cumans Mongol Heavy Lancers", 6]],
    ["Armount Archers"] = [["Armenians of Celicia", 2], ["Latinn Crossbow Militia", 6]],
    ["Armenianh Infantry"] = [["Dismounted Nakharars Lancers", 2]],
    ["Shinakan Zork"] = [["Armenianh Infantry", 4]],
    ["Nakharars Lancers"] = [["Sepuhhractoi", 4]],
    ["Armenian Militia"] = [["Armenianh Infantry", 6]],
    ["Aspatak Sergeants"] = [["Nakharars Lancers", 4]],
    ["Ahdath Militiaa"] = [["Jihadawwi'a", 2], ["Abbysini Tribesmen", 4], ["Yemeni Highlanders", 6]],
    ["Abbysini Tribesmen"] = [["Muslim Swordsmen", 2], ["Bedouin Axemen", 2], ["Forest Swordsmen", 4], ["Mubarizun", 4], ["Dismounted Christian Guard", 6], ["Arabguard", 6]],
    ["Jihadawwi'a"] = [["Abbysini Tribesmen", 2], ["Yemeni Highlanders", 4], ["Bedouin Axemen", 6]],
    ["Afarrr Camel Spearmens"] = [["Arab Cavalry", 2]],
    ["Sami Axemen"] = [["Gotland Footmen", 2], ["Dismounted Chivalric Knights", 2]],
    ["Svenner"] = [["Huscarls", 4]],
    ["Peasant Spearmen"] = [["Viking Raiders", 2], ["Swordstaff Militia", 4], ["Norse Swordsmen", 6]],
    ["Theigns"] = [["Gotland Footmen", 2], ["Dismounted Chivalric Knights", 4]],
    ["Prussian Archers"] = [["Pavise Crossbowmen", 4], ["Livonian Auxiliaries", 4]],
    ["Edessan Guard"] = [["Dismounted Noble Knights", 2]],
    ["Edessan Squires"] = [["Dismounted Christian Guard", 2], ["Edessan Guard", 2], ["Dismounted Knights Of Jerusalem", 2]],
    ["Dismounted Ritterbruder"] = [["Dismounted Gothic Knights", 4]],
    ["Ritterbruder"] = [["Gothic Knights", 4]],
    ["Ghulams"] = [["Royal Mamluks", 4], ["Khassaki", 4]],
    ["Dismounted Ghulams"] = [["Dismounted Hasham", 2], ["Tabardariyya", 2], ["DLVA yazd Dismounted Hasham", 2], ["DLVA bavandids Tabardariyya", 2], ["DLVA kish Tabardariyya", 2], ["DLVA shirvan Tabardariyya", 4]],
    ["Hasham"] = [["Quapukulu", 4], ["DLVA rum Quapukulu", 6]],
    ["Aznaurs"] = [["Eristavs", 4], ["Tadzreuli", 6], ["DLVA alania Tadzreuli", 6], ["Monaspa Lancers", 6]],
    ["Eristavs"] = [["DLVA alania Tadzreuli", 2], ["Monaspa Lancers", 2]],
    ["Kypchaks"] = [["Alan Horse Archers", 2], ["Mongol Horse Archers", 4], ["Sipahis", 4]],
    ["Khevsur Warriors"] = [["Aznauri Infantry", 4], ["Monaspa Infantry", 4]],
    ["Georgian Heavy Militia"] = [["Kartlian Spearmen", 2], ["Khevsur Warriors", 2], ["Aznauri Infantry", 6]],
    ["Kartlian Spearmen"] = [["Aznauri Infantry", 4], ["Monaspa Infantry", 4]],
    ["Svanian Archers"] = [["Monaspa Archers", 2]],
    ["Georgian Mercenaries"] = [["Khevsur Warriors", 2], ["Aznauri Infantry", 6], ["Monaspa Infantry", 6]],
    ["Metsikhovne"] = [["Aznauri Infantry", 4], ["Monaspa Infantry", 4]],
    ["Ducal Axe"] = [["Samogitian Axemen", 2], ["Noble Inf", 2], ["Giltines Chosen", 2]],
    ["Baltic Hunters"] = [["Lithuanian Archers", 2], ["Letts Crossbowmen", 2], ["Ruthenian Archers", 4], ["Lithuanian Regular Crossbowmans", 6]],
    ["Baltic Spearmen"] = [["Estonian Rebels", 2], ["Lithuanian Axemen", 2], ["Sudovian Tribesmen", 2], ["Followers of Perkunas", 4], ["DLVA mordvins Lithuanian Axemen", 4], ["Lithuanian Regular Spearmans", 6]],
    ["Ducal Cavalry"] = [["Lithuanian Regular Cavalry", 2], ["Dievas Guard", 4]],
    ["Baltic Raiders"] = [["Lithuanian Noble Sons", 4]],
    ["Lithuanian Axemen"] = [["Ducal Sword Infantry", 2], ["Ducal Axe", 2]],
    ["Ducal Sword Infantry"] = [["Lithuania Regular swordsmans", 2], ["Samogitian Axemen", 4], ["Noble Inf", 4]],
    ["Lithuania Regular swordsmans"] = [["Noble Inf", 2], ["Giltines Chosen", 2]],
    ["Lithuanian Archers"] = [["Ruthenian Archers", 2], ["Lithuanian Regular Crossbowmans", 6]],
    ["Lithuanian Regular Spearmans"] = [["Samogitian Axemen", 2], ["Noble Inf", 2], ["Giltines Chosen", 2]],
    ["Halbbruder"] = [["Ritterbruder", 4], ["Imperial Knights", 4], ["TO Bodyguard", 4]],
    ["Dismounted Halbbruder"] = [["Dismounted Imperial Knights", 2], ["Forlorn Hope", 2], ["Dismounted Ritterbruder", 2]],
    ["Canons of the Holy Sepulcher"] = [["Swiss Guard", 2], ["Dismounted Noble Knights", 2], ["Dismounted English Knights", 2], ["Obudshaer", 2], ["Dismounted Polish Knights", 2], ["Dismounted Chivalric Knights", 2], ["Dismounted E Chivalric Knights", 2], ["Noble Swordsmen", 4], ["Dismounted Broken Lances", 4]],
    ["Templar Sergeant"] = [["DLVA cenel_neogain Irish Hammermen", 2], ["Muire", 2], ["Norse Axemen", 2], ["Swiss Guard", 2], ["Gotland Footmen", 2], ["Dismounted Noble Knights", 2], ["Dismounted English Knights", 2], ["Obudshaer", 2], ["Dismounted Polish Knights", 2], ["Dismounted Chivalric Knights", 2], ["Dismounted E Chivalric Knights", 2], ["Noble Swordsmen", 4], ["Dismounted Broken Lances", 4]],
    ["Acontistae"] = [["Acritae", 6]],
    ["Mounted Acritae"] = [["Latinikon", 2], ["Scholarii", 4]],
    ["Archontopoulai"] = [["Byzantine Lancers", 4], ["Pronoiarii", 4], ["Kataphractoi", 4]],
    ["Castrophilakae"] = [["Alamanoi", 2], ["Varangian Guard", 2], ["Spartharii tou Vasileos", 4]],
    ["Cavalarii"] = [["Skythikoi", 2]],
    ["Contaratoi"] = [["Scoutatoi", 6], ["Scoutatoi Swordsmen", 6]],
    ["Latinikon"] = [["Scholarii", 2]],
    ["Pronoiarii"] = [["Latinikon", 2], ["Scholarii", 4]],
    ["Scoutatoi"] = [["Menaulatoi", 2], ["Castrophilakae", 2], ["Alamanoi", 2]],
    ["Scoutatoi Swordsmen"] = [["Alamanoi", 2], ["Dismounted Latinkon", 2], ["Varangian Guard", 4]],
    ["Stratiotae"] = [["Byzantine Lancers", 4], ["Pronoiarii", 4], ["Kataphractoi", 4]],
    ["Toxotae"] = [["Trebizond Archers", 6]],
    ["Varangian Guard"] = [["Spartharii tou Vasileos", 2]],
    ["Native Levy Archers"] = [["Native Archers", 6]],
    ["Menaulatoi"] = [["Alamanoi", 2], ["Dismounted Latinkon", 2], ["Varangian Guard", 2]],
    ["Americas Village Levy"] = [["Onde's Men", 6]],
    ["Americas Spear Warriors"] = [["DLVA sierra_nevada_communities Americas Spear Warriors", 2], ["DLVA guayabo_communities Americas Spear Warriors", 2], ["DLVA cihuatan Americas Spear Warriors", 2], ["DLVA upper_xingu_communities Americas Spear Warriors", 2], ["DLVA miskito Americas Spear Warriors", 2], ["DLVA mowachaht_yuquot Americas Spear Warriors", 2], ["Tlaxcalan Peasants", 2], ["Tlaxcalan Warriors", 2], ["Batab Militia", 2], ["Nacom Warriors", 2], ["Apachean Scouts", 2], ["Mayan Peasants", 2]],
    ["Americas Bowmen"] = [["Sinew-Backed Archers", 2], ["DLVA caddo_communities Sinew-Backed Archers", 2], ["DLVA utes Sinew-Backed Archers", 2], ["DLVA northern_plains_communities Sinew-Backed Archers", 2], ["Plains Bowmen", 2], ["DLVA ancestral_innu_communities Sinew-Backed Archers", 2]],
    ["Americas Club Warriors"] = [["DLVA upper_mississippi_communities Americas Club Warriors", 2], ["DLVA timucua_communities Americas Club Warriors", 2], ["Americas Veteran Warriors", 2], ["Jaguar Warriors", 2], ["DLVA musqueam_communities Americas Club Warriors", 2], ["DLVA marajoara_chiefdoms Americas Club Warriors", 2], ["DLVA ottawa_valley_communities Americas Veteran Warriors", 2], ["DLVA mayans Americas Veteran Warriors", 2], ["Zacatecos Raiders", 2], ["DLVA iroquoian_communities Americas Veteran Warriors", 2], ["Plains Veteran Raiders", 2], ["Chunkey Champions", 2], ["War Chief Guard", 2], ["Otomi Warriors", 2], ["Cuahchiqueh", 2]],
    ["Americas Veteran Warriors"] = [["DLVA cahokia War Chief Guard", 2], ["DLVA ancestral_pueblo_communities War Chief Guard", 2], ["DLVA cundiboyacense_communities War Chief Guard", 2], ["DLVA ancestral_anishinaabe_communities War Chief Guard", 2], ["Bronze Axe Nobles", 2], ["Maya Cotton-Armour Guard", 2], ["DLVA taino_chiefdoms Americas Veteran Warriors", 2], ["Medicine Men", 2], ["Priests Of Kukulcan", 2], ["Chichimec Shamen", 2], ["DLVA chimor Bronze Axe Nobles", 2], ["DLVA sinu_san_jorge_chiefdoms War Chief Guard", 2], ["Temple Guard", 4], ["Chimu Mace Guard", 4], ["War Chief", 4], ["Chichimec War Leader", 4]],
    ["DLVA england Peasant Archers"] = [["Longbowmen", 6]],
    ["DLVA england Mailed Knights"] = [["English Knights", 2]],
    ["DLVA france Armored Sergeants"] = [["Dismounted Mailed Knights", 2], ["Dismounted Feudal Knights", 2], ["Dismounted Noble Knights", 6]],
    ["DLVA france Feudal Knights"] = [["Chivalric Knights", 2], ["Gendarmes", 4]],
    ["DLVA holy_roman_empire Mailed Knights"] = [["Ritterbruder", 4], ["Imperial Knights", 4]],
    ["DLVA castile Merchant Cavalry Militia"] = [["Mailed Knights", 4]],
    ["DLVA leon Town Militia"] = [["Swordsmen Militia", 2]],
    ["DLVA leon Knights of Santiago"] = [["Gendarmes", 4]],
    ["DLVA navarre Javelinmen"] = [["Almughavars", 6]],
    ["DLVA sicily Sergeant Spearmen"] = [["Armored Sergeants", 2], ["Sergeant Swordsmen", 2], ["Sword and Buckler Men", 2]],
    ["DLVA lombard_league Italian Militia"] = [["Sergeant Swordsmen", 4]],
    ["DLVA florence Italian Cavalry Militia"] = [["Mailed Knights", 4], ["Italian MAA", 6]],
    ["DLVA siena Italian Spear Militia"] = [["Dismounted Mailed Knights", 6]],
    ["DLVA scotland Highland Rabble"] = [["Highlanders", 6]],
    ["DLVA wales Peasant Archers"] = [["Longbowmen", 4], ["Helwyr", 6]],
    ["DLVA denmark Spear Militia"] = [["Viking Raiders", 2], ["Swordstaff Militia", 4], ["Axemen", 6]],
    ["DLVA norway Svenner"] = [["Huscarls", 4]],
    ["DLVA sweden Peasant Spearmen"] = [["Viking Raiders", 2], ["Swordstaff Militia", 4], ["Norse Swordsmen", 6]],
    ["DLVA novgorod Woodsmen"] = [["Axemen", 6]],
    ["DLVA jerusalem Christian Guard"] = [["Constable of Jerusalem", 2]],
    ["DLVA tripoli Sergeant Spearmen"] = [["Armored Sergeants", 2], ["Frankish Axemen", 2], ["Tripolitan Squires", 2]],
    ["DLVA abbasids Saracen Militia"] = [["Dismounted Arab Cavalry", 4], ["Muslim Swordsmen", 4], ["Dismounted Ghulams", 6]],
    ["DLVA mayans Americas Veteran Warriors"] = [["Maya Cotton-Armour Guard", 2], ["Priests Of Kukulcan", 2], ["Temple Guard", 2]],
    ["Mesnaderos"] = [["Feudal Knights", 2], ["Chivalric Knights", 4], ["Gendarmes", 6]],
    ["Mubarizun"] = [["DLVA yazd Dismounted Hasham", 2], ["DLVA bavandids Tabardariyya", 2], ["DLVA kish Tabardariyya", 2], ["DLVA shirvan Tabardariyya", 2]],
    ["War Chief Guard"] = [["Medicine Men", 2], ["Priests Of Kukulcan", 2], ["Chichimec Shamen", 2], ["DLVA chimor Bronze Axe Nobles", 2], ["DLVA sinu_san_jorge_chiefdoms War Chief Guard", 2], ["Temple Guard", 2], ["Chimu Mace Guard", 2], ["DLVA mayapan War Chief Guard", 2], ["War Chief", 2], ["Chichimec War Leader", 2], ["Guachichil Warriors", 2]],
    ["Otomi Warriors"] = [["DLVA sinu_san_jorge_chiefdoms War Chief Guard", 2], ["Temple Guard", 2], ["Chimu Mace Guard", 2], ["DLVA mayapan War Chief Guard", 2]],
    ["Holkan Spearmen"] = [["DLVA miskito Americas Spear Warriors", 2], ["DLVA mowachaht_yuquot Americas Spear Warriors", 2], ["Batab Militia", 2], ["Nacom Warriors", 2], ["Mayan Peasants", 2], ["Apachean Scouts", 2]],
    ["Maya Cotton-Armour Guard"] = [["Chichimec War Leader", 2], ["Guachichil Warriors", 2]],
    ["Macana Warriors"] = [["DLVA iroquoian_communities Americas Veteran Warriors", 2], ["War Chief Guard", 2], ["Otomi Warriors", 2], ["DLVA ancestral_anishinaabe_communities War Chief Guard", 2], ["Maya Cotton-Armour Guard", 2], ["DLVA taino_chiefdoms Americas Veteran Warriors", 4], ["Priests Of Kukulcan", 4]],
    ["Plains War Party"] = [["Plains Veteran Raiders", 2], ["War Chief Guard", 2], ["Medicine Men", 4]],
    ["Forest Shield Warriors"] = [["Dismounted Tuareg", 2], ["Dismounted Arab Cavalry", 2], ["DLVA ife Muslim Swordsmen", 2]],
    ["Cuman Lancers"] = [["DLVA cumans Mongol Heavy Lancers", 4]],
    ["Maya Flint-Spear Guard"] = [["Batab Militia", 2], ["Nacom Warriors", 2], ["Mayan Peasants", 2]],
    ["Island Bowmen"] = [["DLVA ancestral_innu_communities Sinew-Backed Archers", 2]],
    ["Plains Veteran Raiders"] = [["Medicine Men", 2], ["War Chief", 2]],
    ["Pueblo Clubmen"] = [["War Chief Guard", 2], ["Otomi Warriors", 2], ["DLVA ancestral_pueblo_communities War Chief Guard", 2]],
    ["Kipchak Noble Horse Archers"] = [["Mongol Horse Archers", 4]],
    ["DLVA abenaki_communities Americas Club Warriors"] = [["War Chief Guard", 2], ["Otomi Warriors", 2]],
    ["DLVA cajamarca Americas Club Warriors"] = [["Americas Veteran Warriors", 2], ["War Chief Guard", 2], ["Otomi Warriors", 2]],
    ["DLVA haida_communities Americas Club Warriors"] = [["Americas Veteran Warriors", 2], ["War Chief Guard", 2], ["Otomi Warriors", 2]],
    ["DLVA musqueam_communities Americas Club Warriors"] = [["Maya Cotton-Armour Guard", 2]],
    ["DLVA upper_mississippi_communities Americas Club Warriors"] = [["Maya Cotton-Armour Guard", 2]],
    ["DLVA mexica Aztec Warriors"] = [["Otomi Warriors", 2], ["Cuahchiqueh", 2], ["Eagle Warriors", 2]],
    ["DLVA estonians Baltic Raiders"] = [["Lithuanian Noble Sons", 4]],
    ["DLVA semigallians Baltic Spearmen"] = [["Lithuanian Axemen", 2], ["Followers of Perkunas", 2], ["Lithuanian Regular Spearmans", 6]],
    ["DLVA perm Baltic Hunters"] = [["Ruthenian Archers", 4], ["Lithuanian Regular Crossbowmans", 6]],
    ["DLVA derbent Saracen Militia"] = [["Muslim Swordsmen", 4], ["Dismounted Ghulams", 6], ["Mubarizun", 6]],
    ["DLVA ghurids Saracen Militia"] = [["Muslim Swordsmen", 2], ["Dismounted Ghulams", 4], ["Mubarizun", 6]],
    ["DLVA sultan_shah Turkomans"] = [["Sipahis", 4]],
    ["DLVA central_america Conquistadores"] = [["Chivalric Knights", 2], ["Gendarmes", 4]],
    ["DLVA new_granada Arquebusiers"] = [["Musketeers", 4]],
    ["DLVA new_spain Chivalric Knights"] = [["Gendarmes", 2]],
    ["DLVA champagne Crossbowmen"] = [["Aventurier", 4]],
    ["DLVA savoy Italian Spear Militia"] = [["Sword and Buckler Men", 4], ["Dismounted Mailed Knights", 6]],
    ["DLVA desmond Irish Kerns"] = [["Javelinmen", 2], ["Irish Swordsmen", 6], ["Deisi Javelinmen", 6]],
    ["DLVA smolensk EE Spearmen"] = [["Norse Swordsmen_2", 2], ["Berdiche Axemen", 4], ["Dismounted Druchima", 4]],
    ["DLVA turov_pinsk EE Cavalry Militia"] = [["Druzhina", 6]],
    ["DLVA volhynia Druzhina"] = [["Tsars Guard", 4]],
    ["DLVA hejaz Afarrr Camel Spearmens"] = [["Arab Cavalry", 2]],
    ["DLVA timurids Mongol Horse Archers"] = [["Mongol Heavy Archers", 2]],
    ["DLVA inalids Dismounted Sipahi Lancers"] = [["Dismounted Hasham", 2]],
    ["DLVA sinjar Turkomans"] = [["Sipahis", 2]],
    ["DLVA mengujekids Muslim Swordsmen"] = [["Hashishim", 2]],
    ["Bedouin Horsemen"] = [["Ghulams", 2]],
    ["Bedouin Axemen"] = [["Arabguard", 4]],
    ["Yemeni Highlanders"] = [["Bedouin Axemen", 2], ["Arabguard", 6], ["DLVA hamdanids Arabguard", 6]],
    ["Habesha Spearmen"] = [["Dismounted Arab Cavalry", 2], ["Mubarizun", 4], ["Dismounted Christian Guard", 4]],
    ["Saharan Horsemen"] = [["Ghulams", 2]],
    ["Zenata Horsemen"] = [["Ghulams", 2]],
    ["Turkmen Tribesmen"] = [["Mongol Horse Archers", 2], ["Sipahis", 4]],
    ["Circassian Foot"] = [["Caucasian Mountaineers", 4]],
    ["Vardariotai"] = [["Skythikoi", 2]],
    ["L Cavalry Militia"] = [["Dievas Guard", 6]],
    ["Teulu Skirmishers"] = [["Mailed Knights", 4], ["Mathrafal Horsemen", 4], ["Feudal Knights", 6]],
    ["Horseboys"] = [["Hobiguir", 2], ["Irish Heavy Cavalry", 6]],
    ["Kataphractoi"] = [["Latinikon", 2], ["Scholarii", 4]],
    ["Byzantine Lancers"] = [["Latinikon", 2], ["Scholarii", 4]],
    ["Greek Militia Cavalry"] = [["Pronoiarii", 2], ["Kataphractoi", 2], ["Latinikon", 2]],
    ["Knechten"] = [["Ritterbruder", 4], ["Imperial Knights", 4], ["TO Bodyguard", 4]],
    ["Mathrafal Horsemen"] = [["Feudal Knights", 2]],
    ["Hobiguir"] = [["Lords Retinue", 4]],
    ["Knights of Jerusalem"] = [["Constable of Jerusalem", 4]],
    ["Templar Confrere Knights"] = [["Constable of Jerusalem", 4]],
    ["Knights of Antioch"] = [["DLVA antioch Feudal Knights", 2]],
    ["Knights of Edessa"] = [["Constable of Jerusalem", 2]],
    ["Baltic Archers"] = [["Ruthenian Archers", 2], ["Lithuanian Regular Crossbowmans", 6]],
    ["Helwyr"] = [["Saethwyr", 2], ["Irish Archers", 2], ["Dismounted Longbowmen", 6]],
    ["Saethwyr"] = [["Dismounted Longbowmen", 4]],
    ["Deisi Javelinmen"] = [["Cruitearan Gorm", 2], ["Irish Spearmen", 2]],
    ["Maronites of Lebanon"] = [["Sodeer Archers", 2]],
    ["Armenians of Celicia"] = [["Sodeer Archers", 2]],
    ["Byzantine Spearmen"] = [["Croat Axemen", 2], ["Pavise Spearmen", 6], ["Dismounted Byzantine Lancers", 6], ["Armenianh Infantry", 6]],
    ["Dismounted Byzantine Lancers"] = [["Dismounted Feudal Knights", 2], ["Dismounted E Chivalric Knights", 6]],
    ["Dismounted Latinkon"] = [["Spartharii tou Vasileos", 2]],
    ["Followers of Perkunas"] = [["Lithuania Regular swordsmans", 4], ["Samogitian Axemen", 4], ["Noble Inf", 4]],
    ["Estonian Rebels"] = [["Lithuanian Regular Spearmans", 4]],
    ["Order Militia"] = [["Dismounted Mailed Knights", 2], ["Dismounted Halbbruder", 4], ["Dismounted Imperial Knights", 6]],
    ["Sword Brethren"] = [["Dismounted Mailed Knights", 2], ["Dismounted Halbbruder", 2], ["Dismounted Imperial Knights", 4]],
    ["Clergymen"] = [["Dismounted Mailed Knights", 2], ["Dismounted Halbbruder", 2], ["Dismounted Imperial Knights", 4]],
    ["Meirionnydd Spearmen"] = [["Armored Sergeants", 2], ["Sergeant Swordsmen", 2], ["Gwent Raiders", 2]],
    ["Morgannwg Spearmen"] = [["Armored Sergeants", 2], ["Gwent Raiders", 2], ["Dismounted Mailed Knights", 4]],
    ["Welsh Militiamen"] = [["Dismounted Mailed Knights", 2], ["Dismounted Feudal Knights", 4], ["Rhyfelwyr", 4]],
    ["Gwent Raiders"] = [["Dismounted Mailed Knights", 2], ["Dismounted Feudal Knights", 2], ["Rhyfelwyr", 4]],
    ["Ulster Swordsmen"] = [["Highland Nobles", 2], ["Irish Hammermen", 4], ["DLVA cenel_neogain Irish Hammermen", 4], ["Muire", 4]],
    ["Ostmen"] = [["Dismounted Huscarls", 2], ["Highland Nobles", 2], ["DLVA iceland Dismounted Huscarls", 2], ["Irish Hammermen", 2], ["Muire", 4]],
    ["Tripolitan Squires"] = [["Dismounted Mailed Knights", 2], ["Dismounted Feudal Knights", 2], ["Dismounted Christian Guard", 2]],
    ["Dismounted Knights Of Jerusalem"] = [["Dismounted Noble Knights", 2]],
    ["Frankish Axemen"] = [["Dismounted Mailed Knights", 2], ["Dismounted Feudal Knights", 2], ["Dismounted Christian Guard", 4]],
    ["Pronoia Infantry"] = [["Alamanoi", 2], ["Dismounted Latinkon", 2], ["Varangian Guard", 4]],
    ["Dismounted Knights of Antioch"] = [["Dismounted Noble Knights", 2]],
    ["Hospitaller Sergeant"] = [["Armored Sergeants", 2], ["Antioch Militia", 2], ["Frankish Axemen", 2], ["Frankish Swordsmen", 2], ["Tripolitan Squires", 2]],
    ["Antioch Militia"] = [["Dismounted Mailed Knights", 2], ["Dismounted Feudal Knights", 4], ["Dismounted Knights of Antioch", 4]],
    ["Frankish Swordsmen"] = [["Dismounted Mailed Knights", 2], ["Dismounted Feudal Knights", 2], ["Dismounted Knights of Antioch", 2]],
    ["Al Haqa Infantry"] = [["Mubarizun", 2], ["Tabardariyya", 4], ["Hashishim", 4]],
    ["al Ashair"] = [["ME Halberd Militia", 2], ["Muslim Swordsmen", 6], ["Kurdish Auxiliaries", 6]],
    ["Khasseki"] = [["Mubarizun", 2], ["Tabardariyya", 2], ["Hashishim", 4]],
    ["Kurdish Auxiliaries"] = [["Dismounted Hasham", 2], ["Hashishim", 4]],
    ["Nacom Warriors"] = [["War Chief Guard", 2], ["Otomi Warriors", 2], ["Maya Cotton-Armour Guard", 2], ["Priests Of Kukulcan", 4]],
    ["Batab Militia"] = [["War Chief Guard", 2], ["Otomi Warriors", 2], ["Maya Cotton-Armour Guard", 2], ["Priests Of Kukulcan", 4]],
    ["Mayan Peasants"] = [["War Chief Guard", 2], ["Otomi Warriors", 2], ["Maya Cotton-Armour Guard", 2], ["Priests Of Kukulcan", 2]],
    ["Al holpop militia"] = [["DLVA miskito Americas Spear Warriors", 2], ["Batab Militia", 2], ["Nacom Warriors", 2], ["Mayan Peasants", 2]],
    ["Apachean Scouts"] = [["War Chief Guard", 2], ["Medicine Men", 2], ["War Chief", 4]],
    ["Rabbit Boys"] = [["DLVA utes Sinew-Backed Archers", 2], ["DLVA northern_plains_communities Sinew-Backed Archers", 2], ["Plains Bowmen", 2]],
    ["Onde's Men"] = [["Apachean Scouts", 2]],
    ["Zacatecos Raiders"] = [["Maya Cotton-Armour Guard", 2], ["Chichimec Shamen", 2], ["Chichimec War Leader", 2]],
    ["Tlaxcalan Peasants"] = [["Otomi Warriors", 2], ["Cuahchiqueh", 2], ["Eagle Warriors", 2]],
    ["Tlaxcalan Spearmen"] = [["DLVA tlaxcalans Aztec Spearmen", 2], ["Tlaxcalan Peasants", 2], ["Tlaxcalan Warriors", 2]],
    ["Tlaxcalan Warriors"] = [["Otomi Warriors", 2], ["Cuahchiqueh", 2], ["Eagle Warriors", 2]],
    ["Tarascan Peasants"] = [["Otomi Warriors", 2], ["Cuahchiqueh", 2], ["Eagle Warriors", 2]],
    ["Tarascan Spearmen"] = [["Tarascan Peasants", 2], ["Tarascan Warriors", 2]],
    ["Tarascan Warriors"] = [["Otomi Warriors", 2], ["Cuahchiqueh", 2], ["Eagle Warriors", 2]],
    ["Ahdath"] = [["ME Halberd Militia", 2], ["Muslim Swordsmen", 6], ["Al Haqa Infantry", 6], ["Kurdish Auxiliaries", 6]]
}
local function I() { return ::dlvaInc }
local function wanted(id) { try { return ::dlvaOptionOn(id) } catch (e) { return true } }      // dlva_02_options, when present
local function K() { return ::dlvaUI.kit }
local function log(m) { try { println("[UPGRADE] " + m) } catch (e) {} }
local function st() { return I().store("upgrades", { done = 0, ai = 0 }) }
local function typeName(u) { try { return u.type.name } catch (e) { return "" } }
local function shown(t) { try { return t.displayName } catch (e) { return "?" } }
local warned = false
local function ready(s, t) {          // how many of a unit type the town could recruit now
    try {
        for (local i = 0; i < s.recruitPoolCount; i++) {
            local p = s.recruitPool(i)
            if (p != null && p.unitTypeIndex == t.index) return p.available
        }
    } catch (e) { if (!warned) { warned = true; log("pool: " + e) } }
    return 0
}
local function price(from, to) {
    local n = to.recruitCost - from.recruitCost
    if (n < 0) n = 0
    n = (n + to.recruitCost * CFG.fee).tointeger()
    return n < CFG.least ? CFG.least : n
}
// Every step open to this unit in principle: [{ t, need, cost, why }], why = "" when it can be done now.
local function choices(f, s, u) {
    local out = [], from = u.type, n = typeName(u)
    if (!(n in PATHS)) return out
    foreach (p in PATHS[n]) {
        if (out.len() >= CFG.shown) break
        local t = ::units.get(p[0])
        if (t == null || !t.hasOwnership(f.id)) continue
        local c = price(from, t), why = ""
        if (s == null) why = "Must stand in one of your towns"
        else if (s.siegeCount > 0) why = "The town is besieged"
        else if (ready(s, t) < 1) why = "This town has none ready to recruit"
        else if (u.experience < p[1]) why = "Needs " + p[1] + " chevrons"
        else if (f.money < c) why = "Not enough gold"
        out.append({ t = t, need = p[1], cost = c, why = why })
    }
    return out
}
local function upgrade(f, s, u, c) {
    local old = u.type, men = u.soldiers, xp = u.experience
    try { u.type = c.t } catch (e) { log("retype: " + e); return false }
    if (typeName(u) != c.t.name) { log(old.name + " could not become " + c.t.name); return false }
    try { if (men > u.soldiersMax) men = u.soldiersMax; if (u.soldiers != men) u.soldiers = men } catch (e) { log("men: " + e) }
    try { u.experience = xp - c.need } catch (e) { log("chevrons: " + e) }
    f.money = f.money - c.cost
    try { s.setRecruitPool(c.t.index, ready(s, c.t) - 1.0) } catch (e) { log("pool: " + e) }
    return true
}
local function eligible(u) {
    try { return u.general == null && !u.isMercenary && !u.isDead && u.soldiers > 0 } catch (e) { return false }
}

// ---------------------------------------------------------------- AI realms
local function aiTurn(f) {
    local left = CFG.aiMax
    for (local i = 0; i < f.settlementCount && left > 0; i++) {
        local s = f.settlement(i), a = s.army
        if (a == null || s.siegeCount > 0) continue
        for (local j = 0; j < a.unitCount && left > 0; j++) {
            local u = a.unit(j)
            if (u == null || u.experience < 2 || !eligible(u) || I().roll100() >= CFG.aiPct) continue
            foreach (c in choices(f, s, u)) {
                if (c.why != "" || f.money < c.cost * CFG.aiReserve) continue
                local was = typeName(u)
                if (upgrade(f, s, u, c)) { left--; st().ai++; log(f.name + ": " + was + " -> " + c.t.name) }
                break
            }
        }
    }
}
::events.on("FactionTurnStart", function(e) {
    try {
        if (::game.modName() != MOD) return
        local f = e.faction
        if (f == null || I().isPlayer(f) || f.name == "slave" || !I().alive(f) || I().quarter() < CFG.aiFrom * 4) return
        if (wanted("ai_upgrades")) aiTurn(f)
    } catch (x) { log("ai: " + x) }
})

// ---------------------------------------------------------------- the panel
local view = { army = null, town = null, pick = 0, styles = 0, note = "" }
local function look(me) {
    local cm = null
    try { cm = ::ui.cardManager() } catch (e) { return }
    local s = null, a = null
    try { s = cm.selectedSettlement } catch (e) {}
    if (s != null) a = s.army
    else {
        local c = null
        try { c = cm.selectedCharacter } catch (e) {}
        if (c != null) { try { a = c.army } catch (e) {} if (a != null) s = a.inSettlement() }
    }
    if (a == null) return             // nothing selected: keep the last one
    try { if (a.faction.id != me.id || a.isNavy) return } catch (e) { return }
    if (view.army == null || !view.army.valid || view.army.index != a.index) { view.pick = 0; view.note = "" }
    view.army = a; view.town = s
}
// Regiment names to choose from; each press of the button moves to the next.
local function names(u) {
    local where = view.town != null ? I().townName(view.town) : "the Marches", t = shown(u.type)
    return ["The " + where + " Regiment", "Old Guard of " + where, "First " + t + " of " + where, "The Lord's Own " + t, ""]
}
local function draw(a) {
    local k = K(), me = I().player()
    if (me == null) return
    look(me)
    if (view.army == null || !view.army.valid) {
        k.label("Select one of your towns or armies on the map, then open this screen.", a.x, a.y, a.w, 30, 16, k.C.muted, -1)
        return
    }
    local list = []
    for (local i = 0; i < view.army.unitCount; i++) { local u = view.army.unit(i); if (u != null && eligible(u)) list.append(u) }
    k.label(view.town != null ? "The garrison of " + I().townName(view.town) : "An army in the field", a.x, a.y, a.w - 260, 30, 18, k.C.gold, -1)
    k.label("Treasury " + me.money, a.x + a.w - 250, a.y, 250, 30, 15, k.C.muted, 1)
    if (list.len() == 0) { k.label("No troops here can be upgraded.", a.x, a.y + 44, a.w, 30, 15, k.C.muted, -1); return }
    if (view.pick >= list.len()) view.pick = 0
    local lw = 430, top = a.y + 42, rowH = 46, h = a.h - 42
    local first = k.scrolled("regiments", a.x, top, lw, h, list.len(), rowH)
    for (local r = first; r < list.len() && (r - first + 1) * rowH <= h; r++) {
        local u = list[r], yy = top + (r - first) * rowH, hit = k.hover(a.x, yy, lw - 34, rowH - 5)
        k.card(a.x, yy, lw - 34, rowH - 5, hit.hovered || r == view.pick)
        k.text(u.name != "" ? u.name : shown(u.type), a.x + 10, yy + 4, 15, r == view.pick ? k.C.gold : null)
        k.text(u.soldiers + " of " + u.soldiersMax + " men, " + u.experience + " chevrons", a.x + 10, yy + 22, 13, k.C.muted)
        if (hit.clicked) { local n = r; k.pending.append(function() { view.pick = n; view.note = "" }) }
    }
    local u = list[view.pick], x = a.x + lw + 16, w = a.w - lw - 16, y = top
    k.label(shown(u.type), x, y, w, 30, 20, k.C.gold, -1, true); y += 36
    local opts = choices(me, view.town, u)
    if (opts.len() == 0) { k.label("This unit has no better form in your realm yet.", x, y, w, 26, 15, k.C.muted, -1); y += 34 }
    foreach (no, c in opts) {
        k.card(x, y, w, 84)
        k.text(shown(c.t), x + 12, y + 8, 17)
        k.text(c.cost + " florins and " + c.need + " chevrons", x + 12, y + 32, 14, k.C.muted)
        k.text(c.why == "" ? "Ready" : c.why, x + 12, y + 54, 14, c.why == "" ? k.C.good : k.C.warn)
        if (k.button("Upgrade", x + w - 142, y + 24, 128, 36, c.why == "", null, false, "up" + no)) {
            local pickU = u, pickC = c, town = view.town
            k.pending.append(function() {
                if (!pickU.valid || !town.valid) return
                local was = shown(pickU.type), good = false
                foreach (n in choices(me, town, pickU)) if (n.t.index == pickC.t.index && n.why == "") good = upgrade(me, town, pickU, n)
                if (good) st().done++
                view.note = good ? was + " are now " + shown(pickC.t) + "." : "The upgrade could not be made. Nothing was spent."
            })
        }
        y += 92
    }
    y += 8
    k.label("Regiment name: " + (u.name == "" ? "none" : u.name), x, y, w - 150, 34, 15, k.C.body, -1)
    if (k.button("Change name", x + w - 142, y, 128, 34, true, "Each press offers another name. The last choice clears it.")) {
        local pickU = u
        k.pending.append(function() {
            if (!pickU.valid) return
            local all = names(pickU)
            pickU.name = all[view.styles % all.len()]
            view.styles++
        })
    }
    y += 46
    if (view.note != "") k.para(view.note, x, y, w, 44, 15, k.C.good)
}
try {
    K().register({ id = "regiments", name = "Regiments", title = "Regiments", subtitle = "Upgrade and name your veterans", order = 8, icon = "tab_realm",
        tip = "Regiments: turn veterans into better troops and give them a name", draw = draw })
} catch (e) { log("panel kit unavailable: " + e) }
::dlva_upgrades_status <- function() { local r = PATHS.len() + " units with paths; " + st().done + " player and " + st().ai + " AI upgrades"; log(r); return r }
log("loaded: " + PATHS.len() + " units with paths")
