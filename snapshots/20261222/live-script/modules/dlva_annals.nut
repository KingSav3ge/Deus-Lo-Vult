// ============================================================================
// Annals of the World - a dated year-book of the age, 1180 to 1300, in the spirit
// of the yearly historical events some mods carry. Own text and own code (DLVA,
// T!DEMARCH), free for other modders. Needs the event engine (::dlvaInc).
//   Each row is a year and a short entry. When the campaign reaches that year the
//   entry goes into the chronicle. A row marked headline (g) or one about your own
//   realm (about) also shows as a notice, if "Annals of the world" is on.
//   Rows that history in this game may have overturned carry a test: own (a region
//   and the realms that must hold it) or alive (realms that must still stand). If the
//   test fails, the row waits up to CFG.grace years for the map to agree, then lapses.
//   Rows from years already past when the script first runs are written quietly.
//   Spam caps: at most CFG.perTurn notices from this script in a turn, and the event
//   engine's own per-turn notice cap still applies on top.
//   Topics already dated elsewhere in DLVA (descr_events, the Fourth Crusade window,
//   great people) are left out here.
// Console: sq ::dlva_annals_status()   Log: "[ANNALS]".
// ============================================================================
local CFG = { grace = 2, perTurn = 1 }
local ROWS = [
    { y = 1180, t = "The Grail Romance", b = "At the court of Flanders, Chretien de Troyes is at work on the tale of Perceval and a mysterious grail. The story will outlive every king of the age." },
    { y = 1181, t = "A Merchant's Son at Assisi", b = "A son, Giovanni, called Francesco, is born to a cloth merchant of Assisi." },
    { y = 1182, t = "Riot in the Queen of Cities", b = "The people of Constantinople rise against the Latin merchants of the city. Thousands of Genoese and Pisans are killed or sold, and the West will not forget it.", own = ["Constantinople_Province", ["byzantine_empire"]], about = ["byzantine_empire", "genoa", "pisa", "venice"] },
    { y = 1183, t = "Peace at Constance", b = "The Emperor and the Lombard cities make peace at Constance. The cities keep their consuls and walls, and the Emperor keeps his crown over them in name.", alive = ["lombard_league", "holy_roman_empire"], about = ["lombard_league", "holy_roman_empire"] },
    { y = 1184, t = "Tamar Rules Alone", b = "Tamar, daughter of King Giorgi, rules Georgia in her own right. The poets of Tbilisi call her king, not queen.", alive = ["georgia"], about = ["georgia"] },
    { y = 1185, t = "The Lay of Igor", b = "Prince Igor of Novgorod-Seversk rides against the Cumans and is taken captive on the steppe. His defeat becomes the matter of a great song of the Rus.", about = ["cumans", "chernihiv", "kyiv"] },
    { y = 1186, t = "The End That Did Not Come", b = "Astrologers of East and West foretold that the planets meeting in the sign of the Scales would bring storms to end the world in September. The month passes in fair weather." },
    { y = 1187, t = "Jerusalem Has Fallen", g = true, b = "Salah ad-Din has taken Jerusalem. The crosses come down from the Dome of the Rock, and the call for a new crusade goes out across Christendom.", own = ["Jerusalem_Province", ["ayyubids"]], about = ["ayyubids", "jerusalem", "papal_states"] },
    { y = 1188, t = "Townsmen at the King's Council", b = "King Alfonso of Leon summons the towns to his council at Leon alongside bishops and nobles, among the first such assemblies in Christendom.", alive = ["leon"], about = ["leon"] },
    { y = 1189, t = "The Grand Zupan Receives an Emperor", b = "Stefan Nemanja of Serbia receives the crusading Emperor at Nis with feasts and offers of men, hoping to win a crown against the Greeks.", alive = ["serbia"], about = ["serbia", "holy_roman_empire"] },
    { y = 1190, t = "A Hospital Under Sail-Cloth", b = "Merchants of Lubeck and Bremen raise a field hospital at the camp before Acre, under sail-cloth from their ships. Its brothers will become the Teutonic Order." },
    { y = 1191, t = "A Town Called Bern", b = "Duke Berthold of Zahringen founds a town on a loop of the river Aare and, the story goes, names it for the first beast slain in the hunt: a bear." },
    { y = 1192, t = "The Second Field of Tarain", b = "Muhammad of Ghor breaks the Rajput host of Prithviraj at Tarain. The road to Delhi lies open to the Ghurid sultans.", about = ["ghurids"] },
    { y = 1193, t = "A Tower of Victory", b = "At Delhi the Ghurid general Qutb ud-Din Aibak begins a great tower of victory beside his new mosque.", about = ["ghurids"] },
    { y = 1194, t = "Chartres Burns", b = "Fire destroys most of the cathedral of Chartres. When the Virgin's tunic is found unharmed in the crypt, the people take it as a sign to rebuild greater still." },
    { y = 1195, t = "The Philosopher in Disgrace", b = "Ibn Rushd, the great commentator on Aristotle, is sent from Cordoba in disgrace, and some of his books are burned. In the schools of the Latins his fame is only beginning." },
    { y = 1196, t = "A Prince Turns Monk", b = "Stefan Nemanja lays down his rule and takes the habit as the monk Simeon. He will end his days on the Holy Mountain of Athos.", alive = ["serbia"], about = ["serbia"] },
    { y = 1197, t = "Hungry Years", b = "Rain and failed harvests bring hunger across the West. Chroniclers write of the poor dying in the streets and bread at many times its price." },
    { y = 1198, t = "A Young Pope", g = true, b = "Lotario dei Conti di Segni is chosen pope at thirty-seven and takes the name Innocent. He means to stand above every crown in Christendom.", alive = ["papal_states"], about = ["papal_states"] },
    { y = 1199, t = "Brothers of the Captives", b = "The Order of the Holy Trinity, founded to ransom Christians held captive by the Moors, spreads from its first houses in France." },
    { y = 1200, t = "The Knight and the Grail", b = "In Franconia, Wolfram von Eschenbach writes Parzival, the tale of a foolish boy who becomes a knight of the Grail." },
    { y = 1201, t = "A City at the Mouth of the Daugava", b = "Bishop Albert of Livonia founds Riga near the mouth of the Daugava, with merchants from Gotland and the German towns." },
    { y = 1202, t = "The Earth Shakes", b = "A great earthquake shakes Syria and the coast of the Levant. Walls fall at Acre, Tyre and Nablus, and Damascus mourns its dead." },
    { y = 1203, t = "Brothers of the Sword", b = "Bishop Albert raises a brotherhood of knights to defend his church in Livonia, the Sword Brothers." },
    { y = 1204, t = "A Fortress Called the Louvre", b = "King Philip's new fortress on the Seine, west of Paris, is finished. Its great round keep holds the treasury and the king's prisoners.", alive = ["france"], about = ["france"] },
    { y = 1205, t = "The Song of the Nibelungs", b = "A poet in the Danube lands writes down the old tale of Siegfried, Kriemhild and the doom of the Burgundians." },
    { y = 1206, t = "A Slave Sultan", b = "Muhammad of Ghor is killed at prayer on the Indus. His freed slave Qutb ud-Din Aibak rules Delhi as sultan.", about = ["ghurids"] },
    { y = 1207, t = "A Boy Born at Balkh", b = "Jalal ad-Din Muhammad is born at Balkh, son of a learned preacher. The world will know him as Rumi." },
    { y = 1208, t = "England Under Interdict", b = "The pope lays England under interdict. The church bells fall silent and the dead are buried without rites.", alive = ["england", "papal_states"], about = ["england", "papal_states"] },
    { y = 1209, t = "Scholars on the Fens", b = "After a quarrel with the townsmen of Oxford, a band of scholars leaves for Cambridge and begins to teach there." },
    { y = 1210, t = "Aristotle Forbidden", b = "A council at Paris forbids the masters to lecture on Aristotle's books of natural philosophy. The students read them all the same." },
    { y = 1211, t = "Reims Rebuilt", b = "The cathedral of Reims, where the kings of France are crowned, burned last year. Work begins on a new one." },
    { y = 1212, t = "London Burns", b = "Fire sweeps across London Bridge and the Southwark shore. Many are trapped between the flames on the bridge." },
    { y = 1213, t = "A Marshal's Chronicle", b = "Geoffrey of Villehardouin, marshal of Champagne, writes of the crusade he served, one of the first histories in the French tongue." },
    { y = 1214, t = "Oxford's First Charter", b = "A papal legate grants the masters of Oxford their first rights over the town, and fines on the burghers who hanged two clerks." },
    { y = 1215, t = "Fire in the Far East", g = true, b = "Merchants bring word that a khan of the steppe has taken and burned Zhongdu, the northern capital of the Jin. The world beyond the deserts is stirring." },
    { y = 1216, t = "Letters from Acre", b = "Jacques de Vitry, new bishop of Acre, writes home of the pious women of Liege who live by their own hands, and of the Lesser Brothers who own nothing." },
    { y = 1217, t = "A Boy King in Norway", b = "Haakon Haakonsson, a king's son carried to safety as an infant through the winter mountains, is made king of Norway at thirteen.", alive = ["norway"], about = ["norway"] },
    { y = 1218, t = "The Schools of Salamanca", b = "King Alfonso of Leon founds schools at Salamanca that will become one of the great universities of Christendom.", alive = ["leon"], about = ["leon"] },
    { y = 1219, t = "A Serbian Church", b = "Sava, son of Stefan Nemanja, is made the first archbishop of a Serbian church of its own, consecrated at Nicaea.", alive = ["serbia"], about = ["serbia"] },
    { y = 1219, t = "A Banner from Heaven", b = "The Danes say that at Lyndanisse in Estonia a red banner with a white cross fell from the sky, and with it they won the day.", alive = ["denmark"], about = ["denmark", "estonians"] },
    { y = 1220, t = "Amiens Begun", b = "At Amiens the first stones are laid of a cathedral meant to be the tallest and broadest in France." },
    { y = 1221, t = "Burgos Begun", b = "Bishop Maurice of Burgos lays the first stone of a new cathedral in the French style." },
    { y = 1222, t = "The Golden Bull", b = "King Andrew of Hungary seals a Golden Bull granting his nobles their rights, and their right to resist a king who breaks it.", alive = ["hungary"], about = ["hungary"] },
    { y = 1222, t = "Masters at Padua", b = "Masters and students leaving Bologna begin to teach at Padua." },
    { y = 1223, t = "A Manger at Greccio", b = "At Greccio, Brother Francis keeps Christmas with a manger, an ox and an ass, so the people may see the poverty of the Child." },
    { y = 1224, t = "An Emperor's School", b = "Emperor Frederick founds a school at Naples to train lawyers and officials for his kingdom, the first university founded by a prince." },
    { y = 1225, t = "A Son of Aquino", b = "Thomas, son of the Count of Aquino, is born in the castle of Roccasecca." },
    { y = 1226, t = "Brother Francis Dies", b = "Francis of Assisi dies on the bare earth at the Portiuncula, singing his Canticle of the Sun." },
    { y = 1227, t = "Toledo Begun", b = "Archbishop Rodrigo lays the first stone of the new cathedral of Toledo, on the site of the great mosque." },
    { y = 1228, t = "Saint Francis", b = "Francis of Assisi is declared a saint, and work begins on a great double church over his tomb." },
    { y = 1229, t = "A University at Toulouse", b = "A university is founded at Toulouse, where doubt has long run deep, to teach sound doctrine." },
    { y = 1230, t = "The Mirror of the Saxons", b = "Eike von Repgow sets down the customary law of the Saxons in their own tongue. The Sachsenspiegel will be copied for centuries." },
    { y = 1231, t = "Mother of Sciences", b = "Pope Gregory confirms the rights of the masters of Paris, after a long strike in which the schools stood empty." },
    { y = 1232, t = "Anthony of Padua", b = "Less than a year after his death, the Franciscan preacher Anthony of Padua is made a saint." },
    { y = 1233, t = "Books on the Fire", b = "At Montpellier, Jewish scholars quarrel over the philosophy of Maimonides. Some of his books are burned in the town square." },
    { y = 1234, t = "The Law of the Church", b = "Raymond of Penyafort completes a great collection of church law for Pope Gregory, sent to the schools of Bologna and Paris." },
    { y = 1235, t = "Saint Elizabeth", b = "Elizabeth of Hungary, who gave away a landgravine's wealth to the poor of Marburg, is made a saint four years after her death." },
    { y = 1236, t = "The Bells of Cordoba", g = true, b = "Cordoba, once the seat of the caliphs, has fallen to the Christians. The bells taken from Santiago are carried home.", own = ["Cordoba_Province", ["castile", "leon", "spain"]], about = ["castile", "leon", "spain", "almohads"] },
    { y = 1237, t = "Two Orders Joined", b = "The Sword Brothers, broken by the Lithuanians, are joined to the Teutonic Order.", alive = ["teutonic_order"], about = ["teutonic_order", "lithuania"] },
    { y = 1238, t = "Valencia Taken", b = "King James of Aragon enters Valencia after a long siege.", own = ["Valencia_Province", ["aragon"]], about = ["aragon"] },
    { y = 1238, t = "The Red Fort", b = "At Granada, Muhammad ibn Nasr begins a red fortress on the hill above the city, the Alhambra." },
    { y = 1239, t = "A Shrine of Thorns", b = "King Louis of France buys the Crown of Thorns from the Latin Emperor in Constantinople and walks barefoot to receive it.", alive = ["france"], about = ["france"] },
    { y = 1240, t = "A Book on Trial", b = "At Paris the Talmud is put on trial before the queen mother. Rabbis are made to defend it against a convert's charges." },
    { y = 1241, t = "Death at Reykholt", b = "Snorri Sturluson, poet, lawspeaker and teller of the old tales of the gods, is killed in his cellar at Reykholt." },
    { y = 1242, t = "A Chapel of Glass", b = "King Louis begins a chapel in his Paris palace to hold the Crown of Thorns, walled almost wholly in stained glass.", alive = ["france"], about = ["france"] },
    { y = 1243, t = "A Pope After Long Waiting", b = "After almost two years without a pope, Sinibaldo Fieschi of Genoa is chosen and takes the name Innocent.", alive = ["papal_states"], about = ["papal_states"] },
    { y = 1244, t = "A Vow in Sickness", b = "King Louis of France, near death from fever, takes the cross. When he recovers he begins to gather men and ships for the East.", alive = ["france"], about = ["france"] },
    { y = 1245, t = "A Council at Lyon", b = "Pope Innocent holds a council at Lyon and declares the Emperor deposed. The Emperor answers that he still wears his crowns.", alive = ["papal_states", "holy_roman_empire"], about = ["papal_states", "holy_roman_empire"] },
    { y = 1246, t = "Corpus Christi", b = "At Liege the bishop orders a feast in honour of the Body of Christ, after the visions of the nun Juliana." },
    { y = 1247, t = "Hermits of Mount Carmel", b = "The hermits of Mount Carmel, driven out of the East, are given a new rule to live as friars in the towns of the West." },
    { y = 1248, t = "Cologne Begun", b = "Archbishop Konrad lays the first stone of a new cathedral at Cologne for the relics of the Three Kings." },
    { y = 1248, t = "Seville Taken", g = true, b = "Seville, greatest city of al-Andalus, has fallen to the Christians after a siege of more than a year.", own = ["Seville_Province", ["castile", "leon", "spain"]], about = ["castile", "leon", "spain", "almohads"] },
    { y = 1249, t = "A College at Oxford", b = "William of Durham leaves money to keep masters at Oxford. University College will grow from it." },
    { y = 1250, t = "On Hunting with Birds", b = "The Emperor Frederick finishes his book on falconry, built from his own watching of birds and not only from ancient writers." },
    { y = 1251, t = "The Shepherds' Crusade", b = "Shepherds and peasants gather in northern France behind a preacher called the Master of Hungary, to free their captive king. They end by sacking towns and are scattered." },
    { y = 1252, t = "The Golden Florin", g = true, b = "Florence strikes a coin of pure gold, the florin. Genoa follows with its own. Gold coin returns to the West after centuries." },
    { y = 1253, t = "Clare of Assisi", b = "Clare of Assisi dies two days after the pope approves the rule she wrote for her sisters." },
    { y = 1254, t = "A League of the Rhine", b = "Mainz, Worms, Cologne and many other towns join a league to keep the peace on the Rhine and stop unlawful tolls." },
    { y = 1255, t = "A Castle Called Konigsberg", b = "The Teutonic Knights build a castle on the Pregel and name it for the King of Bohemia who rode with them.", alive = ["teutonic_order"], about = ["teutonic_order", "prussians", "bohemia"] },
    { y = 1256, t = "The Great Union", b = "The pope unites scattered groups of hermits into one Order of the Hermits of Saint Augustine." },
    { y = 1257, t = "A House for Poor Scholars", b = "Robert of Sorbon, chaplain to the king, founds a house in Paris for poor masters of theology. The Sorbonne is born." },
    { y = 1258, t = "The Rose Garden", b = "At Shiraz, the poet Saadi completes his Gulistan, the Rose Garden, a book of tales and counsel in prose and verse." },
    { y = 1259, t = "A Monk's Great Chronicle", b = "Matthew Paris of Saint Albans dies. His Greater Chronicle and his maps record the affairs of half the known world." },
    { y = 1260, t = "The Flagellants", b = "At Perugia, crowds begin to march from town to town whipping themselves in penance. The movement sweeps through Italy." },
    { y = 1261, t = "The Book of Treasure", b = "Brunetto Latini, in exile in France, writes a great book of all knowledge in French, the Livre dou Tresor." },
    { y = 1262, t = "Burghers of Strasbourg", b = "The townsmen of Strasbourg defeat their bishop's knights at Hausbergen and take the rule of their city for themselves." },
    { y = 1263, t = "Disputation at Barcelona", b = "Before King James of Aragon, the rabbi Nahmanides debates a Christian convert, and the king rewards him for his defence.", alive = ["aragon"], about = ["aragon"] },
    { y = 1264, t = "A Feast for All", b = "The pope makes the feast of Corpus Christi a feast of the whole Church." },
    { y = 1265, t = "Burgesses in Parliament", b = "Simon de Montfort calls knights and burgesses of the towns to a parliament at Westminster.", alive = ["england"], about = ["england"] },
    { y = 1266, t = "The Merchants of Bruges", b = "Bruges grows into the great market of the North. Italian, Hanseatic and Castilian merchants all keep houses there." },
    { y = 1267, t = "The Pulpit of Siena", b = "Nicola Pisano and his pupils finish a marble pulpit for Siena cathedral, carved with the life of Christ and the Last Judgement." },
    { y = 1268, t = "An Empty Throne", b = "Pope Clement dies at Viterbo. The cardinals cannot agree, and the see of Peter will stand empty for almost three years.", alive = ["papal_states"], about = ["papal_states"] },
    { y = 1269, t = "A Letter on the Lodestone", b = "Before Lucera, a soldier-scholar called Peter Peregrinus writes on the magnet and the compass needle." },
    { y = 1270, t = "Errors Condemned", b = "The bishop of Paris condemns thirteen teachings drawn from Aristotle and Averroes." },
    { y = 1271, t = "The Longest Conclave", b = "After nearly three years, and after the people of Viterbo took the roof off their palace, the cardinals choose a pope. He takes the name Gregory.", alive = ["papal_states"], about = ["papal_states"] },
    { y = 1272, t = "Mills for Silk", b = "At Bologna, water-driven mills twist silk thread faster than any spinner's hand." },
    { y = 1273, t = "The Mystic of Konya", b = "Rumi dies at Konya. Men of every faith in the city follow his bier.", about = ["rum"] },
    { y = 1274, t = "A Second Council at Lyon", b = "A council at Lyon proclaims the union of the Greek and Latin churches. Thomas Aquinas dies on the road to it, and Bonaventure during it." },
    { y = 1275, t = "The Great Art", b = "On Majorca, Ramon Llull works out his Great Art, a method he believes can prove the truths of faith to any reasoning person." },
    { y = 1276, t = "Paper at Fabriano", b = "Papermakers at Fabriano use water-driven hammers, glue from animal hides and watermarks. Their paper will spread through Italy." },
    { y = 1277, t = "Two Hundred and Nineteen Errors", b = "The bishop of Paris condemns two hundred and nineteen teachings of the masters of arts, and some say Thomas Aquinas among them." },
    { y = 1278, t = "The Holy Field at Pisa", b = "Pisa begins a cloister around earth said to come from Golgotha, carried home by its ships." },
    { y = 1279, t = "Land for the Dead Hand", b = "The English crown forbids land to pass to the church without the king's leave.", alive = ["england"], about = ["england"] },
    { y = 1280, t = "The Universal Doctor", b = "Albert the Great, teacher of Thomas Aquinas and writer on every kind of creature, plant and stone, dies at Cologne." },
    { y = 1281, t = "A Bey in Bithynia", b = "Osman, son of Ertugrul, succeeds his father as chief of a small Turkish march on the Byzantine frontier near Sogut." },
    { y = 1282, t = "The Priors of the Guilds", b = "At Florence the great guilds take the government into their own hands through priors chosen from their members.", alive = ["florence"], about = ["florence"] },
    { y = 1283, t = "Prussia Subdued", b = "After half a century of war, the last Prussian tribes submit to the Teutonic Order.", alive = ["teutonic_order"], about = ["teutonic_order", "prussians"] },
    { y = 1284, t = "The Piper of Hameln", b = "The town of Hameln records that a hundred and thirty of its children went away on Saint John's Day and never came home." },
    { y = 1284, t = "The Vault Falls at Beauvais", b = "The choir vault of Beauvais, the highest ever raised, falls in. The masons begin again with more piers." },
    { y = 1285, t = "Statutes of Westminster", b = "King Edward's council puts out a great statute on land, inheritance and the courts.", alive = ["england"], about = ["england"] },
    { y = 1286, t = "Glass for Old Eyes", b = "Craftsmen in northern Italy make the first spectacles, so that old scholars and scribes may read again." },
    { y = 1287, t = "Saint Lucy's Flood", b = "A great storm flood breaks the dykes of Holland and Frisia. Tens of thousands drown, and the sea opens a channel toward Amsterdam." },
    { y = 1288, t = "The Wonders of Milan", b = "Bonvesin da la Riva counts the wonders of Milan: its gates, its wells, its ovens, its two hundred thousand souls." },
    { y = 1289, t = "Schools at Montpellier", b = "The pope confirms the schools of Montpellier as a university, famous for medicine." },
    { y = 1290, t = "A University at Lisbon", b = "King Denis of Portugal founds a general school at Lisbon.", alive = ["portugal"], about = ["portugal"] },
    { y = 1291, t = "The Vivaldi Brothers", g = true, b = "Two Genoese brothers, Ugolino and Vadino Vivaldi, sail past the Pillars of Hercules to reach the Indies by the Ocean. They are never heard from again." },
    { y = 1292, t = "The Wonderful Doctor", b = "Roger Bacon, who wrote that experiment must test what reason claims, dies at Oxford." },
    { y = 1293, t = "Ordinances of Justice", b = "Florence passes ordinances barring the great families from its highest offices.", alive = ["florence"], about = ["florence"] },
    { y = 1294, t = "The Hermit Pope", b = "The hermit Pietro da Morrone, made pope against his will, gives up the papacy after five months.", alive = ["papal_states"], about = ["papal_states"] },
    { y = 1295, t = "The Model Parliament", b = "King Edward summons lords, clergy, knights and burgesses together, so that what touches all may be approved by all.", alive = ["england"], about = ["england"] },
    { y = 1296, t = "A Cathedral for Florence", b = "Florence lays the first stone of a new cathedral, Santa Maria del Fiore, meant to outdo every church in Tuscany." },
    { y = 1297, t = "The Great Council Closed", b = "Venice closes its Great Council to all but the families who already sit in it.", alive = ["venice"], about = ["venice"] },
    { y = 1299, t = "Osman's Beylik", b = "Osman's march in Bithynia now holds castles and towns of its own. Its people will be called Ottomans after him." },
    { y = 1300, t = "The First Jubilee", g = true, b = "Pope Boniface proclaims a year of Jubilee. Pilgrims crowd into Rome by the hundred thousand." }
]
local function I() { return ::dlvaInc }
local function log(m) { try { println("[ANNALS] " + m) } catch (e) {} }
local function wanted() { try { return ::dlvaOptionOn("annals") } catch (e) { return true } }
local function st() { return I().store("annals", { done = {}, firstYear = -1, shownQ = -1, shownN = 0, lapsed = 0, written = 0 }) }
local function rowKey(i, r) { return r.y + ":" + i }
local function byName(n) { foreach (f in I().factions()) if (f.name == n) return f; return null }
local function ok(r) {
    if ("alive" in r) foreach (n in r.alive) { local f = byName(n); if (f == null || !I().alive(f)) return false }
    if ("own" in r) {
        local id = I().ownerId(I().settlementOf(I().region(r.own[0])))
        local hit = false
        foreach (n in r.own[1]) { local f = byName(n); if (f != null && f.id == id) hit = true }
        if (!hit) return false
    }
    return true
}
local function placeOf(r) { if (!("own" in r)) return -1; try { return I().region(r.own[0]).id } catch (e) { return -1 } }
local function mine(r, p) { if (!("about" in r)) return false; foreach (n in r.about) if (n == p.name) return true; return false }
local function step(q) {
    local s = st(), year = q / 4
    if (s.firstYear < 0) s.firstYear = year
    local p = I().player()
    if (s.shownQ != q) { s.shownQ = q; s.shownN = 0 }
    foreach (i, r in ROWS) {
        local k = rowKey(i, r)
        if (k in s.done || r.y > year) continue
        if (!ok(r)) {
            if (year > r.y + CFG.grace) { s.done[k] <- "lapsed"; s.lapsed++ }
            continue
        }
        s.done[k] <- "written"; s.written++
        local text = r.t + ". " + r.b
        local loud = r.y >= s.firstYear && p != null && wanted() && ((("g" in r) && r.g) || mine(r, p)) && s.shownN < CFG.perTurn
        if (loud) { s.shownN++; I().news("Annals of " + r.y + ": " + r.t, r.b, [p.id], placeOf(r)) }
        else I().chronicle(text, placeOf(r))
    }
}
I().onQuarter(function(q) { try { step(q) } catch (e) { log("step: " + e) } })
::dlva_annals_status <- function() {
    local s = st(), r = ROWS.len() + " rows, " + s.written + " written, " + s.lapsed + " lapsed, first year " + s.firstYear
    log(r); return r
}
log("loaded: " + ROWS.len() + " rows")
