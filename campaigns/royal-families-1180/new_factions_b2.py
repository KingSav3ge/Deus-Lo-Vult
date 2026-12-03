#!/usr/bin/env python3
"""Batch-2 new 1180 factions (42 Minor slots, placement thread, 3 Dec 2026): leaders and families.

Conventions as new_factions_1180.py. status: "historical" (documented ruler),
"proposal" (ruler disputed or traditional; Ian decides), "generic" (no ruler known
by name; stand-in names, flagged). Every faction gets a leader so the slot loads;
generic ones also get one adult kinsman so a single death does not end them.
"""
from build_families import M, F, C


def GEN(leader, kin, note, leader_age=40, kin_age=32):
    """Generic stand-in pair."""
    return F([
        M(leader, "leader", leader_age, "leader", conf="generic", note="GENERIC stand-in: " + note),
        M(kin, "family", kin_age, C, conf="generic", note="GENERIC adult kinsman so the faction survives one death."),
    ], status="generic", notes="HOLD for Ian: no ruler of 1180 is known by name. " + note)


NEW_FACTIONS_B2 = {
"cenel_neogain": F([
    M("Maelsechlainn Mac_Lochlainn", "leader", 40, "leader", conf="estimate", note="Mael Sechlainn Mac Lochlainn, king of Cenel nEogain 1177-1185 (killed 1185); birth estimated."),
    M("Muirchertach Mac_Lochlainn", "family", 30, "general:Aonghus", conf="generic", note="GENERIC adult kinsman of the Mac Lochlainn kindred so the faction survives one death."),
], status="proposal", notes="Northern Ui Neill; Mac Lochlainn and Ua Neill alternated in the kingship. Seat: Armagh (from the Ireland faction)."),

"carinthia": F([
    M("Hermann Spanheim", "leader", 50, "leader", conf="estimate", note="Hermann II of Spanheim, Duke of Carinthia 1161-1181 (d. 4 Oct 1181); birth estimated."),
    M("Agnes", "record", 26, g="female", conf="estimate", note="Agnes of Babenberg, b. c.1154, daughter of Henry Jasomirgott (Leopold V of Austria's sister); widow of Stephen III of Hungary, married Hermann 1173."),
    M("Ulrich Spanheim", "child", 4, conf="estimate", note="Ulrich II, b. c.1176, duke 1181-1202."),
    M("Bernhard Spanheim", "child", 1, conf="estimate", note="Bernhard, b. c.1176/80, duke 1202-1256."),
], [("Hermann Spanheim", "Agnes", "Ulrich Spanheim", "Bernhard Spanheim")],
   notes="Single adult; both sons are small children. Seat in game: Klagenfurt (historically St. Veit)."),

"hainaut": F([
    M("Baudouin of_Hainaut", "leader", 30, "leader", note="Baldwin V, Count of Hainaut 1171-1195 (b. 1150), heir to Flanders through his wife Margaret (inherits 1191). Moves here from the Flanders faction."),
    M("Marguerite", "record", 35, g="female", conf="estimate", note="Margaret of Alsace, b. 1145, Philip of Flanders' sister. Moves here from the Flanders tree."),
    M("Isabelle", "child", 10, g="female", note="Isabella of Hainaut, b. 5 Apr 1170; marries Philip II 28 Apr 1180."),
    M("Baudouin the_Younger", "child", 7, note="Baldwin VI, b. Jul 1172."),
    M("Yolande", "child", 6, g="female", conf="estimate", note="Yolanda, b. c.1174/75."),
    M("Henri of_Hainaut", "child", 4, conf="estimate", note="Henry, later Latin emperor, b. c.1176."),
], [
    ("Baudouin of_Hainaut", "Marguerite", "Isabelle", "Baudouin the_Younger", "Yolande", "Henri of_Hainaut"),
], notes="His father Baldwin IV (d. 1171) is not modelled (a father of the same name would clash in the engine). Baldwin rules his own county; his origin marker (heir to Flanders) is dropped since Hainaut is his father's realm. Flanders keeps Philip of Alsace."),

"sinjar": F([
    M("Zangi Imad_ad-Din", "leader", 35, "leader", conf="estimate", note="Imad al-Din Zangi II, lord of Sinjar 1171-1197 (Aleppo 1181-83), son of Qutb al-Din Mawdud of Mosul; brother of Ghazi II and Mas'ud. ORIGIN: dlva_origin_zengids_mosul."),
], notes="Own tree under Ian's origin rule: his father belongs to the Mosul faction's tree. His son Qutb al-Din Muhammad (mother unknown) is not modelled. Seat: Sinjar (from Mosul)."),

"saltuqids": F([
    M("Muhammad ibn_Saltuq", "leader", 40, "leader", conf="estimate", note="Nasir al-Din Muhammad, Saltuqid emir of Erzurum 1168-1191, son of Izz al-Din Saltuq II; birth estimated."),
], notes="Single adult. Seat: Erzurum."),

"mengujekids": F([
    M("Bahram-Shah ibn_Dawud", "leader", 30, "leader", conf="estimate", note="Fakhr al-Din Bahram Shah, Mengujekid lord of Erzincan c.1168-1225, patron of Nizami (Makhzan al-Asrar). Birth estimated."),
], notes="Single adult. Seat: Erzincan."),

"inalids": F([
    M("Mahmud ibn_Il-Aldi", "leader", 45, "leader", conf="estimate", note="Mahmud b. Il-Aldi, Inalid lord of Amid until Saladin took it in 1183; birth estimated."),
    M("Bahaaddin ibn_Nisan", "notable", 45, C, conf="estimate", note="Ibn Nisan, of the Nisanid vizier family that ran Amid and surrendered it in 1183; given name uncertain. Not kin."),
], status="proposal", notes="Amid was effectively governed by the Banu Nisan viziers. Seat: Amid."),

"derbent": F([
    M("Bek-Bars ibn_Muzaffar", "leader", 40, "leader", conf="estimate", note="Bek-Bars b. Muzaffar, emir of Derbent (Bab al-Abwab) in the 1170s, ally of the Kipchaks against Shirvan and Georgia; dates uncertain."),
    M("Muzaffar ibn_Bek-Bars", "family", 20, C, conf="generic", note="GENERIC adult son (no son is documented) so the faction survives one death."),
], status="proposal", notes="Derbent's Hashimid-era emirs are thinly recorded."),

"ahmadilis": F([
    M("Korp-Arslan Ahmadili", "leader", 40, "leader", conf="estimate", note="Ala al-Din Korp Arslan, Ahmadili atabeg of Maragha c.1174-1208; birth estimated."),
], status="proposal", notes="Ruler held by the gazetteer; Korp Arslan is the best-attested candidate. Single adult."),

"khuzestan": F([
    M("Amiran ibn_Shumla", "leader", 35, "leader", conf="estimate", note="Sharaf al-Din Amiran ibn Shumla, atabeg of Khuzestan 570-590/591 AH (c.1175-1194/95); succeeded his father Shumla (Aydoghdu), d. 570 AH. Coins name him with caliphs al-Mustadi and al-Nasir (Akopyan and Mosanef, ONS 199, 2009; Album 1921K-L). Birth estimated."),
    M("Qutlugh ibn_Shumla", "family", 30, C, conf="generic", note="GENERIC (invented) brother so the faction survives one death. A son of Shumla, Ghars al-Din, is named by TDV, but his status in 1180 is not established."),
], status="historical", notes="Leader from Ian's research review of 3 Dec 2026 (S1-S3); kinsman invented. Seat: the faction's capital."),

"yazd": F([
    M("Langar ibn_Wardanruz", "leader", 45, "leader", conf="estimate", note="Izz al-Din Langar, atabeg of Yazd (Atabegs of Yazd, founded by Sam b. Wardanruz in 1141); dates uncertain."),
], status="proposal", notes="Single adult."),

"kish": GEN("Ahmad Qaysari", "Hasan Qaysari", "the Banu Qaysar ruled Kish (Qays) and its Gulf trade; no individual ruler of 1180 is known, so both names are invented (renamed 3 Dec 2026 after Ian's review: no person is derived from the dynasty name)."),

"hormuz": GEN("Ali Hurmuzi", "Hasan Hurmuzi", "old Hormuz on the mainland; its king of 1180 is not known. Invented names (renamed 3 Dec 2026: Muhammad Diram-Ku is the early founder). Candidate if Ian wants one: Lashkari ibn Isa, active 1189, accession undated."),

"nishapur": F([
    M("Toghan-Shah Abu_Bakr", "leader", 30, "leader", conf="estimate", note="Toghan Shah Abu Bakr, Mu'ayyidid ruler of Nishapur 1174-1185, son of Mu'ayyid al-Din Ay-Aba (d. 1174); birth estimated."),
], notes="His son Sanjar Shah (ruler 1185-87) was young and his mother unknown; not modelled. Single adult. Seat: Nishapur."),

"sultan_shah": F([
    M("Sultanshah Khwarazmshah", "leader", 33, "leader", conf="estimate", note="Sultan Shah Mahmud, son of Il-Arslan, Tekish's rival brother; ruled Merv and Khurasan from 1181 until 1193. Moves here from the Khwarezm faction. ORIGIN: dlva_origin_khwarazmian."),
], notes="Own tree under Ian's origin rule: his father belongs to the Khwarezm tree. Single adult. Seat: Merv."),

"uyunids": F([
    M("Muhammad ibn_Mansur", "leader", 40, "leader", conf="estimate", note="Muhammad b. Mansur, Uyunid emir of al-Hasa (per the gazetteer); dates uncertain."),
    M("Ali ibn_Mansur", "family", 35, C, conf="generic", note="GENERIC adult kinsman so the faction survives one death."),
], status="proposal", notes="Shia Arab dynasty of eastern Arabia. Seat: Hajar (al-Hasa)."),

"uyunids_qatif": GEN("Abd_Allah al-Uyuni", "Fadl al-Uyuni", "a branch of the Uyunids held Qatif and Awal (Bahrain); the incumbent of 1180 is not known by name."),

"nabhani": F([
    M("Fallah ibn_Muhsin", "leader", 45, "leader", conf="estimate", note="al-Fallah b. al-Muhsin, early Nabhani king of Oman (dynasty from 1154); dates uncertain."),
    M("Muhsin ibn_Fallah", "family", 25, C, conf="generic", note="GENERIC adult son so the faction survives one death."),
], status="proposal", notes="The Nabhani ruled the Omani interior beside the Ibadi imamate tradition. Seat: Tawam."),

"hadramawt": F([
    M("Rashid ibn_Shajna", "leader", 50, "leader", conf="estimate", note="Rashid ibn Shaja'na al-Qahtani, of the Banu Qahtan of Tarim. GAME DIVERGENCE: the family was captured in the Ayyubid campaign of 575-576 AH (1179-81); Tarim was restored in 577 AH / 1181 under his son Shaja'na while Rashid still lived. Birth estimated from his son's."),
    M("Abd_Allah ibn_Rashid", "family", 21, C, conf="attested", note="Abd Allah ibn Rashid al-Qahtani, his son, b. 553 AH (1158-59), ruler after his brother Shaja'na d. 593 AH / 1197; d. 616 AH / 1219 (al-Zirikli, al-A'lam; TDV 'Rasidiler')."),
], status="historical", notes="Real father and son from Ian's research review of 3 Dec 2026 (S4-S5); their exact status on 14 Apr 1180 (captivity) is unresolved. Linked by note only (Rashid's wife is not known)."),

"hamdanids": F([
    M("Ali ibn_Hatim", "leader", 45, "leader", conf="estimate", note="Ali b. Hatim al-Hamdani, Hamdanid sultan of Sana'a c.1161-1189 (until the Ayyubid conquest); birth estimated."),
], notes="Single adult. Seat: Sanaa."),

"alania": F([
    M("Jadaron Alania", "leader", 50, "leader", conf="estimate", note="Jadaron, king of the Alans (Ossetians) per the Georgian chronicles, father of David Soslan; dates uncertain."),
    M("David Soslan", "family", 20, C, conf="estimate", note="David Soslan, b. c.1160s, Bagrationi-descended Alan prince, Queen Tamar's second husband from 1189. Birth estimated."),
], [], status="proposal", notes="David Soslan is linked here only by note (his mother is unknown). Seat: Zikhia (the faction's only town)."),

"turov_pinsk": F([
    M("Svyatopolk Yurevich", "leader", 35, "leader", conf="estimate", note="Sviatopolk Yurievich, prince of Turov c.1167-1190; birth estimated."),
    M("Gleb Yurevich", "family", 30, C, conf="estimate", note="Gleb Yurievich, his brother, prince of Dubrovitsa (d. c.1196); birth estimated."),
    M("Georgy Yurevich", "dead", 52, dead=13, conf="estimate", note="Yuri Yaroslavich, prince of Turov, d. 1167; their father. Also father of Anna, Ryurik of Smolensk's wife. GAME DEVICE: dynasty name Georgy Yurevich (church form of Yuri; Vladimir already uses Yuri Yurevich) in descr_strat; restored by the script."),
    M("Yurevna", "dead", 50, g="female", dead=10, conf="generic", note="Yuri's wife is not attested by name; placeholder."),
], [("Georgy Yurevich", "Yurevna", "Svyatopolk Yurevich", "Gleb Yurevich")],
   notes="Seat: Turov."),

"pereyaslavl": F([
    M("Vladimir Glebovich", "leader", 23, "leader", note="Vladimir Glebovich, prince of Pereyaslavl 1169-1187, b. 1157; grandson of Yuri Dolgorukiy, fought the Cumans (Lay of Igor)."),
], notes="Single adult. His father Gleb Yurievich ruled Pereyaslavl too, so no origin marker."),

"ancona": GEN("Guglielmo Anconitano", "Rinaldo Anconitano", "a commune under consuls; the consuls of 1180 are not known by name. Ancona had withstood Frederick I's siege of 1173."),

"fezzan": F([
    M("Qaraqush al-Taqawi", "leader", 45, "leader", conf="estimate", note="Sharaf al-Din Qaraqush, Armenian mamluk of Taqi al-Din, campaigning in Libya and Fezzan from 1172 to c.1190; birth estimated."),
    M("Ibrahim ibn_Qaraqush", "family", 22, C, conf="generic", note="GENERIC adult kinsman so the faction survives one death."),
], notes="Ayyubid-connected freebooting commander, nominally serving Saladin's family. Seat: Sabha."),

"gao": GEN("Muhammad Zuwa", "Ali Zuwa", "the Za (Zuwa) kings of Gao were Muslims by the 12th century (Gao-Saney epitaphs), but the king of 1180 is not known. Invented names (renamed 3 Dec 2026: Za Kasi is the c.1009 convert Za Kosoy). Candidate if Ian wants one: Malik Fanda, attested by an epitaph of 600 AH / 1203."),
"soso": F([
    M("Kemoko Kante", "leader", 40, "leader", conf="estimate", note="Tradition: the Kante clan took power in Soso around 1180 (Diara or Kemoko Kante, forebear of Sumaoro). Traditional, not documentary."),
    M("Sumaoro Kante", "family", 20, C, conf="estimate", note="Sumaoro Kante, later king (fl. c.1200-1235); age is a guess."),
], status="proposal", notes="Seat: Sosso. Oral tradition only."),
"kano": F([
    M("Tsaraki dan_Gijimasu", "leader", 50, "leader", conf="estimate", note="Tsaraki, Sarkin Kano c.1136-1194 by the Kano Chronicle, son of Gijimasu. Chronicle dates are approximate."),
    M("Naguji dan_Tsaraki", "family", 25, C, conf="estimate", note="Naguji, his son and successor (Kano Chronicle, r. c.1194-1247). Age is a guess."),
], status="proposal", notes="Seat: Kano. Kano Chronicle chronology."),
"ife": GEN("Oni Olaleye", "Adewale Olaleye", "the Oni of Ife in 1180 is not known (king lists are traditional and undated). Invented names (renamed 3 Dec 2026: the old pair named Obalufon I twice or father and son out of time)."),
"benin": F([
    M("Evian Edo", "leader", 50, "leader", conf="estimate", note="Evian, administrator of Benin after the fall of the Ogiso, in the traditional account before Oranmiyan's arrival (late 12th century)."),
    M("Ogiamien Edo", "family", 25, C, conf="estimate", note="Ogiamien, Evian's son, who resisted Oranmiyan in the tradition. Age is a guess."),
], status="proposal", notes="Seat: Edo. Oral tradition only."),
"daju": GEN("Saleh Daju", "Musa Daju", "the Daju kingdom of Darfur is known only from undated, conflicting traditions; no ruler of 1180 is named. Invented names (renamed 3 Dec 2026: Ahmad al-Daj and Umar Kassifuroge cannot be placed in 1180)."),

"mixtec": F([
    M("Eight_Reed Pheasant", "leader", 18, "leader", conf="estimate", note="Lord 8 Reed 'Pheasant' of Tilantongo, b. 1162 (Jansen and Perez Jimenez 2011, correcting the painted 1150); accession undated, so his rule in 1180 is a reconstruction."),
    M("Seven_Water Red_Eagle", "family", 31, C, conf="estimate", note="Lord 7 Water 'Red Eagle' of Teozacoalco, b. 1149, ruling by 1175; half-second cousin of 8 Reed through different sons of 8 Deer. GAME DIVERGENCE: a separate polity folded into the Mixtec faction."),
], status="proposal", notes="Real codex lords from Ian's research review of 3 Dec 2026 (S16-S17). Combining Tilantongo and Teozacoalco is a design choice. Linked by note only."),
"tututepec": GEN("Iya Yucudzaa", "Iya Nuu", "Tututepec (Yucu Dzaa), founded by Eight Deer; its 1180 lord is not known."),
"zapotecs": GEN("Coqui Lachi", "Coqui Guie", "the Zapotec centres had their own lords (coqui); none of 1180 is named. Invented names (renamed 3 Dec 2026: Coqui Xee and Pezeelao are deity names)."),
"culhuacan": F([
    M("Nauhyotl Culhua", "leader", 45, "leader", conf="estimate", note="Nauhyotl, Toltec-descended lord of Culhuacan named in the Anales de Cuauhtitlan for the 12th century; date uncertain."),
    M("Cuauhtexpetlatl Culhua", "family", 25, C, conf="estimate", note="Cuauhtexpetlatl, a later lord of Culhuacan in the same annals; age and kinship are guesses."),
], status="proposal", notes="Seat: Culhuacan."),
"cholula": F([
    M("Icxicouatl Cholulteca", "leader", 40, "leader", conf="estimate", note="Icxicouatl, Tolteca-Chichimeca leader of the Historia Tolteca Chichimeca, with Quetzaltehueyac in an episode correlated to 1184; the chronicle tradition is partly mythic (Castillo Palma et al. 2023; Lopez Austin and Munguia 2019). Ages invented."),
    M("Quetzaltehueyac Cholulteca", "family", 38, C, conf="estimate", note="Quetzaltehueyac, Icxicouatl's co-leader in the same chronicle. GAME DIVERGENCE: kinship invented so the faction survives one death; the sources give no blood tie."),
], status="proposal", notes="Chronicle dual leadership from Ian's research review of 3 Dec 2026 (S22-S23); kinship invented. Surname 'Cholulteca' is a game device. Seat: Tlaxcallan settlement."),
"mayapan": F([
    M("Hunac_Ceel Cauich", "leader", 40, "leader", conf="estimate", note="Hunac Ceel, the Cocom-allied lord who (in the chronicles) overthrew Chichen Itza c.1194 and raised Mayapan; dates are traditional."),
    M("Ah_Mex Cuc", "family", 30, C, conf="generic", note="GENERIC Maya name for an adult kinsman."),
], status="proposal", notes="Mayapan was an emerging centre in 1180. Seat: Mani."),
"cihuatan": GEN("Cuauhtli Pipil", "Tecpan Pipil", "Cihuatan (Pipil/Nahua) may already have been abandoned by 1180 (the gazetteer holds its survival); no ruler is known."),
"etowah": GEN("Mico Etowah", "Heniha Etowah", "a Mississippian chiefdom; no names survive. Mico (chief) and heniha (second man) are later Muskogean titles."),
"moundville": GEN("Mico Moundville", "Heniha Moundville", "a Mississippian chiefdom rising in the 12th century; no names survive."),
"santarem": GEN("Tapajo Elder", "Tapajo Younger", "the Tapajo chiefdom at Santarem; no names survive."),

"norse_greenland": F([
    M("Jon Knutr", "leader", 55, "leader", conf="estimate", note="Jon Knutr, Bishop of Gardar in Greenland c.1153-1187. GAME DEVICE: the colony had no king; its bishop stands in as leader."),
    M("Sokki Thorisson", "family", 40, C, conf="generic", note="Sokki Thorisson of Brattahlid is a 12th-century figure (Einars thattr, c.1120s); here a GENERIC stand-in for the chieftains of Brattahlid."),
], status="proposal", notes="Seat: Brattahlid. Greenland was a chieftain commonwealth."),
}

CAPITAL_XY_B2 = {
    "cenel_neogain": (2227, 1174), "carinthia": (2557, 1043), "hainaut": (2391, 1108),
    "sinjar": (3018, 860), "saltuqids": (2984, 926), "mengujekids": (2960, 923),
    "inalids": (2983, 891), "derbent": (3069, 961), "ahmadilis": (3074, 882),
    "khuzestan": (3148, 775), "yazd": (3229, 785), "kish": (3283, 697), "hormuz": (3294, 700),
    "nishapur": (3264, 859), "sultan_shah": (3304, 886), "uyunids": (3189, 671),
    "uyunids_qatif": (3203, 679), "nabhani": (3288, 649), "hadramawt": (3208, 505),
    "hamdanids": (3136, 493), "alania": (2960, 1002), "turov_pinsk": (2696, 1130),
    "pereyaslavl": (2764, 1103), "ancona": (2563, 990), "fezzan": (2652, 699),
    "gao": (2451, 509), "soso": (2308, 466), "kano": (2593, 435), "ife": (2532, 354),
    "benin": (2549, 334), "daju": (2841, 462), "mixtec": (955, 526), "tututepec": (955, 504),
    "zapotecs": (977, 534), "culhuacan": (929, 561), "cholula": (940, 563), "mayapan": (1087, 571),
    "cihuatan": (1072, 462), "etowah": (1163, 824), "moundville": (1113, 800),
    "santarem": (1612, 179), "norse_greenland": (1708, 1287),
}
_NE = ("cenel_neogain", "carinthia", "hainaut", "norse_greenland")
_EE = ("turov_pinsk", "pereyaslavl")
_AZ = ("mixtec", "tututepec", "zapotecs", "culhuacan", "cholula", "mayapan", "cihuatan", "etowah", "moundville", "santarem")
BODYGUARD_B2 = {f: "NE Bodyguard" for f in _NE}
BODYGUARD_B2.update({f: "EE Bodyguard" for f in _EE})
BODYGUARD_B2.update({f: "Aztec Bodyguard" for f in _AZ})
BODYGUARD_B2.update({"ancona": "SE Bodyguard", "alania": "Aghlumi"})
EXISTING_LEADER_B2 = {"hainaut", "sultan_shah"}  # moved in by transfer_characters.py
for _f, _d in NEW_FACTIONS_B2.items():
    if _f not in EXISTING_LEADER_B2:
        _d["new_leader"] = {"city": list(CAPITAL_XY_B2[_f]), "bodyguard": BODYGUARD_B2.get(_f, "ME Bodyguard")}

DYNASTY_B2 = {
    "turov_pinsk": {"Yuri Yaroslavich": "Georgy Yurevich"},
}


import heir_links as _hl  # launch-test heir links (3 Dec 2026)
_hl.apply(NEW_FACTIONS_B2)
