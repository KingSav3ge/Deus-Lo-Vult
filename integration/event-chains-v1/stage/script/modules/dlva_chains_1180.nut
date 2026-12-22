// ============================================================================
// DLVA event pack 1180-1250 - branching events for regions the other event scripts
// touch least: Norway, Georgia, the Rus, Iberia, the Sahel and Ethiopia.
// Data only: it adds chains to dlva_chains.nut (::dlvaChains), which runs them.
// Each chain starts only for the listed realms, in its years, once per realm.
// Log: "[CHAINS]" (from dlva_chains).
// ============================================================================
local PACK = {
    norway_croziers = {
        start = { from = 1180, to = 1202, chance = 25, factions = ["norway"], minTowns = 1, player = false },
        first = "bishops",
        stages = {
            bishops = { title = "The crozier against the crown", ai = 60,
                text = "The archbishop of Nidaros says the crown of {realm} is the Church's to give, and has gone into exile to say it louder. The bishops ask {ruler} to submit.\n\nAccept: defy them. The lords who fought for the crown are pleased; the Church is not.\nDecline: submit, and pay the Church 800 florins.",
                yes = { loyal = 1, piety = -2, news = "The crown of {realm} defied its bishops.", next = [[50, "croziers_rise"]], wait = 6 },
                no = { gold = -800, piety = 1, loyal = -1, news = "The crown of {realm} submitted to its bishops." } },
            croziers_rise = { title = "The Crozier party takes up arms", ai = 50,
                text = "Exiled bishops and disinherited lords have raised a party against the crown in the east of {realm}, and they hold the roads to {capital}.\n\nAccept: march against them at once, for 600 florins.\nDecline: wait for them to quarrel among themselves.",
                yes = { gold = -600, calm = 2, loyal = 1, news = "The crown of {realm} broke the Crozier party." },
                no = { calm = -3, news = "The Crozier party troubles {realm}.", next = [[50, "bishops_return"]], wait = 8 } },
            bishops_return = { title = "The bishops come home", ai = 70,
                text = "The bishops offer peace: they will crown the king's heir if the crown leaves the Church its lands.\n\nAccept: make peace with the Church.\nDecline: refuse.",
                yes = { piety = 2, calm = 2, news = "The crown and the bishops of {realm} made peace." },
                no = { calm = -1, piety = -1 } }
        }
    },
    georgia_consort = {
        start = { from = 1184, to = 1213, chance = 30, factions = ["georgia"], minTowns = 1, player = false },
        first = "consort",
        stages = {
            consort = { title = "The council chooses a consort", ai = 60,
                text = "The great lords of {realm} say the crown needs a consort to lead its armies, and they offer an exiled prince of the Rus, brave in war and rough at court.\n\nAccept: take the prince they offer.\nDecline: refuse him. The lords will remember it.",
                yes = { loyal = 1, news = "The crown of {realm} took a consort chosen by its council.", next = [[70, "consort_drinks"]], wait = 8 },
                no = { loyal = -1, calm = -1, news = "The crown of {realm} refused the council's consort." } },
            consort_drinks = { title = "The consort disgraces the court", ai = 60,
                text = "The consort drinks, quarrels with the lords and shames the court. The clergy ask that the marriage be ended.\n\nAccept: end the marriage and send him away.\nDecline: keep him.",
                yes = { piety = 1, news = "The consort of {realm} was sent into exile.", next = [[60, "consort_returns"]], wait = 6 },
                no = { piety = -1, loyal = -1 } },
            consort_returns = { title = "The exile returns with an army", ai = 70,
                text = "The exiled consort has come back over the mountains with Kipchak and Byzantine help, and some lords have joined him.\n\nAccept: meet him in the field, for 700 florins.\nDecline: offer him a pension to leave.",
                yes = { gold = -700, loyal = 1, calm = 1, news = "The crown of {realm} defeated its returning exile." },
                no = { gold = -400, loyal = -1, news = "The crown of {realm} paid its exile to go." } }
        }
    },
    rus_golden_table = {
        start = { from = 1180, to = 1240, chance = 8, factions = ["kyiv", "vladimir", "chernihiv", "smolensk", "halych", "volhynia", "novgorod", "pereyaslavl"], minTowns = 1, player = false },
        first = "table",
        stages = {
            table = { title = "The golden table of Kyiv", ai = 50,
                text = "The princes quarrel again over the throne of Kyiv. Your kin urge {ruler} to press the claim of your house.\n\nAccept: press the claim, with gifts to the Kyivan boyars of 500 florins.\nDecline: stay out of it.",
                yes = { gold = -500, loyal = 1, news = "{realm} pressed its house's claim to Kyiv.", next = [[50, "table_won"], [50, "table_sack"]], wait = 4 },
                no = { loyal = -1 } },
            table_won = { title = "Your kinsman sits in Kyiv", ai = 80,
                text = "Your kinsman has been seated in Kyiv. The boyars expect him to rule with them, not over them.\n\nAccept: let him rule with the boyars.\nDecline: rule through your own men.",
                yes = { gold = 600, calm = 1, news = "A prince of {realm} sat on the golden table of Kyiv." },
                no = { gold = 1000, calm = -2, news = "A prince of {realm} ruled Kyiv through his own men." } },
            table_sack = { title = "Kyiv is sacked", ai = 30,
                text = "A rival prince and his Cuman allies have taken Kyiv and sacked it, churches and all. Your men came away with plunder.\n\nAccept: keep the plunder, 800 florins.\nDecline: return it to the churches.",
                yes = { gold = 800, piety = -2, news = "{realm} kept plunder from the sack of Kyiv." },
                no = { piety = 2, calm = 1, news = "{realm} returned the plunder of Kyiv to its churches." } }
        }
    },
    iberia_crusade = {
        start = { from = 1195, to = 1230, chance = 20, factions = ["castile", "leon", "aragon", "navarre", "portugal"], minTowns = 1, player = false },
        first = "call",
        stages = {
            call = { title = "A crusade in Spain", ai = 70,
                text = "The Pope has proclaimed a crusade against the Almohads. Knights gather at Toledo, and the kings of Spain are asked to ride together.\n\nAccept: send your knights, at a cost of 800 florins.\nDecline: keep them at home.",
                yes = { gold = -800, piety = 2, news = "{realm} sent its knights to the crusade in Spain.", next = [[60, "victory"], [40, "costly"]], wait = 2 },
                no = { piety = -1, news = "{realm} kept its knights from the crusade in Spain." } },
            victory = { title = "Victory in the passes", ai = 90,
                text = "The crusading host broke the Almohad army in the passes of the Sierra Morena. Your knights came back with spoil and glory.\n\nAccept: share the spoil with your lords.\nDecline: keep it for the treasury.",
                yes = { gold = 700, loyal = 2, news = "Knights of {realm} shared in a great victory over the Almohads." },
                no = { gold = 1500, loyal = -1, news = "Knights of {realm} shared in a great victory over the Almohads." } },
            costly = { title = "A costly campaign", ai = 60,
                text = "The host quarrelled and turned back before the passes, and many of your knights died of fever.\n\nAccept: pay the families of the dead, 400 florins.\nDecline: pay nothing.",
                yes = { gold = -400, loyal = 1 },
                no = { loyal = -2, calm = -1 } }
        }
    },
    sahel_hunter_prince = {
        start = { from = 1225, to = 1250, chance = 25, factions = ["manden"], minTowns = 1, player = false },
        first = "exile",
        stages = {
            exile = { title = "The exiled prince", ai = 80,
                text = "An exiled son of the old royal line, lame in childhood and now a hunter and a warrior, offers to lead the clans of {realm} against the Soso king.\n\nAccept: call the clans together under him, for 400 florins.\nDecline: keep the peace with Soso.",
                yes = { gold = -400, loyal = 1, news = "The clans of {realm} gathered under an exiled prince.", next = [[60, "kirina"], [40, "setback"]], wait = 4 },
                no = { loyal = -1, calm = -1 } },
            kirina = { title = "The battle of the plain", ai = 90,
                text = "The clans met the Soso host on the plain and broke it. The sorcerer-king has fled into the hills.\n\nAccept: proclaim a new charter for the clans.\nDecline: rule as conquerors.",
                yes = { calm = 2, loyal = 2, gold = 600, news = "{realm} broke the Soso host and proclaimed a charter for the clans." },
                no = { gold = 1200, calm = -2, news = "{realm} broke the Soso host." } },
            setback = { title = "The first battle is lost", ai = 70,
                text = "The Soso cavalry scattered the clans at the first meeting. The prince asks for more men and another year.\n\nAccept: give him both, for 500 florins.\nDecline: send the clans home.",
                yes = { gold = -500, next = [[70, "kirina"]], wait = 4 },
                no = { loyal = -1 } }
        }
    },
    zagwe_new_jerusalem = {
        start = { from = 1181, to = 1230, chance = 20, factions = ["zagwe"], minTowns = 1, player = false },
        first = "rock",
        stages = {
            rock = { title = "A new Jerusalem in the rock", ai = 80,
                text = "Since the Holy City fell to the Muslims, pilgrims from {realm} cannot reach it. {ruler} dreams of a new Jerusalem: churches cut whole from the living rock.\n\nAccept: begin the work, for 1000 florins.\nDecline: the treasury cannot bear it.",
                yes = { gold = -1000, piety = 2, calm = 2, news = "{realm} began to cut churches from the rock.", next = [[60, "pilgrims"]], wait = 8 },
                no = { piety = -1 } },
            pilgrims = { title = "The pilgrims come", ai = 90,
                text = "The rock churches stand finished, and pilgrims come from every corner of the realm to walk the new Jerusalem.\n\nAccept: build hostels for them, for 300 florins.\nDecline: let the pilgrims fend for themselves.",
                yes = { gold = -300, calm = 2, piety = 1, news = "Pilgrims crowd the rock churches of {realm}." },
                no = { gold = 200, calm = -1 } }
        }
    }
}
try {
    foreach (id, ch in PACK) ::dlvaChains.add(id, ch)
    println("[CHAINS] pack 1180 added " + PACK.len())
} catch (e) { println("[CHAINS] pack 1180: dlva_chains not loaded: " + e) }
