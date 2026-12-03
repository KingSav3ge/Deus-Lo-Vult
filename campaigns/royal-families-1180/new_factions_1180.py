#!/usr/bin/env python3
"""Batch-1 new 1180 factions (placement thread, 3 Dec 2026): leaders and families.

DRAFT data. Nothing here is applied until the placement thread's slot stage
(descr_sm_factions, strat sections, text) is installed; then each entry gets its
capital's coordinates (new_leader) and apply=True, and build_families merges it.

Same conventions as build_families.FACTIONS: ages are at the 1180 start, dead
records give age at death and years dead (family_patch converts and caps at 90),
eldest child first, at most 4 children per line, no wife under 16. Status
"hold" means the 1180 ruler is not settled; those wait for Ian.

Origin rule (Ian, 3 Dec): a ruler whose father belonged to another realm starts
his own tree and carries a dlva_origin_* ancillary (origin_ancillaries.py).
"""
from build_families import M, F, C

# Coordinates come from the placement thread's slot stage. None = not yet known.
CAPITALS = {
    "qara_khitai": "Samarkand", "ghurids": "Firuzkuh", "volga_bulgaria": "Bulgar",
    "zagwe": "Roha", "kanem": "Njimi", "halych": "Halych", "polotsk": "Polotsk",
    "smolensk": "Smolensk", "volhynia": "Volodymyr", "chernihiv": "Chernigov",
    "ryazan": "Ryazan", "salghurids": "Shiraz", "kerman_seljuks": "Kerman",
    "ahlatshahs": "Van", "bavandids": "Amol", "shirvan": "Shamakhi", "kilwa": "Kilwa",
    "ghana": "Koumbi Saleh", "pomerania": "Szczecin", "thomond": "Cashel",
    "desmond": "Tralee", "austria": "Linz",
}

NEW_FACTIONS = {
"qara_khitai": F([
    M("Zhilugu Yelu", "leader", 40, "leader", conf="estimate", note="Yelu Zhilugu, Gurkhan of the Western Liao 1178-1211, d. 1213; son of Yelu Yilie. Birth unknown."),
    M("Ibrahim ibn_Husayn", "notable", 35, C, conf="estimate", note="Ibrahim b. Husayn (Nusrat al-Din Qilich Arslan Khan), Western Qarakhanid khan at Samarkand c.1178-1204, the Gurkhan's vassal. ORIGIN: dlva_origin_qarakhanid. Dates of accession uncertain."),
], notes="Seat: Samarkand (the Gurkhan's own capital, Balasagun, is the eastern heartland). Zhilugu's daughter (married Kuchlug 1208) and the Gurkhan's generals are not modelled; single adult of the house."),

"ghurids": F([
    M("Ghiyath_al-Din ibn_Sam", "leader", 40, "leader", conf="estimate", note="Ghiyath al-Din Muhammad, Ghurid sultan at Firuzkuh 1163-1203, b. c.1139/40."),
    M("Muizz_al-Din ibn_Sam", "heir", 36, C, conf="estimate", note="Mu'izz al-Din Muhammad of Ghor, his brother, ruling Ghazni since 1173/74; b. 1144 (some say 1149). Co-ruler in practice."),
    M("Shams_al-Din of_Bamiyan", "notable", 35, C, conf="estimate", note="Shams al-Din Muhammad b. Mas'ud, Ghurid king of Bamiyan c.1163-1192, their cousin (son of Fakhr al-Din Mas'ud). Birth unknown."),
    M("Sam ibn_Husayn", "dead", 40, dead=31, conf="estimate", note="Baha al-Din Sam I, their father, d. 1149; age estimated. GAME DEVICE: may be shown with the dynasty surname; the restore script gives the historical name."),
    M("Hurra", "dead", 50, g="female", dead=20, conf="generic", note="Sam's wife is not identified; placeholder name and dates, needed only to link the brothers."),
], [("Sam ibn_Husayn", "Hurra", "Ghiyath_al-Din ibn_Sam", "Muizz_al-Din ibn_Sam")],
   notes="The two brothers shared rule: Ghiyath in Ghor and the west, Mu'izz in Ghazni and the Indian campaigns. Ghiyath's son Mahmud (birth unknown) is not modelled."),

"volga_bulgaria": F([
    M("Abdullah ibn_Ibrahim", "leader", 40, "leader", conf="generic", note="GENERIC: no Bulgar emir of 1180 is known by name. Muslim Bulgar-style name chosen as a stand-in."),
    M("Mikail ibn_Ibrahim", "family", 34, C, conf="generic", note="GENERIC adult kinsman so the faction survives one death."),
], status="generic", notes="HOLD for Ian: generic stand-ins until a documented ruler is chosen. (The staged descr_names pool for this slot is a Mongol clone; these names are added to it.)"),

"zagwe": F([
    M("Harbe Zagwe", "leader", 45, "leader", conf="estimate", note="Kedus Harbe (Harbay), Zagwe king, succession order and dates uncertain (c.1170s-c.1185)."),
    M("Lalibela Zagwe", "family", 18, C, conf="estimate", note="Gebre Mesqel Lalibela, b. c.1162, Harbe's younger (half-)brother and rival, king from c.1185."),
], status="proposal",
   notes="HOLD for Ian: the king in 1180 is disputed (Yemrehana Krestos or Kedus Harbe). Harbe with Lalibela is the proposal; needs Ian's choice. Seat: Roha (Adefa)."),

"kanem": F([
    M("Abd_Allah ibn_Bir", "leader", 40, "leader", conf="estimate", note="Abd Allah I b. Bir, Sayfawa mai of Kanem c.1176-1193 (Girgam dates approximate)."),
    M("Salmama ibn_Abd_Allah", "heir", 20, C, conf="estimate", note="Salmama (Abd al-Jalil) b. Abd Allah, his son and successor c.1193-1210, father of Dunama Dabbalemi. Birth estimated."),
    M("Magira", "record", 38, g="female", conf="generic", note="Abd Allah's wife is not identified. Placeholder named after the queen mother's title (magira)."),
], [("Abd_Allah ibn_Bir", "Magira", "Salmama ibn_Abd_Allah")],
   notes="Seat: Njimi. Chronology from the Girgam king list, approximate to a decade."),

"halych": F([
    M("Yaroslav Osmomysl", "leader", 45, "leader", conf="estimate", note="Yaroslav Osmomysl, prince of Halych 1153-1187, b. c.1135."),
    M("Volodymyr Yaroslavich", "heir", 29, C, note="Volodymyr, his son by Olga, b. 1151; prince 1187-88 and 1189-99. Often at odds with his father."),
    M("Olga", "record", 50, g="female", conf="estimate", note="Olga Yurievna, daughter of Yuri Dolgorukiy, b. c.1130; fled to Poland 1173 and d. 1182 as the nun Euphrosyne."),
], [("Yaroslav Osmomysl", "Olga", "Volodymyr Yaroslavich")],
   notes="Yaroslav's favoured son Oleg 'Nastasich' (by his mistress Nastasia, a child in 1180) cannot share Olga's line and is not modelled. Daughter Euphrosyne is Igor's wife in Chernihiv."),

"polotsk": F([
    M("Vseslav Vasilkovich", "leader", 30, "leader", conf="estimate", note="Vseslav Vasilkovich, prince of Polotsk (1167-?, c.1180-1186 per the chronicles); birth unknown."),
], status="proposal",
   notes="HOLD for Ian: Polotsk's princes around 1180 are poorly recorded (Vseslav Vasilkovich is the best-attested candidate). Single adult."),

"smolensk": F([
    M("Roman Rostislavich", "leader", 48, "leader", conf="estimate", note="Roman Rostislavich, prince of Smolensk 1160-1180 (and of Kiev 1171-76), b. c.1132; d. 14 Jun 1180."),
    M("Davyd Rostislavich", "heir", 40, "general:Davyd Rostislavich", note="David, b. 1140, prince of Smolensk 1180-1197. Moves here from Novgorod."),
    M("Ryurik Rostislavich", "family", 39, "general:Ryurik Rostislavich", conf="estimate", note="Ryurik, prince of Belgorod/Ovruch, co-ruler of Kiev from 1181. Moves here from Novgorod."),
    M("Mstislav Romanovich", "family", 25, C, conf="estimate", note="Mstislav Romanovich (the Old), Roman's son, prince of Pskov then Smolensk 1197, Kiev 1214-1223. Birth estimated."),
    M("Rostislav Rostislavich", "dead", 57, dead=13, conf="estimate", note="Rostislav I of Kiev, d. 1167. GAME DEVICE: dynasty surname Rostislav Rostislavich in descr_strat (family spec); historical name restored by dlva_family_names.nut."),
    M("Rostislavna", "dead", 50, g="female", dead=20, conf="generic", note="Rostislav's wife is not attested by name; placeholder."),
    M("Svyatoslavna", "record", 45, g="female", conf="estimate", note="Roman's wife, a daughter of Sviatoslav Olgovich of Novgorod-Seversky; given name unknown."),
    M("Anna", "record", 32, g="female", conf="estimate", note="Anna Yurievna of Turov, Ryurik's wife."),
    M("Rostislav Ryurikovich", "child", 8, note="Rostislav, Ryurik's son, b. 1172."),
], [
    ("Rostislav Rostislavich", "Rostislavna", "Roman Rostislavich", "Davyd Rostislavich", "Ryurik Rostislavich"),
    ("Roman Rostislavich", "Svyatoslavna", "Mstislav Romanovich"),
    ("Ryurik Rostislavich", "Anna", "Rostislav Ryurikovich"),
], notes="The Rostislavichi's home realm. Mstislav the Brave (Novgorod) is Rostislav's son too, but keeps his own tree in Novgorod with the Rostislavich origin marker (Ian's origin rule). Ryurik's daughter Predslava (Roman of Volhynia's wife) is a minor in 1180 and not modelled."),

"volhynia": F([
    M("Roman Mstislavich", "leader", 28, "leader", conf="estimate", note="Roman the Great, prince of Volodymyr 1170-1199 (Halych from 1199), b. c.1152."),
    M("Vsevolod Mstislavich", "family", 25, C, conf="estimate", note="Vsevolod, his brother, prince of Belz, d. 1196. Birth estimated."),
    M("Mstislav Mstislavich", "dead", 45, dead=10, conf="estimate", note="Mstislav II of Kiev, their father, d. 19 Aug 1170; birth c.1125. GAME DEVICE: dynasty surname Mstislav Mstislavich in descr_strat; historical name restored by the script."),
    M("Agnieszka", "record", 43, g="female", note="Agnes of Poland, daughter of Boleslaw III, b. 1137; their mother."),
], [("Mstislav Mstislavich", "Agnieszka", "Roman Mstislavich", "Vsevolod Mstislavich")],
   notes="Roman's first wife Predslava, daughter of Ryurik of Smolensk, was a minor in 1180 (the engine refuses a minor wife), so Roman is unmarried here. Brothers Sviatoslav and Vladimir are not modelled."),

"chernihiv": F([
    M("Yaroslav Vsevolodovich", "leader", 41, "leader", note="Yaroslav, prince of Chernigov 1176/80-1198, b. 1139; brother of Sviatoslav of Kiev."),
    M("Igor Svyatoslavich", "notable", 29, "general:Igor", note="Igor, prince of Novgorod-Seversky 1180-1198, b. 1151; hero of the Lay of Igor's Campaign (1185). Yaroslav's cousin."),
    M("Vsevolod Svyatoslavich", "notable", 25, "general:Vsevolod", conf="estimate", note="Vsevolod 'Bui-Tur', Igor's brother, prince of Trubchevsk and Kursk, d. 1196. Birth estimated."),
    M("Yefrosinia", "record", 25, g="female", conf="estimate", note="Euphrosyne Yaroslavna of Halych, Igor's wife (Yaroslavna of the Lay)."),
    M("Vladimir Igorevich", "child", 9, note="Vladimir, Igor's son, b. 8 Oct 1170; later prince of Putivl and of Halych."),
], [("Igor Svyatoslavich", "Yefrosinia", "Vladimir Igorevich")],
   notes="Olgovichi of Chernigov; Sviatoslav of Kiev (Kyiv faction) is Yaroslav's brother. Igor and Vsevolod are cousins of the senior line; their father Sviatoslav Olgovich (d. 1164) is not modelled, so they are notables. Whether Euphrosyne or Igor's first wife bore Vladimir is debated."),

"ryazan": F([
    M("Roman Glebovich", "leader", 30, "leader", conf="estimate", note="Roman Glebovich, prince of Ryazan 1180-1207, d. c.1216 in Vladimir captivity. Birth estimated."),
    M("Igor Glebovich", "family", 28, "general:Boris", conf="estimate", note="Igor, his brother, d. 1195. Birth estimated."),
    M("Vsevolod Glebovich", "family", 26, "general:Dmitrii", conf="estimate", note="Vsevolod, his brother, prince of Pronsk, d. 1207. Birth estimated."),
    M("Gleb Glebovich", "dead", 58, dead=2, conf="estimate", note="Gleb, prince of Ryazan, d. 30 Jun 1178 as a prisoner in Vladimir; birth estimated. GAME DEVICE: dynasty surname Gleb Glebovich in descr_strat; historical name restored by the script."),
    M("Yefrosinia", "dead", 50, g="female", dead=1, conf="generic", note="Gleb's wife; name and dates uncertain (placeholder)."),
], [("Gleb Glebovich", "Yefrosinia", "Roman Glebovich", "Igor Glebovich", "Vsevolod Glebovich")],
   notes="Ryazan was under Vsevolod III of Vladimir's pressure. Mstislav the Brave of Novgorod's wife ('Glebovna') is Gleb's daughter. Brothers Vladimir and Sviatoslav are not modelled."),

"salghurids": F([
    M("Takla ibn_Zangi", "leader", 35, "leader", conf="estimate", note="Muzaffar al-Din Takla b. Zangi, Salghurid atabeg of Fars 1175-1194; birth estimated."),
    M("Sad ibn_Zangi", "family", 20, C, conf="estimate", note="Sa'd I b. Zangi, his brother, atabeg c.1195/1203-1226, patron of Sa'di. Birth estimated."),
    M("Tughril ibn_Sunqur", "notable", 30, C, conf="estimate", note="Tughril b. Sunqur, their cousin and rival claimant (fought Takla, then Sa'd). Birth estimated."),
    M("Zangi ibn_Mawdud", "dead", 55, dead=5, conf="estimate", note="Muzaffar al-Din Zangi b. Mawdud, atabeg 1161-1175, their father; age estimated."),
    M("Khatun", "dead", 50, g="female", dead=10, conf="generic", note="Zangi's wife is not identified; placeholder, needed only to link the brothers."),
], [("Zangi ibn_Mawdud", "Khatun", "Takla ibn_Zangi", "Sad ibn_Zangi")],
   notes="Seat: Shiraz. Nominal vassals of the Seljuk sultan (in practice of the Eldiguzids)."),

"kerman_seljuks": F([
    M("Turan-Shah ibn_Toghrul", "leader", 35, "leader", conf="estimate", note="Turan Shah II, Seljuk of Kerman 1176/77-1183, killed by his nephew; birth estimated."),
    M("Muhammad-Shah ibn_Bahram", "family", 18, C, conf="estimate", note="Muhammad Shah, son of Bahram Shah, the last Seljuk of Kerman (1183-1186). Birth estimated."),
    M("Toghrul-Shah ibn_Muhammad", "dead", 50, dead=10, conf="estimate", note="Toghrul Shah, d. 1170, father of the warring brothers; age estimated."),
    M("Khatun", "dead", 50, g="female", dead=15, conf="generic", note="Toghrul Shah's wife is not identified; placeholder."),
    M("Bahram-Shah ibn_Toghrul", "dead", 34, dead=6, conf="estimate", note="Bahram Shah, d. c.1174/75 in the civil war; age estimated."),
    M("Bahramiyya", "dead", 30, g="female", dead=8, conf="generic", note="Bahram's wife is not identified; placeholder."),
], [
    ("Toghrul-Shah ibn_Muhammad", "Khatun", "Bahram-Shah ibn_Toghrul", "Turan-Shah ibn_Toghrul"),
    ("Bahram-Shah ibn_Toghrul", "Bahramiyya", "Muhammad-Shah ibn_Bahram"),
], notes="Kerman was wrecked by the brothers' civil war and fell to Oghuz Turks in 1186. Their brother Arslan Shah II (d. 1177) is not modelled."),

"ahlatshahs": F([
    M("Sokmen Shah-Armen", "leader", 60, "leader", conf="estimate", note="Nasir al-Din Sokmen II, Shah-Armen of Ahlat 1128-1185, son of Ibrahim and Inanj Khatun; childless. Birth estimated (succeeded young)."),
    M("Begtimur", "notable", 40, C, conf="estimate", note="Saif al-Din Begtimur, Sokmen's mamluk and successor 1185-1193; not kin."),
], notes="Seat in this game: Van (historically Ahlat). Sokmen died without children; his mamluk Begtimur took power, so he is a notable."),

"bavandids": F([
    M("Ardashir Bavandi", "leader", 40, "leader", conf="estimate", note="Husam al-Dawla Ardashir I, Bavandid ispahbad of Tabaristan 1173-1206, son of Ala al-Dawla Hasan; birth estimated."),
], notes="Seat: Amol. His sons (Shams al-Muluk Rustam, later ruler) have unknown birth years; single adult."),

"shirvan": F([
    M("Akhsitan Shirvanshah", "leader", 45, "leader", conf="estimate", note="Akhsitan I, Shirvanshah c.1160-1197, son of Manuchihr III and Tamar of Georgia; patron of Khaqani and Nizami. Birth estimated."),
], notes="Seat: Shamakhi. Allied to Georgia (George III is his cousin through Tamar). Single adult."),

"kilwa": F([
    M("Sulayman ibn_al-Hasan", "leader", 40, "leader", conf="estimate", note="Sulayman b. al-Hasan b. Dawud, sultan of Kilwa in the late 12th century (Kilwa Chronicle; dates approximate)."),
], notes="Seat: Kilwa Kisiwani. The Kilwa Chronicle's reigns are uncertain by decades; single adult."),

"ghana": F([
    M("Mahmud Sise", "leader", 40, "leader", conf="generic", note="GENERIC: no king of Ghana in 1180 is known by name (al-Idrisi, 1154, describes a Muslim king of the old line). Soninke clan name Sise (Cisse) as a stand-in."),
    M("Musa Sise", "family", 32, C, conf="generic", note="GENERIC adult kinsman so the faction survives one death."),
], status="generic", notes="HOLD for Ian: generic stand-ins. The staged descr_names pool for this slot is a Coptic clone (from Makuria); these names are added to it."),

"pomerania": F([
    M("Bogislaw Gryf", "leader", 50, "leader", conf="estimate", note="Bogislaw I, Duke of Pomerania (Szczecin), b. c.1130, d. 1187; became a vassal of the Emperor in 1181."),
    M("Kazimierz Gryf", "family", 45, "general:Bernard", conf="estimate", note="Casimir I, his brother, duke at Demmin, d. 1180. Birth estimated."),
    M("Wartislaw Gryf", "dead", 35, dead=45, conf="estimate", note="Wartislaw I, their father, d. c.1135; birth estimated. GAME DEVICE: dynasty surname Wartislaw Gryf in descr_strat; restored by the script."),
    M("Ida", "dead", 50, g="female", dead=40, conf="generic", note="Wartislaw's wife is uncertain (Ida is a guess); placeholder."),
    M("Anastazja", "record", 16, g="female", conf="estimate", note="Anastasia of Greater Poland, daughter of Mieszko III, Bogislaw's second wife (m. 1177), b. c.1164."),
    M("Bogislaw Bogislawowic", "child", 2, conf="estimate", note="Bogislaw II, b. c.1178."),
], [
    ("Wartislaw Gryf", "Ida", "Bogislaw Gryf", "Kazimierz Gryf"),
    ("Bogislaw Gryf", "Anastazja", "Bogislaw Bogislawowic"),
], notes="House of Griffins. Bogislaw's sons by his first wife Walburgis (Ratibor, Wartislaw) cannot share Anastasia's line and are not modelled. Szczecin passes from Poland to this faction (placement thread)."),

"thomond": F([
    M("Domhnall Ua_Briain", "leader", 40, "leader", conf="estimate", note="Domnall Mor Ua Briain, King of Thomond 1168-1194; birth estimated. Moves here from the Ireland faction, where he was a notable."),
    M("Muirchertach Ua_Briain", "heir", 20, C, conf="estimate", note="Muirchertach Finn, his son and successor (1194), d. 1239. Birth estimated."),
    M("Orlaith", "record", 35, g="female", conf="estimate", note="Orlaith, daughter of Diarmait Mac Murchada, Domnall's wife; dates uncertain."),
], [("Domhnall Ua_Briain", "Orlaith", "Muirchertach Ua_Briain")],
   notes="Seat in this game: Cashel (historically Limerick). Takes land from the Ireland (Connacht) faction per the placement thread."),

"desmond": F([
    M("Diarmaid Mac_Carthaigh", "leader", 50, "leader", conf="estimate", note="Diarmait Mor Mac Carthaig, King of Desmond 1151-1185 (briefly deposed 1175-76), killed 1185. Birth estimated. Moves here from the Ireland faction, where he was a notable."),
    M("Domhnall Mac_Carthaigh", "heir", 30, "general:Aonghus", conf="estimate", note="Domnall Mor na Curra, his son, king 1185-1206. Birth estimated."),
    M("Mor", "record", 45, g="female", conf="generic", note="Diarmait's wife is not securely identified; placeholder."),
], [("Diarmaid Mac_Carthaigh", "Mor", "Domhnall Mac_Carthaigh")],
   notes="Seat in this game: Tralee (historically Cork). His son Cormac Liathanach rebelled and was killed in 1177; not modelled."),

"austria": F([
    M("Leopold von_Babenberg", "leader", 23, "leader", note="Leopold V, Duke of Austria 1177-1194, b. 1157."),
    M("Heinrich von_Moedling", "family", 22, C, note="Henry the Elder of Moedling, his brother, b. 1158."),
    M("Heinrich von_Babenberg", "dead", 70, dead=3, note="Henry II Jasomirgott, b. 1107, d. 13 Jan 1177. GAME DEVICE: dynasty surname Heinrich von_Babenberg in descr_strat; restored by the script."),
    M("Theodora", "record", 46, g="female", conf="estimate", note="Theodora Komnene, Manuel I's niece, Henry's widow, d. 1184."),
    M("Helena", "record", 22, g="female", conf="estimate", note="Helena of Hungary, Leopold's wife (m. 1174), daughter of Geza II."),
    M("Friedrich von_Babenberg", "child", 5, conf="estimate", note="Frederick I, b. c.1175."),
    M("Leopold the_Glorious", "child", 3, note="Leopold VI, b. 15 Oct 1176."),
], [
    ("Heinrich von_Babenberg", "Theodora", "Leopold von_Babenberg", "Heinrich von_Moedling"),
    ("Leopold von_Babenberg", "Helena", "Friedrich von_Babenberg", "Leopold the_Glorious"),
], notes="Seat in this game: Linz (historically Vienna). Helena is Bela III's sister and Theodora Manuel's niece: kin to Hungary and Byzantium."),
}

# Part 2 of the origin rule, applied with this batch (build_families edits):
#  - novgorod: drop Davyd and Ryurik (to Smolensk) and the dead Rostislav line;
#    Mstislav Rostislavich keeps his own tree; Vladimir Svyatoslavich moves here
#    from Kyiv as heir. Markers: rostislavichi (Mstislav), olgovichi (Vladimir).
#  - kyiv: drop Vladimir Svyatoslavich (to Novgorod).
#  - qara_khitai: Ibrahim ibn_Husayn gets the qarakhanid marker.

# Capital tiles on map_regions a27b70dd (settlement pixel; x, y as in descr_strat).
CAPITAL_XY = {
    "qara_khitai": (3356, 921), "ghurids": (3363, 829), "volga_bulgaria": (2950, 1185),
    "zagwe": (3064, 435), "kanem": (2686, 502), "halych": (2684, 1088), "polotsk": (2680, 1192),
    "smolensk": (2729, 1180), "volhynia": (2661, 1112), "chernihiv": (2751, 1126),
    "ryazan": (2846, 1175), "salghurids": (3215, 744), "kerman_seljuks": (3279, 756),
    "ahlatshahs": (3025, 901), "bavandids": (3169, 865), "shirvan": (3082, 939),
    "kilwa": (3071, 68), "ghana": (2331, 500), "pomerania": (2511, 1159),
    "thomond": (2221, 1144), "desmond": (2198, 1139), "austria": (2545, 1071),
}
# Bodyguard units: the donor's general unit, which the rosters stage gives these ids.
BODYGUARD = {f: "EE Bodyguard" for f in ("halych", "volhynia", "polotsk", "smolensk", "chernihiv", "ryazan")}
BODYGUARD.update({f: "NE Bodyguard" for f in ("pomerania", "thomond", "desmond", "austria")})
EXISTING_LEADER = {"thomond", "desmond"}  # leaders moved in from Ireland (transfer_characters.py)
for _f, _d in NEW_FACTIONS.items():
    if _f in EXISTING_LEADER:
        continue
    _d["new_leader"] = {"city": list(CAPITAL_XY[_f]), "bodyguard": BODYGUARD.get(_f, "ME Bodyguard")}

# Dead ancestors take the dynasty surname in descr_strat; family_patch registers the historical name.
DYNASTY = {
    "smolensk": {"Rostislav Mstislavich": "Rostislav Rostislavich"},
    "ryazan": {"Gleb Rostislavich": "Gleb Glebovich"},
    "volhynia": {"Mstislav Izyaslavich": "Mstislav Mstislavich"},
    "pomerania": {"Wartislaw I": "Wartislaw Gryf"},
    "austria": {"Heinrich Jasomirgott": "Heinrich von_Babenberg"},
}


import heir_links as _hl  # launch-test heir links (3 Dec 2026)
_hl.apply(NEW_FACTIONS)
