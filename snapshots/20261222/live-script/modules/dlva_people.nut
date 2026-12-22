// ============================================================================
// DLVA Great People - scholars, builders, poets, jurists, physicians, captains
// and mystics look for a patron in their own lifetimes.
//
//   Offer    From the year a person is known, the ruler who holds their home
//            region may be asked to take them in. The price is paid once, and a
//            tenth of it again every winter as a pension.
//   Refusal  They try the next court on their road, then rest three years and
//            begin again. Two players of one map will not see the same courts.
//   Service  The person is an ancillary of the ruler and passes to the next
//            ruler. A court keeps three at most. A court in debt for a year, or
//            without land, loses them, and they go back on the road.
//   Legacy   At their death, if they served two years or more, they leave one
//            lasting thing behind, by kind (LEGACY below).
//
// Written from scratch for DLVA by T!DEMARCH Studios. Free to reuse.
// Needs dlva_01_incidents.nut (clock, cards, news) and one record for each person in
// export_descr_ancillaries.txt, named dlva_gp_<key>, with no triggers.
// Console: sq ::dlva_people_probe()          state, and every name checked
//          sq ::dlva_people_force("jazari")  offer one person now (test saves only)
// Log: "[PEOPLE]".  State: ::persistent.dlvaInc.ns.people
// ============================================================================

local P = "[PEOPLE] "
local function log(m) { try { println(P + m) } catch (e) {} }

// ---------------------------------------------------------------- settings
local MAX_COURT = 3          // great people at one court
local FIRST_WAIT = 2         // quarters of peace at the start of a campaign
local ASK_GAP = 3            // quarters between two offers to the same realm
local OFFER_CHANCE = 30      // percent each quarter that a person who is free looks for a court
local REST = 12              // quarters of rest once every court has refused
local SERVED = 8             // quarters of service needed for a legacy
local DEBT = 4               // quarters in debt before they leave
local LIMIT = 20             // ancillaries one character can hold (set by dlva_titles.nut)

// key, name, kind, from year, death year, faith of the courts, price, regions, who
local PEOPLE = [
    { key = "chretien", name = "Chretien de Troyes", kind = "poet", year = 1180, until = 1191, faith = "latin", price = 1500, regions = ["Naix_Province", "Flanders_Province", "Champagne_Province"],
      who = "the poet of Lancelot, Yvain and the unfinished tale of the Grail" },
    { key = "bertran_born", name = "Bertran de Born", kind = "poet", year = 1181, until = 1196, faith = "latin", price = 1500, regions = ["New_Province10", "Gascony_Province", "Poitou_Province"],
      who = "the troubadour lord of Hautefort, who sings of spring and stirs up wars between kings" },
    { key = "mercadier", name = "Mercadier", kind = "captain", year = 1183, until = 1200, faith = "latin", price = 3000, regions = ["Gascony_Province", "Poitou_Province", "London_Province"],
      who = "captain of a company of routiers, feared from Limousin to Flanders" },
    { key = "langton", name = "Stephen Langton", kind = "jurist", year = 1185, until = 1228, faith = "latin", price = 2500, regions = ["Ile_de_France_Province", "Kent_Province", "London_Province"],
      who = "master of the Paris schools, who teaches that kings too are under the law" },
    { key = "grosseteste", name = "Robert Grosseteste", kind = "scholar", year = 1215, until = 1253, faith = "latin", price = 2500, regions = ["Lincoln_Alt_Province", "London_Province"],
      who = "who measures light and rainbows and argues that nature must be tested" },
    { key = "mateo", name = "Master Mateo", kind = "builder", year = 1180, until = 1217, faith = "latin", price = 3500, regions = ["Corunna_Province", "Toledo_Province"],
      who = "the mason of the Portico of Glory at Compostela" },
    { key = "gerard_cremona", name = "Gerard of Cremona", kind = "scholar", year = 1180, until = 1187, faith = "latin", price = 2500, regions = ["Toledo_Province", "Milan_Province"],
      who = "who has turned more than seventy Arabic books of learning into Latin" },
    { key = "villard", name = "Villard de Honnecourt", kind = "builder", year = 1225, until = 1250, faith = "latin", price = 3500, regions = ["Champagne_Province", "Flanders_Province", "Pecs_Province"],
      who = "a travelling master with a sketchbook of towers, engines and a saw that cuts by itself" },
    { key = "walther", name = "Walther von der Vogelweide", kind = "poet", year = 1190, until = 1230, faith = "latin", price = 1500, regions = ["Linz_Province", "Wurzburg_Province", "Mainz_Province"],
      who = "the greatest of the minnesingers, who praises whoever feeds him and mocks whoever does not" },
    { key = "wolfram", name = "Wolfram von Eschenbach", kind = "poet", year = 1200, until = 1220, faith = "latin", price = 1500, regions = ["Durovigutum_Province", "Wurzburg_Province", "Mainz_Province"],
      who = "the knight and poet of Parzival" },
    { key = "saxo", name = "Saxo Grammaticus", kind = "scholar", year = 1185, until = 1220, faith = "latin", price = 2000, regions = ["Sjaelland_Province", "Lund_Province"],
      who = "clerk of Archbishop Absalon, writing the deeds of the Danes" },
    { key = "snorri", name = "Snorri Sturluson", kind = "scholar", year = 1215, until = 1241, faith = "latin", price = 2000, regions = ["Islanda_Province"],
      who = "lawspeaker and poet, who sets down the old gods and the sagas of the kings" },
    { key = "kadlubek", name = "Wincenty Kadlubek", kind = "scholar", year = 1185, until = 1223, faith = "latin", price = 2000, regions = ["Krakow_Province", "Calisia_Province"],
      who = "bishop and chronicler of the Polish princes" },
    { key = "fibonacci", name = "Leonardo of Pisa", kind = "scholar", year = 1202, until = 1250, faith = "latin", price = 3000, regions = ["Pisa_Province", "Palermo_Province", "Florence_Province"],
      who = "called Fibonacci, who teaches merchants to reckon with nine Indian figures and a zero" },
    { key = "scot", name = "Michael Scot", kind = "scholar", year = 1215, until = 1236, faith = "latin", price = 2500, regions = ["Toledo_Province", "Bologna_Province", "Palermo_Province"],
      who = "translator, astrologer and, the common people say, a wizard" },
    { key = "aquinas", name = "Thomas Aquinas", kind = "mystic", year = 1252, until = 1274, faith = "latin", price = 3000, regions = ["Naples_Province", "Ile_de_France_Province", "Asciburgium_Province"],
      who = "the friar who would reconcile Aristotle with the faith" },
    { key = "llull", name = "Ramon Llull", kind = "mystic", year = 1275, until = 1316, faith = "latin", price = 2500, regions = ["Palma_Province", "Languedoc_Province", "Barcelona_Province"],
      who = "a courtier turned hermit, with a machine of turning wheels to prove the faith" },
    { key = "lauria", name = "Roger of Lauria", kind = "admiral", year = 1283, until = 1305, faith = "latin", price = 4000, regions = ["Messina_Province", "Palermo_Province", "Barcelona_Province"],
      who = "an admiral who has never lost a battle at sea" },
    { key = "villanova", name = "Arnau de Vilanova", kind = "physician", year = 1285, until = 1311, faith = "latin", price = 2500, regions = ["Valencia_Province", "Barcelona_Province", "Languedoc_Province"],
      who = "physician to kings and popes, and a prophet of the end of the world" },
    { key = "roger_flor", name = "Roger de Flor", kind = "captain", year = 1296, until = 1305, faith = "any", price = 4000, regions = ["Messina_Province", "Palermo_Province", "Constantinople_Province"],
      who = "once a Templar sergeant, now captain of the Catalan Company" },
    { key = "giotto", name = "Giotto di Bondone", kind = "builder", year = 1295, until = 1337, faith = "latin", price = 3500, regions = ["Florence_Province", "Padua_Province", "Naples_Province"],
      who = "the painter whose figures stand and weep like living people" },
    { key = "dante", name = "Dante Alighieri", kind = "poet", year = 1293, until = 1321, faith = "latin", price = 2000, regions = ["Florence_Province", "Padua_Province", "Bologna_Province"],
      who = "the poet of Beatrice, and an exile hard to please" },
    { key = "parler", name = "Peter Parler", kind = "builder", year = 1356, until = 1399, faith = "latin", price = 4000, regions = ["Prague_Province", "Devona_Gaul_Province"],
      who = "who came to Prague at twenty-three to finish a cathedral" },
    { key = "hawkwood", name = "John Hawkwood", kind = "captain", year = 1363, until = 1394, faith = "latin", price = 4500, regions = ["Pisa_Province", "Milan_Province", "Florence_Province"],
      who = "an English captain of the White Company, the most honest of the men who sell war" },
    { key = "hus", name = "Jan Hus", kind = "mystic", year = 1402, until = 1415, faith = "latin", price = 2000, regions = ["Prague_Province"],
      who = "preacher of the Bethlehem Chapel, who tells the people in Czech what the Church forgets in Latin" },
    { key = "brunelleschi", name = "Filippo Brunelleschi", kind = "builder", year = 1418, until = 1446, faith = "latin", price = 5000, regions = ["Florence_Province", "Pisa_Province", "Milan_Province"],
      who = "who says that he can raise a great dome without scaffolding, and will not say how" },
    { key = "leonardo", name = "Leonardo da Vinci", kind = "builder", year = 1482, until = 1519, faith = "latin", price = 6000, regions = ["Milan_Province", "Florence_Province", "Ile_de_France_Province"],
      who = "painter and engineer, who finishes little and imagines everything" },
    { key = "choniates", name = "Niketas Choniates", kind = "scholar", year = 1182, until = 1217, faith = "eastern", price = 2500, regions = ["Constantinople_Province", "Iznik_Province"],
      who = "secretary of the palace, whose history spares no emperor" },
    { key = "eustathios", name = "Eustathios of Thessalonica", kind = "scholar", year = 1180, until = 1195, faith = "eastern", price = 2000, regions = ["Thessalonica_Province", "Constantinople_Province"],
      who = "archbishop, orator and commentator on Homer" },
    { key = "sava", name = "Sava Nemanjic", kind = "jurist", year = 1195, until = 1236, faith = "eastern", price = 2500, regions = ["Ras_Province", "Thessalonica_Province"],
      who = "a prince who became a monk, and gives his people a church and a law" },
    { key = "gosh", name = "Mkhitar Gosh", kind = "jurist", year = 1184, until = 1213, faith = "eastern", price = 2000, regions = ["Yerevan_Province", "Tbilisi_Province"],
      who = "a priest and maker of fables, writing the first law book of the Armenians" },
    { key = "rustaveli", name = "Shota Rustaveli", kind = "poet", year = 1189, until = 1216, faith = "eastern", price = 2000, regions = ["Tbilisi_Province"],
      who = "treasurer and poet, at work on a romance for Queen Tamar" },
    { key = "theophanes", name = "Theophanes the Greek", kind = "builder", year = 1378, until = 1410, faith = "eastern", price = 3000, regions = ["Novgorod_Province", "Gevini_Province", "Constantinople_Province"],
      who = "who paints saints quickly, from memory, while talking to his visitors" },
    { key = "rublev", name = "Andrei Rublev", kind = "builder", year = 1405, until = 1428, faith = "eastern", price = 3000, regions = ["Gevini_Province", "Agathyrsi_Province"],
      who = "a quiet monk and painter of the Trinity" },
    { key = "usama", name = "Usama ibn Munqidh", kind = "poet", year = 1180, until = 1188, faith = "muslim", price = 1500, regions = ["Damascus_Province", "Diyarbakir_Province"],
      who = "an old knight of Shayzar, with ninety years of stories about lions and Franks" },
    { key = "fadil", name = "al-Qadi al-Fadil", kind = "jurist", year = 1180, until = 1200, faith = "muslim", price = 2500, regions = ["Cairo_Province", "Damascus_Province"],
      who = "head of the chancery, whose pen, Saladin says, has won more lands than swords" },
    { key = "qaraqush", name = "Baha al-Din Qaraqush", kind = "builder", year = 1180, until = 1201, faith = "muslim", price = 3500, regions = ["Cairo_Province", "Acre_Province"],
      who = "the emir who raises walls and citadels faster than any man living" },
    { key = "jazari", name = "Ismail al-Jazari", kind = "builder", year = 1180, until = 1206, faith = "muslim", price = 3500, regions = ["Diyarbakir_Province", "Mosul_Province"],
      who = "chief engineer at Amid, maker of water clocks, pumps and mechanical servants" },
    { key = "suhrawardi", name = "Shihab al-Din Suhrawardi", kind = "mystic", year = 1183, until = 1191, faith = "muslim", price = 1500, regions = ["Aleppo_Province", "Konya_Province"],
      who = "the young philosopher of light, admired by princes and hated by jurists" },
    { key = "shaddad", name = "Baha al-Din ibn Shaddad", kind = "jurist", year = 1184, until = 1234, faith = "muslim", price = 2500, regions = ["Mosul_Province", "Aleppo_Province", "Jerusalem_Province"],
      who = "judge of the army and biographer of Saladin" },
    { key = "ibn_athir", name = "Izz al-Din ibn al-Athir", kind = "scholar", year = 1190, until = 1233, faith = "muslim", price = 2500, regions = ["Mosul_Province", "Aleppo_Province", "Baghdad_Province"],
      who = "who is writing the complete history of the world" },
    { key = "nizami", name = "Nizami of Ganja", kind = "poet", year = 1180, until = 1209, faith = "muslim", price = 2000, regions = ["Maragheh_Province", "Tabriz_Province"],
      who = "the poet of Layla and Majnun, who prefers his own house to any palace" },
    { key = "attar", name = "Attar of Nishapur", kind = "mystic", year = 1180, until = 1221, faith = "muslim", price = 1500, regions = ["Nishapur_Province"],
      who = "the druggist whose birds set out to find their king" },
    { key = "razi", name = "Fakhr al-Din al-Razi", kind = "scholar", year = 1185, until = 1210, faith = "muslim", price = 2500, regions = ["Herat_Province", "Urgench_Province"],
      who = "a preacher whom three hundred students follow through the streets" },
    { key = "ibn_jubayr", name = "Ibn Jubayr", kind = "scholar", year = 1185, until = 1217, faith = "muslim", price = 2000, regions = ["Granada_Province", "Valencia_Province", "Dorath_Province"],
      who = "secretary and pilgrim, who has seen the ports of the Franks and written it all down" },
    { key = "ibn_arabi", name = "Ibn Arabi", kind = "mystic", year = 1195, until = 1240, faith = "muslim", price = 2000, regions = ["Seville_Province", "Konya_Province", "Damascus_Province"],
      who = "the Greatest Master, who travels where his visions send him" },
    { key = "ibn_baytar", name = "Ibn al-Baytar", kind = "physician", year = 1220, until = 1248, faith = "muslim", price = 2500, regions = ["Malaga_Province", "Cairo_Province", "Damascus_Province"],
      who = "who knows fourteen hundred plants and drugs by sight" },
    { key = "rumi", name = "Jalal al-Din Rumi", kind = "mystic", year = 1240, until = 1273, faith = "muslim", price = 2000, regions = ["Konya_Province"],
      who = "a jurist who met a wandering dervish, and has been singing since" },
    { key = "saadi", name = "Saadi of Shiraz", kind = "poet", year = 1256, until = 1291, faith = "muslim", price = 2000, regions = ["Shiraz_Province", "Isfahan_Province"],
      who = "home after thirty years on the road, with a rose garden of stories" },
    { key = "tusi", name = "Nasir al-Din al-Tusi", kind = "scholar", year = 1230, until = 1274, faith = "muslim", price = 4000, regions = ["Qazvin_Province", "Maragheh_Province", "Baghdad_Province"],
      who = "who asks of every conqueror the same thing: an observatory" },
    { key = "ibn_nafis", name = "Ibn al-Nafis", kind = "physician", year = 1240, until = 1288, faith = "muslim", price = 2500, regions = ["Damascus_Province", "Cairo_Province"],
      who = "the physician who says that Galen was wrong about the heart" },
    { key = "rashid", name = "Rashid al-Din", kind = "jurist", year = 1298, until = 1318, faith = "muslim", price = 4000, regions = ["Tabriz_Province", "Baghdad_Province"],
      who = "physician, vizier and historian of all the peoples" },
    { key = "hafez", name = "Hafez of Shiraz", kind = "poet", year = 1345, until = 1390, faith = "muslim", price = 2000, regions = ["Shiraz_Province", "Isfahan_Province"],
      who = "whose verses people open at random to learn their fate" },
    { key = "sahili", name = "Abu Ishaq al-Sahili", kind = "builder", year = 1324, until = 1346, faith = "muslim", price = 3500, regions = ["DLVA8_EA_Gold_Coast_Bight_01_Region", "Granada_Province"],
      who = "the poet of Granada who builds mosques of earth beyond the desert" },
    // added 2026-12-15 (work/claude-great-people2-20261215)
    { key = "joachim", name = "Joachim of Fiore", kind = "mystic", year = 1180, until = 1202, faith = "latin", price = 2000, regions = ["Cosenza_Province", "Rome_Province"],
      who = "a Calabrian abbot who reads the three ages of the world in the Book of Revelation" },
    { key = "marie_france", name = "Marie de France", kind = "poet", year = 1180, until = 1200, faith = "latin", price = 1500, regions = ["London_Province", "Normandy_Province"],
      who = "who turns the Breton lays into French verse for an English court" },
    { key = "peire_vidal", name = "Peire Vidal", kind = "poet", year = 1180, until = 1205, faith = "latin", price = 1500, regions = ["Toulouse_Province", "Marseille_Province", "Languedoc_Province"],
      who = "a troubadour who boasts of being loved by every lady and feared by every knight" },
    { key = "marshal", name = "William Marshal", kind = "captain", year = 1180, until = 1219, faith = "latin", price = 4000, regions = ["London_Province", "Normandy_Province", "Kent_Province"],
      who = "the knight who has unhorsed five hundred men in tournaments and served four kings" },
    { key = "gerald_wales", name = "Gerald of Wales", kind = "scholar", year = 1185, until = 1223, faith = "latin", price = 2000, regions = ["London_Province", "Kent_Province"],
      who = "archdeacon of Brecon, who writes of Ireland and Wales, and of his own merits" },
    { key = "villehardouin", name = "Geoffrey of Villehardouin", kind = "scholar", year = 1199, until = 1213, faith = "latin", price = 2000, regions = ["Champagne_Province", "Constantinople_Province"],
      who = "marshal of Champagne, who means to write down the conquest he takes part in" },
    { key = "gottfried", name = "Gottfried von Strassburg", kind = "poet", year = 1200, until = 1215, faith = "latin", price = 1500, regions = ["Strasbourg_Province"],
      who = "the poet of Tristan and Isolde, a townsman who writes better than knights" },
    { key = "jimenez_rada", name = "Rodrigo Jimenez de Rada", kind = "jurist", year = 1209, until = 1247, faith = "latin", price = 2500, regions = ["Toledo_Province", "Burgos_Province"],
      who = "archbishop of Toledo, chronicler of Spain and preacher of the war against the Almohads" },
    { key = "accursius", name = "Accursius", kind = "jurist", year = 1220, until = 1263, faith = "latin", price = 2500, regions = ["Bologna_Province", "Florence_Province"],
      who = "the master of Bologna who has glossed the whole of Roman law" },
    { key = "vigne", name = "Pier delle Vigne", kind = "jurist", year = 1220, until = 1249, faith = "latin", price = 3000, regions = ["Naples_Province", "Palermo_Province"],
      who = "the emperor's chancellor, who holds both keys of his master's heart" },
    { key = "lentini", name = "Giacomo da Lentini", kind = "poet", year = 1230, until = 1250, faith = "latin", price = 1500, regions = ["Palermo_Province", "Messina_Province"],
      who = "a notary of the Sicilian court, said to have invented the sonnet" },
    { key = "bracton", name = "Henry of Bracton", kind = "jurist", year = 1240, until = 1268, faith = "latin", price = 2500, regions = ["London_Province", "Kent_Province"],
      who = "a royal justice writing down the laws and customs of England" },
    { key = "montreuil", name = "Pierre de Montreuil", kind = "builder", year = 1240, until = 1267, faith = "latin", price = 3500, regions = ["Ile_de_France_Province"],
      who = "the master mason of Saint-Denis and the new chapels of Paris" },
    { key = "joinville", name = "Jean de Joinville", kind = "scholar", year = 1250, until = 1317, faith = "latin", price = 2000, regions = ["Champagne_Province"],
      who = "seneschal of Champagne and friend of a saintly king, who forgets nothing" },
    { key = "bonaventure", name = "Bonaventure", kind = "mystic", year = 1257, until = 1274, faith = "latin", price = 2500, regions = ["Ile_de_France_Province", "Rome_Province"],
      who = "minister general of the Franciscans, called the Seraphic Doctor" },
    { key = "nicola_pisano", name = "Nicola Pisano", kind = "builder", year = 1258, until = 1284, faith = "latin", price = 3500, regions = ["Pisa_Province", "Siena_Province", "Bologna_Province"],
      who = "a sculptor who carves pulpits as the Romans carved their tombs" },
    { key = "jean_meun", name = "Jean de Meun", kind = "poet", year = 1270, until = 1305, faith = "latin", price = 1500, regions = ["Ile_de_France_Province"],
      who = "who has finished the Romance of the Rose and put the whole university into it" },
    { key = "cimabue", name = "Cimabue", kind = "builder", year = 1270, until = 1302, faith = "latin", price = 3000, regions = ["Florence_Province", "Rome_Province", "Pisa_Province"],
      who = "a proud Florentine painter whose Madonnas tower over their altars" },
    { key = "arnolfo", name = "Arnolfo di Cambio", kind = "builder", year = 1277, until = 1310, faith = "latin", price = 4000, regions = ["Florence_Province", "Rome_Province"],
      who = "who has begun a cathedral for Florence that will shame every other city" },
    { key = "michael_choniates", name = "Michael Choniates", kind = "scholar", year = 1182, until = 1222, faith = "eastern", price = 2000, regions = ["Athens_Province", "Constantinople_Province"],
      who = "archbishop of Athens, who finds the city of Pericles full of goats and ignorance" },
    { key = "blemmydes", name = "Nikephoros Blemmydes", kind = "scholar", year = 1235, until = 1272, faith = "eastern", price = 2500, regions = ["Iznik_Province"],
      who = "a monk and teacher of the court in exile at Nicaea, who has refused to be patriarch" },
    { key = "akropolites", name = "George Akropolites", kind = "scholar", year = 1240, until = 1282, faith = "eastern", price = 2500, regions = ["Iznik_Province", "Constantinople_Province"],
      who = "grand logothete and historian of the empire in exile" },
    { key = "kirakos", name = "Kirakos of Gandzak", kind = "scholar", year = 1240, until = 1271, faith = "eastern", price = 2000, regions = ["Yerevan_Province"],
      who = "an Armenian monk writing the history of the Mongol years he has lived through" },
    { key = "panselinos", name = "Manuel Panselinos", kind = "builder", year = 1290, until = 1320, faith = "eastern", price = 3000, regions = ["Thessalonica_Province", "Constantinople_Province"],
      who = "the painter of Thessalonica, whose saints seem about to speak" },
    { key = "ibn_jawzi", name = "Ibn al-Jawzi", kind = "jurist", year = 1180, until = 1201, faith = "muslim", price = 2500, regions = ["Baghdad_Province"],
      who = "the Hanbali preacher of Baghdad, whose sermons draw a hundred thousand" },
    { key = "abd_latif", name = "Abd al-Latif al-Baghdadi", kind = "physician", year = 1190, until = 1231, faith = "muslim", price = 2500, regions = ["Cairo_Province", "Damascus_Province", "Aleppo_Province"],
      who = "a physician who studies the bones of the famine dead and finds Galen wrong" },
    { key = "ibn_farid", name = "Ibn al-Farid", kind = "poet", year = 1200, until = 1235, faith = "muslim", price = 1500, regions = ["Cairo_Province"],
      who = "the poet of divine love, who wanders the Muqattam hills" },
    { key = "yaqut", name = "Yaqut al-Hamawi", kind = "scholar", year = 1215, until = 1229, faith = "muslim", price = 2000, regions = ["Mosul_Province", "Aleppo_Province", "Merv_Province"],
      who = "a freed slave and bookseller writing a dictionary of every place in the world" },
    { key = "usaybia", name = "Ibn Abi Usaybia", kind = "physician", year = 1236, until = 1270, faith = "muslim", price = 2500, regions = ["Damascus_Province", "Cairo_Province"],
      who = "who writes the lives of all the physicians since Hippocrates" },
    { key = "ibn_khallikan", name = "Ibn Khallikan", kind = "jurist", year = 1250, until = 1282, faith = "muslim", price = 2500, regions = ["Damascus_Province", "Cairo_Province"],
      who = "chief judge of Damascus, who has collected the lives and deaths of the famous" },
    { key = "juvayni", name = "Ata-Malik Juvayni", kind = "scholar", year = 1252, until = 1283, faith = "muslim", price = 3000, regions = ["Baghdad_Province", "Tabriz_Province"],
      who = "governor of Baghdad for the Mongols, and historian of the world conqueror" },
    { key = "busiri", name = "al-Busiri", kind = "poet", year = 1260, until = 1294, faith = "muslim", price = 1500, regions = ["Alexandria_Province", "Cairo_Province"],
      who = "the poet of the Mantle, cured, he says, by a dream of the Prophet" },
    { key = "qazwini", name = "Zakariya al-Qazwini", kind = "scholar", year = 1260, until = 1283, faith = "muslim", price = 2000, regions = ["Hilla_Province", "Baghdad_Province"],
      who = "a judge writing of the wonders of creation, from the stars to the strangest beasts" },
    { key = "rammah", name = "Hasan al-Rammah", kind = "captain", year = 1270, until = 1295, faith = "muslim", price = 3500, regions = ["Damascus_Province", "Cairo_Province"],
      who = "a master of horse and lance, who writes of fire lances and the powder that drives them" }
]

local FAITHS = {
    latin = ["catholic", "protestant"],
    eastern = ["orthodox", "oriental", "nestorian"],
    muslim = ["islam", "shia", "ibadi"]
}
local KINDS = {
    poet = { noun = "poet", gives = "The ruler gains popularity and chivalry.", leaves = "Realms of your faith will think better of you." },
    scholar = { noun = "scholar", gives = "The ruler gains law, and agents cost less to train.", leaves = "Students will settle in your capital." },
    jurist = { noun = "jurist", gives = "The ruler gains law and loyalty.", leaves = "Unrest will ease in your towns." },
    physician = { noun = "physician", gives = "The ruler gains health, and more of his wounded recover.", leaves = "Your largest towns will grow." },
    builder = { noun = "master builder", gives = "Building costs less, and the ruler gains popularity.", leaves = "The finished works will repay twice their price." },
    captain = { noun = "captain", gives = "The ruler gains command, and his troops morale.", leaves = "The garrison of your capital will be better soldiers." },
    admiral = { noun = "admiral", gives = "The ruler gains naval command and trade.", leaves = "Your harbours will pay twice his price." },
    mystic = { noun = "teacher of the faith", gives = "The ruler gains piety and popularity.", leaves = "More people of your capital will share your faith." }
}

// ---------------------------------------------------------------- helpers
local function I() { return ::dlvaInc }
local function st() { return I().store("people", { court = {}, road = {}, rest = {}, gone = {}, asked = {}, lastAsk = {}, start = -1 }) }
local function person(key) { foreach (p in PEOPLE) if (p.key == key) return p; return null }
local function rec(key) { try { return ::vnv.ancillary("dlva_gp_" + key) } catch (e) { return null } }
local function ownerOf(rn) { try { return I().settlementOf(I().region(rn)).owner } catch (e) { return null } }
local function ridOf(rn) { try { return I().settlementOf(I().region(rn)).regionId } catch (e) { return -1 } }
local function isSlave(f) { try { return f.name == "slave" } catch (e) { return true } }
local function faith(f) { try { return ::game.religionName(f.religionId).tolower() } catch (e) { return "" } }
local function serves(p, f) { return p.faith == "any" || FAITHS[p.faith].indexof(faith(f)) != null }
local function money(f) { try { return f.money } catch (e) { return 0 } }
local function pay(f, n) { try { f.money = f.money + n } catch (e) { log("money: " + e) } }
local function capitalOf(f) {
    try { if (f.capital != null) return f.capital } catch (e) {}
    try { return f.settlement(0) } catch (e) {}
    return null
}
local function courtSize(fid) { local n = 0; foreach (k, c in st().court) if (c.fid == fid) n++; return n }
local function drop(t, k) { if (k in t) t.$rawdelete(k) }
local function living(r) { try { return r != null && r.isAlive } catch (e) { return false } }
local function same(a, b) { try { return a != null && b != null && a.index == b.index && a.fullName == b.fullName } catch (e) { return false } }
local function holderOf(f, key) { try { return f.findAncillaryHolder("dlva_gp_" + key) } catch (e) { return null } }
local function dismiss(f, key) {
    local h = f == null ? null : holderOf(f, key)
    if (h != null) { try { h.removeAncillary(rec(key)) } catch (e) { log("remove " + key + ": " + e) } }
}
// The person stands beside the ruler, or beside the heir while the ruler has no room.
local function attend(f, key) {
    local h = holderOf(f, key)
    local who = []
    try { who.append(f.leader) } catch (e) {}
    try { who.append(f.heir) } catch (e) {}
    if (living(h)) { foreach (w in who) if (same(h, w)) return true }
    foreach (w in who) {
        if (!living(w)) continue
        local room = false
        try { room = w.ancillaryCount < LIMIT } catch (e) {}
        if (!room) continue
        if (h != null) dismiss(f, key)
        try { if (w.addAncillary("dlva_gp_" + key)) return true } catch (e) { log("grant " + key + ": " + e) }
    }
    return false
}

// ---------------------------------------------------------------- legacies
local function grow(s, pct) { try { s.population = s.population + s.population * pct / 100; return true } catch (e) { return false } }
local LEGACY = {
    scholar = function(p, f) { grow(capitalOf(f), 5); return "Students still come to " + I().townName(capitalOf(f)) + " for the books left there." },
    jurist = function(p, f) {
        for (local i = 0; i < f.settlementCount; i++) { try { local s = f.settlement(i); if (s.turmoil > 0) s.turmoil = s.turmoil > 2 ? s.turmoil - 2 : 0 } catch (e) {} }
        return "The judgments are copied in every town, and quarrels end sooner."
    },
    physician = function(p, f) {
        local towns = []
        for (local i = 0; i < f.settlementCount; i++) { try { towns.append(f.settlement(i)) } catch (e) {} }
        towns.sort(@(a, b) b.population <=> a.population)
        for (local i = 0; i < towns.len() && i < 5; i++) grow(towns[i], 3)
        return "The pupils keep the hospitals open, and fewer people die young."
    },
    builder = function(p, f) { pay(f, p.price * 2); return "The finished works draw visitors and gifts worth " + (p.price * 2) + " florins." },
    admiral = function(p, f) { pay(f, p.price * 2); return "The sea lanes stay safe a while longer, worth " + (p.price * 2) + " florins to the harbours." },
    poet = function(p, f) {
        local mine = faith(f)
        foreach (o in I().factions()) {
            try {
                if (o.id == f.id || !I().alive(o) || faith(o) != mine) continue
                local s = o.standingTowards(f)
                if (s != null) o.setStandingTowards(f, s + 0.05 > 1.0 ? 1.0 : s + 0.05)
            } catch (e) {}
        }
        return "The verses are sung at other courts, with your name in them."
    },
    captain = function(p, f) {
        local a = null, n = 0
        try { a = capitalOf(f).army } catch (e) {}
        if (a != null) {
            for (local i = 0; i < a.unitCount; i++) { try { local u = a.unit(i); if (u.experience < 9) { u.experience = u.experience + 1; n++ } } catch (e) {} }
        }
        log(n + " units trained")
        return "The veterans drill the garrison of the capital as they were drilled."
    },
    mystic = function(p, f) {
        try { local s = capitalOf(f), r = f.religionId, v = s.religion(r); if (v != null) s.setReligion(r, v + 0.05 > 1.0 ? 1.0 : v + 0.05) } catch (e) { log("faith: " + e) }
        return "Pilgrims come to the grave, and the faithful of the capital are more numerous."
    }
}

// ---------------------------------------------------------------- comings and goings
local function leave(key, c, f, why) {
    local p = person(key), s = st()
    dismiss(f, key)
    drop(s.court, key)
    s.road[key] <- (key in s.road ? s.road[key] : 0) + 1
    s.rest[key] <- I().quarter() + 4
    if (f != null && why != "") I().news(p.name + " leaves", p.name + " has left the court of " + I().fname(f) + ". " + why, [f.id])
}
local function passing(p, c, f, q) {
    local s = st(), text = p.name + ", " + p.who + ", is dead."
    dismiss(f, p.key)
    drop(s.court, p.key)
    s.gone[p.key] <- q
    if (q - c.since >= SERVED) { try { text = text + " " + LEGACY[p.kind](p, f) } catch (e) { log("legacy " + p.key + ": " + e) } }
    I().news("Death of " + p.name, text, [f.id], ridOf(p.regions[0]))
}
local function welcome(p, f) {
    local s = st(), q = I().quarter()
    pay(f, -p.price)
    s.court[p.key] <- { fid = f.id, since = q, debt = 0 }
    if (!attend(f, p.key)) log(p.key + " waits for a place beside the ruler")
    I().news(p.name + " at court", p.name + ", " + p.who + ", has entered the service of " + I().fname(f) + ".", [f.id], ridOf(p.regions[0]))
}
local function refuse(key) {
    local s = st(), p = person(key)
    drop(s.asked, key)
    s.road[key] <- (key in s.road ? s.road[key] : 0) + 1
    if (s.road[key] % p.regions.len() == 0) s.rest[key] <- I().quarter() + REST
}
local function offer(p, f) {
    local s = st(), q = I().quarter(), k = KINDS[p.kind]
    s.asked[p.key] <- q
    s.lastAsk["f" + f.id] <- q
    I().ask("dlva_people", f.id, p.name + " seeks a patron",
        p.name + ", " + p.who + ", would enter your service as a " + k.noun + ".\n\nPrice: " + p.price + " florins now, and " + (p.price / 10) + " each winter.\n" +
        k.gives + "\nLegacy, after two years or more of service: " + k.leaves + "\n\nRefuse, and they will try another court.", { key = p.key, fid = f.id })
}
local HANDLER = {
    accept = function(d) {
        local p = person(d.key), f = I().factionById(d.fid), s = st()
        if (p == null || d.key in s.court || d.key in s.gone) return
        if (f == null || !I().alive(f) || I().quarter() / 4 >= p.until || courtSize(d.fid) >= MAX_COURT) { refuse(d.key); return }
        if (money(f) < p.price) {
            refuse(d.key)
            I().news("An empty treasury", p.name + " waited for the money, saw that there was none, and left.", [f.id])
            return
        }
        drop(s.asked, d.key)
        welcome(p, f)
    },
    decline = function(d) { local s = st(); if (!(d.key in s.court) && !(d.key in s.gone)) refuse(d.key) },
    ai = function(d) { local p = person(d.key), f = I().factionById(d.fid); return money(f) > p.price * 4 && I().roll100() < 60 }
}

// ---------------------------------------------------------------- each quarter
local function courts(q) {
    local s = st(), keys = []
    foreach (k, c in s.court) keys.append(k)
    foreach (k in keys) {
        local c = s.court[k], p = person(k), f = I().factionById(c.fid)
        if (p == null) { drop(s.court, k); continue }
        if (f == null || !I().alive(f)) { leave(k, c, f, ""); continue }
        if (q / 4 >= p.until) { passing(p, c, f, q); continue }
        if (q % 4 == 0 && q > c.since) pay(f, -(p.price / 10))
        c.debt = money(f) < 0 ? c.debt + 1 : 0
        if (c.debt >= DEBT) { leave(k, c, f, "Nobody at a court in debt had been paid for a year."); continue }
        attend(f, k)
    }
}
local function seekers(q) {
    local s = st()
    foreach (p in PEOPLE) {
        local k = p.key
        if (k in s.gone || k in s.court) continue
        if (q / 4 < p.year) continue
        if (q / 4 >= p.until) { s.gone[k] <- q; drop(s.asked, k); continue }
        if (k in s.asked) { if (q - s.asked[k] > 8) drop(s.asked, k); continue }      // a lost card
        if (k in s.rest) { if (q < s.rest[k]) continue; drop(s.rest, k) }
        if (I().roll100() >= OFFER_CHANCE) continue
        local at = k in s.road ? s.road[k] : 0, f = ownerOf(p.regions[at % p.regions.len()])
        if (f == null || isSlave(f) || !I().alive(f) || !serves(p, f) || courtSize(f.id) >= MAX_COURT) { refuse(k); continue }
        local fk = "f" + f.id
        if (fk in s.lastAsk && q - s.lastAsk[fk] < ASK_GAP) continue
        offer(p, f)
    }
}
local function step(q) {
    local s = st()
    if (s.start < 0) s.start = q
    courts(q)
    if (q - s.start >= FIRST_WAIT) seekers(q)
}

local BOOT = { done = false }
local function boot() {
    if (BOOT.done || !("dlvaInc" in getroottable())) return
    BOOT.done = true
    I().handle("dlva_people", HANDLER)
    I().onQuarter(step)
    log("registered, " + PEOPLE.len() + " people")
}
boot()
::events.on("campaignTick", function(...) { if (!BOOT.done) try { boot() } catch (e) { log("boot failed: " + e) } })

::dlva_people_probe <- function() {
    local bad = 0, s = st()
    foreach (p in PEOPLE) {
        if (rec(p.key) == null) { bad++; log("no ancillary record for " + p.key) }
        foreach (r in p.regions) if (ownerOf(r) == null) { bad++; log("no town for region " + r) }
    }
    foreach (k, c in s.court) { local f = I().factionById(c.fid); log(person(k).name + " serves " + I().fname(f) + " since " + I().label(c.since) + (living(holderOf(f, k)) ? "" : " (no holder)")) }
    foreach (k, q in s.asked) log(person(k).name + " has been offered since " + I().label(q))
    local out = bad + " bad names; " + s.court.len() + " at court, " + s.gone.len() + " dead"
    log(out)
    return out
}
::dlva_people_force <- function(key) {
    local p = person(key), f = I().player(), s = st()
    if (p == null || f == null) return "no such person"
    if (key in s.court) return p.name + " already has a patron"
    offer(p, f)
    return "queued: end the turn"
}
log("loaded")
