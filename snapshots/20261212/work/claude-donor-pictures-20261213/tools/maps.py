# Donor picture choices. Keys: ts = Tsardoms 3.0.15, bc = BCBuff 3.0, vku = Vanilla Kingdoms Uncompromised.
# Arms of a place, shown on its title while a Christian European-style realm holds it.
PLACE = {
 'Adrianople':'kephale_of_hadrianoupolis','Ancona':'rector_of_ancona','Athens':'duke_of_athens','Belgrade':'ban_of_macso',
 'Bologna':'signore_of_bologna','Brandenburg an der Havel':'margrave_of_brandenburg','Brescia':'podesta_of_brescia','Brno':'margrave_of_moravia',
 'Buda':'castellan_of_buda','Budejovice':'burgrave_of_budweis','Cagliari':'giudice_of_cagliari','Ajaccio':'count_of_corsica',
 'Candia':'duke_of_candia','Chalcis':'triarch_of_negroponte','Chios':'kephale_of_chios','Chur':'schultheiss_of_chur',
 'Constantinople':'kephalatikeuon_of_constantinople','Corfu':'kephale_of_corfu','Craiova':'ban_of_craiova','Doros':'lord_of_theodoro',
 'Dyrrachium':'duke_of_durazzo','Florence':'podesta_of_florence','Genoa':'doge_of_genoa','Gyulafehervar':'crown_voivode_of_transylvania',
 'Halych':'knyaz_of_halych','Klagenfurt':'duke_of_carinthia','Kotor':'knez_of_kotor','Lemnos':'lord_of_lemnos','Limassol':'king_of_cyprus',
 'Linz':'duke_of_austria','Mdina':'count_of_malta','Milan':'signore_of_milan','Mytilene':'lord_of_lesbos','Naxos':'duke_of_naxos',
 'Nis':'kephale_of_nis','Ohrid':'sevastokrator_of_ohrid','Padua':'signore_of_padova','Palermo':'kephale_of_palermo','Pisa':'podesta_of_pisa',
 'Pozsega':'zhupan_of_pozega','Ras':'despot_of_rascia','Regensburg':'duke_of_bavaria','Rimini':'signore_of_rimini','Salzburg':'prince_bishop_of_salzburg',
 'Serres':'despot_of_serres','Siena':'podesta_of_siena','Split':'knez_of_split','Spoleto':'duke_of_spoleto','Strasbourg':'stettmeister_of_strassburg',
 'Suceava':'crown_voivode_of_moldova','Targoviste':'crown_voivode_of_wallachia','Tarnovo':'crown_tsar_of_bulgaria','Temesvar':'ispan_of_temes',
 'Trent':'prince_bishop_of_trient','Varad':'ispan_of_bihar','Varna':'sebast_of_varna','Venice':'doge_of_venice','Visoko':'ban_of_bosnia',
 'Vidin':'despot_of_vidin','Zadar':'knez_of_zadar','Zagreb':'ban_of_slavonia','Zurich':'schultheiss_of_zurich','Casale Monferrato':'marquis_of_montferrat',
 'Philippopolis':'sebast_of_plovdiv','Sredets':'sebast_of_sredets','Thessalonica':'king_of_thessalonica','Wurzburg':None,'Jerusalem':'bc:jerusalem'}
# group: (low, middle, high) title pictures
GROUP = {
 'latin':['ts:castellano_ita','bc:marshal','live:court_noble'],
 'nordic':['ts:warrior_berserker','ts:arnold_winkelried','ts:arnold_winkelried'],
 'central':['ts:overseer','ts:court_noble','ts:court_noble'],
 'south_slav':['ts:master_archer_slavic','ts:master_archer_slavic','ts:foreign_dignitary_balk'],
 'rus':['ts:matyas_arrasu','ts:warrior_captain_slavic','ts:master_of_horse_slavic'],
 'greek':['ts:harsh_judge_greek','ts:herald_greek','ts:foreign_dignitary_byz'],
 'caucasus':['bc:georges','bc:mephe','bc:mephe'],
 'armenian':['bc:liberatorofarmenia','bc:sparapet','bc:sparapet'],
 'nubian':['bc:liberatorofegypt']*3,
 'ethiopian':['bc:blackslave']*3, 'sahel':['bc:blackslave']*3, 'african':['bc:blackslave']*3,
 'muslim':['ts:herald_turk','bc:vizier','bc:puppetcaliph'],
 'maghreb':['ts:militariengineer_turk','ts:quartermaster_islamic','ts:tax_collector_turk'],
 'turkic':['ts:ghazi_warrior','ts:ghazi_warrior','ts:foreign_dignitary_turk'],
 'steppe':['bc:tribal_captain','bc:tribal_captain','ts:siege_engineer_greek'],
 'baltic':['ts:warrior_woodsman','ts:warrior_runner','ts:warrior_runner'],
 'mexica':['vku:obsidian_dagger','vku:crystal_skull','vku:crystal_skull'],
 'maya':['vku:tlapitzalli','vku:tlapitzalli','vku:gold_medallion'],
 'andes':['vku:gold_medallion']*3, 'cacique':['vku:gold_medallion']*3,
 'native':['vku:ceremonial_tomahawk','vku:ceremonial_tomahawk','vku:peace_pipe'],
 'mound':['vku:copper_axe']*3}
ARMS_GROUPS = ['latin','nordic','central','south_slav','rus','greek','caucasus','armenian']
RULER = {'venice':'ts:doge_of_venice','genoa':'ts:doge_of_genoa','bohemia':'ts:crown_king_of_bohemia','hungary':'ts:crown_king_of_hungary',
 'serbia':'ts:crown_tsar_of_serbia','bulgaria':'ts:crown_tsar_of_bulgaria','bosnia':'ts:crown_king_of_bosnia','poland':'ts:crown_king_of_poland',
 'sicily':'ts:crown_king_of_sicily','byzantine_empire':'ts:emperor','holy_roman_empire':'ts:crown_holy_roman_emperor','austria':'ts:duke_of_austria',
 'carinthia':'ts:duke_of_carinthia','brandenburg':'ts:margrave_of_brandenburg','montferrat':'ts:marquis_of_montferrat','florence':'ts:podesta_of_florence',
 'siena':'ts:podesta_of_siena','pisa':'ts:podesta_of_pisa','ancona':'ts:rector_of_ancona','halych':'ts:knyaz_of_halych','lombard_league':'ts:signore_of_milan',
 'papal_states':'ts:treasurer','jerusalem':'bc:jerusalem','georgia':'bc:mephe','cilicia':'bc:sparapet','mongols':'ts:khan_of_the_golden_horde',
 'teutonic_order':'ts:grand_master_of_the_teutonic_order','khwarezm':'bc:khwarezmshah','abbasids':'bc:caliph_baghdad'}
FAMILY = {'greek':'greek','rus':'slav','south_slav':'slav','central':'slav','baltic':'slav','muslim':'islam','maghreb':'islam','turkic':'islam','steppe':'islam','sahel':'islam'}
OFFICE = {'commander':{'':'ts:warrior_captain_italian','greek':'ts:warrior_captain_greek','slav':'ts:drillmaster_slavic','islam':'ts:warrior_captain_islamic'},
 'marshal':{'':'ts:marshall','greek':'ts:master_of_horse_greek','slav':'ts:stradiot_captain','islam':'ts:master_of_horse_turk'},
 'admiral':{'':'ts:admiral_ofthe_empire','islam':'ts:kaptaniderya'}}
NO_OFFICE = ['mexica','maya','andes','cacique','native','mound','african','ethiopian','nubian']  # keep the crossed-sword picture
PROVINCE = {'Brandenburg':'margrave_of_brandenburg','Moravia':'margrave_of_moravia','Austria':'duke_of_austria','Bavaria':'duke_of_bavaria','Swabia':'count_of_wurttemberg',
 'Lombardy':'imperialvicar_of_lombardia','Apulia':'giustiziaro_of_bari','Calabria':'giustiziaro_of_calabria','Sicily':'crown_king_of_sicily','Campania':'giustiziaro_of_terra_beneventana',
 'Romagna':'signore_of_bologna','Tuscany':'podesta_of_florence','Sardinia':'giudice_of_cagliari','Transylvania':'crown_voivode_of_transylvania','Slavonia':'ban_of_slavonia',
 'Dalmatia':'ban_of_croatia_and_dalmatia','Galicia-Volhynia':'knyaz_of_halych','Thrace':'kephale_of_hadrianoupolis','Macedonia':'king_of_thessalonica','Hellas':'duke_of_athens',
 'Peloponnese':'despot_of_morea','Crete':'duke_of_candia','Cyprus':'king_of_cyprus','Bulgaria':'crown_tsar_of_bulgaria','Raska':'despot_of_rascia','Albania':'king_of_albania',
 'Galilee':'bc:jerusalem','Oultrejordain':'bc:kojoffice','Kartli':'bc:mephe','Armenia':'bc:sparapet','Nubia':'bc:liberatorofegypt'}
ROSETTE = ['Granada','Andalusia','Murcia','Valencia','Extremadura','Cappadocia','Sebasteia','Melitene','Shirvan','Lycaonia','Syria','Aleppo','Jazira','Iraq','Basra','Diyar Bakr','Lower Egypt','Upper Egypt',
 'Hejaz','Yemen','Bahrain','Oman','Ifriqiya','Tripolitania','Fez','Marrakesh','Tlemcen','Tafilalt','Kanem','Songhai','Azerbaijan','Jibal','Fars','Kerman','Khorasan','Herat','Khwarazm','Transoxiana','Tokharistan','Hormuz']
T=lambda s:{a:'ts:'+(b or a) for a,_,b in (x.partition('=') for x in s.split())}
B=lambda s:{a:'bc:'+b for a,_,b in (x.partition('=') for x in s.split())}
ANC = {**T('''adultress_foreign astrologer beguiling_bard biographer brilliant_inventor doctor femme_fatale fine_cosmetics harsh_judge herald intrepid_explorer
 lancebearer librarian master_mason master_of_assassins master_of_horse master_smith mercenary_captain money_counter musician naval_navigator nosy_mother ordinance_master
 overseer physician quartermaster scribe_ancillary shipwright siege_engineer slaver spymaster stunning_handmaiden swiss_guard torturer treasurer=tax_collector_greek holy_chalice veil_of_veronica
 alchemist=academic_alchemist apothecary=apothecary_european architect=architect_slavic armour_custom=item_armour_1 armour_ornate=item_armour_2 assassins_apprentice=espionage
 assassins_blade=item_knife_1 delicate_blade=item_knife_2 bard=entertainment_bard black_stallion=animals_horse_1 strapping_stallion=animals_horse_2 swift_steed=animals_horse_3
 bodyguard=bodyguard_european smothering_bodyguard=security_eliteguard catamite=sex_yangman adultress=sex_cheapwoman deacon=priest_catholic diplomatic_escort=captain_ordinance_ita
 drillmaster=drillmaster_med drillmaster=drillmaster_ne eunuch=court_eunuch executioner=court_executioner exotic_gifts=item_exoticgifts faithful_servant=court_servant foreign_dignitary=foreign_dignitary_ital
 knight_beserker=warrior_berserker mathematician=item_abacus mentor=knight_older military_engineer=militariengineer monk=religious_monk naval_gunner=warrior_naval pet_bloodhound=animals_ward
 pet_guarddog=animals_loyaldog poisoner=apothecary_turk scout=warrior_woodsman runner=warrior_squire_greek shieldbearer=warrior_squire swordbearer=warrior_squire_med magician=religious_mysticfigure
 tax_farmer=tax_collector_med translator=civil_admin tutor=tutor_orthodox the_lemegeton=item_book_2 codex=item_book_1 badianus_manuscript=item_book_3 witch_hunter=religious_inquisitor
 zealous_disciple=item_disguise dark_apprentice=torturer_2 choir_boy=religious_youngboy evil_mother-in-law=court_elderlylady master_of_archers=master_archer_ne fool_usual=entertainment_jester
 holy_grail=relic_theholygrail icon_not_made_by_hands=megas_doux iron_crown_of_lombardy=crown_king_of_italy mohammeds_footprint=relic_mohammeds_footprint lock_of_kaaba=relic_key_kaaba
 Al-Battar=relic_albattar crown_hungary=crown_of_saint_stephen crown_poland=crown_of_boleslaw'''),
 **B('''knight_stjohn=hospitaller knight_templar=templar knight_teutonic=teutonic paladin=crusader_shield soothsayer=seeress holy_mantle=mohametmantle key_to_holy_kaaba=keykaaba
 standard_of_mohammed=bannerislam holy_quran=thequran''')}
