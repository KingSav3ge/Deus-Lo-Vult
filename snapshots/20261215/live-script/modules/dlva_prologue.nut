// ============================================================================
// DLVA Prologue - "The World in This Age", the book that opens a new campaign.
// Replaces the one-line scroll of dlva_ai_reigns, which now hands its list of
// neighbours over in ::dlvaAgeNote (only ever set in a fresh campaign).
// Built by work/claude-prologue-20261213/tools/build.py: edit text.py, not this.
// Console: sq ::dlva_prologue()   open it again at any time
// Log: "[PROLOGUE]".
// ============================================================================
local function log(m) { try { println("[PROLOGUE] " + m) } catch (e) {} }

// paras = [lines the paragraph takes, text]
local CH = [
    { tab = "The World in 1180", head = "The world in the summer of 1180", paras = [
        [2, "It is summer, in the year 1180. The old powers still stand, and almost all of them are more fragile than they look."],
        [5, "In Constantinople the emperor Manuel Komnenos lies sick, and his heir is a child. In Paris a paralysed king has already handed the crown to his son. In Jerusalem the king is nineteen and dying slowly of leprosy, while across the Jordan one man, Saladin, rules both Cairo and Damascus. In Baghdad a new caliph means to be a ruler again, after two centuries of caliphs who took orders from soldiers."],
        [4, "Trade ties these courts together more closely than their treaties do. Venetian and Genoese ships carry pepper, silk, timber and pilgrims. Gold crosses the Sahara on camels and sails up the coast of East Africa. Furs and slaves come down the rivers of the Rus."],
        [3, "Beyond the western ocean lie peoples none of these kings has heard of, with cities, roads and wars of their own. Only a few thousand Norse in Greenland live on the edge of both worlds."],
        [2, "And far to the east, on the grasslands of Mongolia, a chieftain's orphaned son of about eighteen is gathering his first followers. His name is Temujin."]] },
    { tab = "The Latin West", head = "The Latin West", paras = [
        [4, "The most powerful man in France is the king of England. Henry II holds everything from the Scottish border to the Pyrenees, and has already fought one war against his own sons. Old Louis VII is finished. His son Philip, crowned last year, is a boy whom nobody yet fears."],
        [4, "Frederick Barbarossa has turned defeat into order. The Lombard cities beat him at Legnano in 1176, he made peace with Pope Alexander III, and this spring he broke his mightiest prince, Henry the Lion, and shared out his duchies. The truce in Italy has three years left to run."],
        [3, "In the south, Norman kings rule Sicily with Greek admirals, Arab clerks and Latin bishops. Venice, Genoa and Pisa compete for every harbour from Tunis to the Black Sea."],
        [4, "Spain is five Christian kingdoms that fight each other as readily as they fight the Moors. Portugal's crown was recognised by the pope only last year. South of them stand the Almohads, caliphs of Marrakesh and Seville, who hold the richest half of the peninsula."],
        [2, "In Ireland, Norman adventurers have held Dublin for ten years, and the high king, Rory O'Connor, has had to come to terms with them."]] },
    { tab = "The North", head = "The North and the Baltic", paras = [
        [3, "Norway has two kings. Magnus Erlingsson was crowned by the Church, and Sverre came out of the forests with an army of outlaws called the Birchlegs. Last year Sverre killed Magnus's father in battle at Nidaros. The war is not over."],
        [4, "Denmark is strong under Valdemar and his warrior archbishop Absalon, who have burned the temples of the Wends and opened the southern Baltic to Danish ships. In Sweden, Knut Eriksson holds a throne that two families have been killing each other for."],
        [2, "Iceland has no king at all. Its chieftains settle matters at the Althing, and its farmers write down the old stories."],
        [4, "East of the Vistula the gods are still the old ones. Prussians, Lithuanians, Semigallians and Estonians keep their sacred groves and raid their Christian neighbours, who raid them back. No missionary has had much success there. The next ones will bring knights."],
        [2, "Poland, under Casimir the Just, is one realm in name and several duchies in practice. Bohemia's dukes rise and fall by the emperor's favour."]] },
    { tab = "Byzantium", head = "Byzantium and the Balkans", paras = [
        [4, "For thirty-seven years Manuel Komnenos has made the empire feared from Antioch to Ancona. Four years ago the Turks of Rum destroyed his army in the pass of Myriokephalon. The empire kept its borders, but the dream of winning back Anatolia died there."],
        [4, "Now he is ill. His son Alexios is ten years old and newly married to a French princess of about the same age. The regency will fall to a Latin empress whom the city dislikes, and an ambitious cousin, Andronikos Komnenos, is waiting on the Black Sea coast."],
        [2, "The Italians live in Constantinople by the thousand, rich on their privileges, and the people hate them."],
        [4, "Stefan Nemanja of Serbia bows to Manuel, and to nobody after him. Ban Kulin governs Bosnia much as he likes. Bela of Hungary was raised at Manuel's own court and knows exactly how weak it is. The Bulgarians have been imperial subjects for over a century and a half, and have not forgotten that they once had tsars."],
        [2, "In Konya, Sultan Kilij Arslan is old and has many sons, each of whom expects a share."]] },
    { tab = "Rus and the Steppe", head = "The Rus and the steppe", paras = [
        [4, "Kiev is still called the mother of Rus cities, but the princes of Vladimir sacked it eleven years ago and went home again. Power has moved to the forests, where young Vsevolod, whom they will call the Big Nest, is gathering the north-east under one hand."],
        [4, "The rest belongs to cousins. Chernihiv, Smolensk, Volhynia, Halych and Polotsk each have their own prince, their own quarrels and a claim on someone else's town. Novgorod hires its princes and dismisses them, and lives on furs and the Baltic trade."],
        [3, "South of the forest begins the open grass. The Cumans hold it from the Danube to the Volga. Khan Konchak raids the Rus one summer and marries his children to them the next."],
        [2, "On the middle Volga the Bulgars, Muslims for two and a half centuries, tax every boat between the Baltic and the Caspian."],
        [3, "South of the steppe, behind the Caucasus, Georgia is stronger than it has ever been. King Giorgi has had his daughter Tamar crowned beside him, and not all his nobles have accepted it."]] },
    { tab = "The Near East", head = "The Holy Land and Egypt", paras = [
        [4, "The crusader states are four generations old and short of men. Baldwin IV of Jerusalem beat Saladin at Montgisard three years ago, when he was sixteen and already a leper. This year they agreed a truce. At court, two parties are waiting to rule after him."],
        [4, "Saladin came to Egypt as another man's officer. He has since ended the Fatimid caliphate, taken Damascus and sent his family to hold Yemen. Aleppo and Mosul still belong to the house of Zengi, who call him a usurper. While they resist him, Jerusalem is safe."],
        [3, "Cilicia is an Armenian principality in the hills between Greeks, Turks and Franks, and makes use of all three. In the mountains of Syria the Assassins of Rashid al-Din Sinan have twice tried to kill Saladin."],
        [3, "In Arabia the sharifs keep Mecca and Medina under whichever sultan pays for the pilgrimage. Yemen's highlands, the pearl towns of the Gulf and the ports of Oman answer mostly to themselves."]] },
    { tab = "Persia and the East", head = "Persia and the East", paras = [
        [4, "The empire of the Great Seljuks is gone, though there is still a Seljuk sultan in Hamadan. He is a boy, and the real ruler is the atabeg Jahan Pahlavan, who governs from Azerbaijan to Isfahan. Around him are emirs with old titles and small armies."],
        [2, "In Baghdad, al-Nasir became caliph this spring. He is in his early twenties and means to rule Iraq himself."],
        [3, "On the lower Oxus, Tekish is shah of Khwarazm and pays tribute to the Qara Khitai. His brother Sultan Shah, who thinks the throne is his, has set himself up at Merv with their help."],
        [3, "The Qara Khitai came out of China as exiles, broke the Seljuks near Samarkand in 1141, and have ruled the Silk Road cities ever since. They are not Muslims. Stories about them reach the Latins as tales of a Christian king called Prester John."],
        [2, "In the mountains of Ghor two brothers share one ambition. Ghiyath al-Din looks west to Khorasan. Muizz al-Din has taken Ghazni and looks past the Indus to India."]] },
    { tab = "Africa", head = "Africa", paras = [
        [2, "North of the Sahara the Almohads rule from the Atlantic to Tunis. Their enemies are the Banu Ghaniya, the last of the Almoravids, who hold Majorca and have ships."],
        [4, "South of the desert the old empire of Ghana is a shadow. The smith-kings of Soso are rising in its place, and the Malinke chiefs of Manden pay them for peace. Gao and Djenne grow on the river trade, and the mais of Kanem send caravans north to the Fezzan."],
        [2, "In the forests, the artists of Ife shape brass and clay into faces as fine as any in the world. Benin is young."],
        [4, "On the upper Nile, Christian Makuria has kept its treaty with Egypt for five hundred years, longer than any treaty in Europe has lasted. It may not outlive Saladin. In the Ethiopian highlands the Zagwe kings rule another old Christian realm, with Muslim Shewa and pagan Damot on its borders."],
        [2, "On the east coast, Kilwa is taking over the gold that comes up from Sofala. Its sultans build in coral stone and trade with Arabia, Persia and India."]] },
    { tab = "The Americas", head = "The lands beyond the ocean", paras = [
        [3, "Cahokia, near the meeting of the Missouri and the Mississippi, was the greatest city north of Mexico. It is past its height, and its people have lately put up a log wall around its centre. Etowah and Moundville are growing in the south-east."],
        [2, "In the desert south-west, fifty years of drought have emptied the great houses of Chaco. Their builders are moving north and beginning to settle near the cliffs."],
        [4, "In Mexico, Tula of the Toltecs has fallen, and every town claims to be its heir. Cholula keeps the greatest pyramid on earth. Mixtec and Zapotec lords fight and marry in the southern mountains. In Yucatan, Chichen Itza is fading and Mayapan is rising."],
        [3, "In Peru the lords of Chimor are building Chan Chan, a city of mud brick on a desert coast. Cajamarca and the Wanka hold the highlands. The Inca are one small people among many, in a valley called Cuzco."],
        [4, "Between them live the Muisca and the Tairona, the Taino of the islands, the mound builders of the Amazon mouth, the Iroquoian farmers, the hunters of the plains, and the whalers and carvers of the Pacific north-west. None of them knows of Europe. That can change."]] },
    { tab = "The 1200s: West", head = "What the 1200s hold: the West", paras = [
        [1, "This is how it went once. In your game, none of it is certain."],
        [3, "Within seven years of now, Constantinople turns on its Latins, Bulgaria breaks free, and Saladin takes Jerusalem. Three kings march to win it back. Barbarossa drowns on the way."],
        [3, "The new century opens with a disaster. In 1204 a crusade that was meant for Egypt sacks Constantinople instead. The Greeks win the city back in 1261, but never the empire."],
        [4, "Philip, the boy king, takes Normandy and Anjou, and wins at Bouvines in 1214. A year later the English barons force a charter on King John. In Spain the Almohads are broken at Las Navas de Tolosa in 1212, and by 1250 only Granada is left to the Muslims."],
        [4, "Crusaders turn on the heretics of Toulouse and the pagans of the Baltic, where the Teutonic Knights found a state of their own. Emperor Frederick II regains Jerusalem by treaty, while excommunicated. Louis of France loses an army on the Nile. In 1291 Acre falls, and the crusader states are gone."],
        [2, "It is also the century of the universities, the friars, the great cathedrals, and merchants who travel as far as China."]] },
    { tab = "The 1200s: East", head = "What the 1200s hold: the East and beyond", paras = [
        [2, "In 1206 the tribes of Mongolia proclaim Temujin their ruler. The world learns him by his title: Genghis Khan."],
        [4, "By then the Ghurids have taken Delhi, and Khwarazm is about to swallow Persia and bring down the Qara Khitai. It looks like the next great empire. In 1218 one of its governors seizes a Mongol caravan at Otrar. Three years later Samarkand, Merv and Nishapur lie in ruins."],
        [4, "The Mongols beat the Rus and the Cumans on the Kalka in 1223, and go home. In 1236 they come back to stay. Volga Bulgaria, Ryazan, Vladimir and Kiev burn. In 1241 they destroy the armies of Poland and Hungary within two days of each other. In 1258 they take Baghdad, and the caliph dies with his city."],
        [3, "Two years later, at Ain Jalut, the slave soldiers of Egypt, the Mamluks, stop them. In the wreck of Seljuk Anatolia, a minor chief called Osman starts a small war of his own."],
        [4, "In West Africa, Sundiata Keita defeats Soso and founds the empire of Mali. In Ethiopia, churches are cut out of living rock at Lalibela. In America, Cahokia and the cliff towns empty, Mayapan rules Yucatan, and a wandering people called the Mexica reach the Valley of Mexico."],
        [1, "All of that is still to come. It is the summer of 1180, and your council is waiting."]] }
]
local S = { page = 0, notes = [] }
local function K() { return ::dlvaUI.kit }

// The launcher bar lists every registered screen, so this one is only registered while it is open.
local function remove() {
    local k = K()
    foreach (i, t in k.tabs) if (t.id == "prologue") { k.tabs.remove(i); break }
    if (k.open == "prologue") k.open = null
}
local function draw(a) {
    local k = K(), n = CH.len() + (S.notes.len() > 0 ? 1 : 0)
    if (S.page >= n) S.page = 0
    for (local i = 0; i < n; i++)
        if (k.button(i < CH.len() ? CH[i].tab : "Your neighbours", a.x, a.y + i * 40, 224, 34, true, null, i == S.page, "ch" + i)) S.page = i
    local x = a.x + 248, y = a.y + 46
    if (S.page < CH.len()) {
        local c = CH[S.page]
        k.text(c.head, x, a.y, 28, k.C.gold, true)
        foreach (p in c.paras) {
            k.para(p[1], x, y, 800, p[0] * 24 + 12, 18)
            y += p[0] * 24 + 12
        }
    } else {
        k.text("Your neighbours", x, a.y, 28, k.C.gold, true)
        k.feed("prologue_notes", S.notes, x, y, 800 + 20, 524)
    }
    local by = a.y + 593
    if (k.button("Previous", x, by, 130, 36, S.page > 0)) S.page--
    if (k.button("Next", x + 144, by, 130, 36, S.page < n - 1)) S.page++
    if (k.button("Begin your reign", a.x + a.w - 190, by, 190, 36)) k.pending.append(function() { remove() })
}
local function show() {
    S.page = 0
    K().register({ id = "prologue", name = "1180", title = "The World in This Age", subtitle = "Summer 1180, and the century to come",
        order = 0, icon = "tab_victories", tip = "The world in 1180", draw = draw })
    K().open = "prologue"
}
// Without the panel kit the same text goes out as one of the game's own scrolls.
local function plain() {
    foreach (i in [CH.len() - 1, CH.len() - 2, 0]) {
        local body = ""
        foreach (p in CH[i].paras) body += (body == "" ? "" : "\n\n") + p[1]
        try { ::game.showHistoricEvent("historic_event", CH[i].head, body) } catch (e) { log("scroll failed: " + e) }
    }
}
::dlva_prologue <- function() { try { show(); return true } catch (e) { log("panel failed: " + e); return false } }

// Frames only run on the campaign map, so the book opens once the map is up.
try {
    ::dlvaUI.onFrame(function() {
        local r = getroottable()
        if ("dlvaAgeNote" in r) {
            S.notes = r.dlvaAgeNote
            r.$rawdelete("dlvaAgeNote")
            log("new campaign, " + S.notes.len() + " notes")
            if (!::dlva_prologue()) plain()
        } else if (K().open != "prologue") {
            foreach (t in K().tabs) if (t.id == "prologue") { remove(); break }      // closed with Close, or another screen was opened
        }
    })
    log("ready")
} catch (e) {
    log("no panel kit: " + e)
    try { ::events.on("campaignTick", function(...) { local r = getroottable(); if ("dlvaAgeNote" in r) { r.$rawdelete("dlvaAgeNote"); plain() } }) } catch (x) { log("no events: " + x) }
}
