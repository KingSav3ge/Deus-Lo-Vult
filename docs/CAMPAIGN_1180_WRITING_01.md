# Summer 1180: campaign writing, first batch

Player-facing prose is below. Source notes follow each description or chronicle. The six decision cards are authored gameplay drafts; their handlers are not activated. Family trees, faction selection, names and personalities remain with their owners.

## Source authoring admission

The opening, twelve description bodies, three historical chronicles and six choice drafts are implemented as source authoring records. The builder includes the opening/drafts and chronicle timeline in the generated1180 review bundle. This source increment leaves active `data/text/campaign_descriptions.txt` and `CURRENT-BUILD.json` unchanged.

Generate a separate UTF-16 description candidate with `python -B tools/render_campaign_description_bodies.py --input data/text/campaign_descriptions.txt --packet campaigns/writing/1180-first-batch.json --output C:/Review/new-campaign_descriptions.txt`. The output must be new. The renderer replaces only existing description keys, preserves newer faction-title values and every unrelated byte, and never installs the result. Native text-manifest/cache admission and display testing remain separate gates. Major/minor classification and native selector enforcement remain pending their owning workstream.

## Campaign opening

### A World of Contested Rights

Summer, 1180. Messengers carry demands between courts, merchants bargain for passage, and frontier garrisons watch the roads. A ruler's seal can lay claim to distant lands; making that claim obeyed is another matter.

Across the world, power rests upon different foundations. A royal household, a council of citizens, a religious establishment or an alliance of local lords may command the men and revenues on which a campaign depends. Old agreements offer protection, but they also bind their heirs. Victory can enlarge a realm faster than its ruler can secure it.

Begin with the country entrusted to you. Decide which borders must be defended, which neighbours can be approached, and which ambitions your treasury can sustain. A threatened town may need soldiers more urgently than a distant claim needs a champion. An agreement honoured today may preserve the strength needed for tomorrow's war.

The chronicles have their own account of the years ahead. Your campaign will be written through the choices you make.

## Faction descriptions

### England - Kingdom of England

Henry II rules a crown whose interests reach far beyond England. His authority crosses the Channel, but the lands gathered under his house retain their own rights and obligations. The same ruler must protect English revenues, answer continental challenges and keep powerful dependants committed to his government.

The kingdom's sheriffs and royal justice give the crown valuable instruments of rule. They cannot make every demand welcome, nor can an army be everywhere at once. Distance turns a local dispute into a test of the king's attention.

Keep your crossings secure and your resources available for the frontier that matters most. Continental ambition and the defence of England must support one another. A realm held together by one ruler will endure only if its separate interests can be made to work together.

Historical background: [Henry II, Royal Household](https://www.royal.uk/henry-ii). Strategic guidance is authored campaign copy.

### France - Kingdom of France

The French crown enters the summer of 1180 with Louis VII still living and Philip Augustus already crowned alongside him. A new generation is taking its place at court, while the great princes continue to pursue interests of their own. Royal dignity reaches farther than direct royal government.

Your strongest rivals are not always outsiders. Men who acknowledge the crown may command lands and resources beyond its immediate reach, and a marriage, agreement or dispute can change the balance without a battle.

Strengthen the lands you govern, protect your freedom to negotiate and choose your confrontations carefully. A lasting increase in royal authority will come from securing what you gain, as well as deciding when to press a claim. The crown must become a power that its neighbours and dependants cannot afford to disregard.

Historical background: [Bjorn Weiler, coronation of Philip Augustus, Historical Research (2024)](https://academic.oup.com/histres/article/97/275/1/7334468). Strategic guidance is authored campaign copy.

### Holy Roman Empire

Frederick Barbarossa's imperial authority is being tested through the struggle with Henry the Lion. Judgments and grants can redistribute rights, yet their enforcement depends upon princes, bishops and the men prepared to uphold them. The Empire is a political order to be managed, not a single estate at the emperor's disposal.

Every powerful supporter has interests that may survive the dispute which brought him to your side. Consider what a concession secures and what it may cost a later campaign.

Protect the strength of the imperial command while keeping its alliances useful. A victorious army can compel obedience for a season; an enduring settlement must also give the Empire's important powers a reason to sustain it.

Historical background: [Deutschlandmuseum: downfall of Henry the Lion](https://www.deutschlandmuseum.de/en/history/calendar/1180-09-16-the-downfall-of-henry-the-lion/). Strategic guidance is authored campaign copy.

### Byzantine Empire

Manuel Komnenos still occupies the imperial throne. His long reign has made the court an important force in the affairs of its neighbours, but influence beyond the frontier cannot replace security within it. The authority of Constantinople must be supported by the provinces and the resources they provide.

The imperial government faces several directions at once. A commitment which strengthens one frontier may leave less freedom elsewhere, while diplomacy can create obligations as readily as opportunities.

Preserve a force capable of answering the danger you cannot negotiate away. Keep the routes between your strongholds open and avoid spending the Empire's strength on promises it cannot maintain. The purpose of imperial ambition is to sustain the realm, not to leave its heart exposed.

Historical background: [De Imperatoribus Romanis, Imperial Index](https://roman-emperors.sites.luc.edu/impindex.htm). Strategic guidance is authored campaign copy.

### Sicily - Kingdom of Sicily

William II's kingdom joins Sicily to the southern Italian mainland. Its position gives the royal court a place in the affairs of both the peninsula and the wider Mediterranean. Seas that carry opportunity also separate the places the crown must defend.

The kingdom's different communities and traditions are part of its government, not evidence that every local interest has disappeared. Royal authority must be made effective across the straits and along the routes which connect the realm.

Secure your home waters before committing yourself too deeply abroad. A profitable expedition can become an expensive obligation if its supply and return are neglected. Sicily's position allows its ruler to influence distant events, but the strength to do so begins with a kingdom that remains secure behind the fleet.

Historical background: [Francesco Panarelli, William II of Sicily, DBI (2003)](https://www.treccani.it/enciclopedia/guglielmo-ii-d-altavilla-re-di-sicilia_(Dizionario-Biografico)/). Strategic guidance is authored campaign copy.

### Ayyubids

Saladin's Ayyubid government has replaced the Fatimid caliphate in Egypt. The new dynasty must turn possession into durable authority while pursuing its wider ambitions. The Nile country is a foundation of power, but its resources must be gathered, protected and directed.

Relations with neighbouring Muslim powers matter alongside the contest with the Frankish states. Common faith does not remove separate interests, and a reputation gained in war must still be supported by effective government.

Keep your principal routes and centres secure. Decide which agreements make a campaign possible and which commitments would divide your strength. Expansion will be useful only if the resources behind it can sustain the army and the government which follows. No distant victory can replace a secure base in Egypt.

Historical background: [The Art of the Ayyubid Period, Metropolitan Museum](https://www.metmuseum.org/essays/the-art-of-the-ayyubid-period-ca-1171-1260). Strategic guidance is authored campaign copy.

### Venice - Republic of Venice

Venice has recently served as the meeting place for peace between emperor and pope. The city's value as a mediator belongs beside its maritime interests: access, reputation and useful agreements can matter as much as possession of another shore.

The lagoon protects the city's heart, but the business that sustains it depends upon routes beyond that shelter. Ships must return, ports must remain accessible and rival powers must have reasons to honour their arrangements.

Protect the connections that make your position valuable. Choose overseas commitments for what they contribute to the republic, rather than the prestige of a distant banner. A limited agreement may secure what a costly conquest cannot, while a neglected passage can weaken even a city whose walls remain unthreatened.

Historical background: [Venice civic museums, emperor and pope settlement](https://palazzoducale.visitmuve.it/en/layout-and-collections/picture-gallery/chamber-of-the-quarantia-criminale/). Strategic guidance is authored campaign copy.

### Scotland - Kingdom of Scotland

William the Lion remains King of Scots, but his capture in 1174 and the settlement at Falaise have imposed serious obligations to Henry II. Those obligations constrain the crown without making the kingdom's government disappear. The recovery of freedom to act will require judgment as well as strength.

Royal burghs, sheriffs and the institutions of the Church offer foundations on which to build. Authority must reach beyond the court if the kingdom is to withstand pressure from outside it.

Consolidate the resources that answer to your crown, and do not mistake every opportunity to fight for an opportunity to prevail. A secure kingdom can wait for a useful change in circumstances. An exhausted one may find that even a favourable agreement comes at another ruler's price.

Historical background: [William I, Royal Household](https://www.royal.uk/william-i-r-1165-1214). Strategic guidance is authored campaign copy.

### Castile - Kingdom of Castile

Alfonso VIII rules Castile, one kingdom among several competing powers in Iberia. The crown's ambitions must be pursued beside the rights of its towns and lords, and with an eye to neighbours who have their own reasons to bargain or fight. A claim to leadership is not the same as command of the peninsula.

Frontier warfare offers opportunities, but each gain creates another place to defend. A town secured and a route kept open may contribute more to the next campaign than a raid which cannot be followed by lasting control.

Build a position your treasury and army can sustain. Seek agreements that leave your forces free for the struggle you choose, and secure new holdings before ambition draws the crown to another frontier.

Historical background: [Spanish Ministry of Culture, Alfonso VIII coin records](https://ceres.mcu.es/pages/ResultSearch?MuseumsRolSearch=9&MuseumsSearch=MAN&search=simple&simpleSearch=0&txtSimpleSearch=Alfonso+VIII+de+Castilla). Strategic guidance is authored campaign copy.

### Patrimonium Sancti Petri

Alexander III's papacy emerges from schism and conflict seeking to make a restored settlement endure. The council held at the Lateran in 1179 addressed the order of the Church; enforcing an agreement still requires cooperation from powers whose interests extend beyond it.

Rome's spiritual standing gives its government a voice in distant affairs. Its own position in Italy must also be protected through the practical work of negotiation, revenue and defence. Authority acknowledged in principle is not always assistance available when it is needed.

Preserve room to act between competing rulers. Support arrangements that strengthen your security without making the papacy dependent upon a single protector. The authority of the office will be most useful when the government around it can sustain its demands.

Historical background: [Third Lateran Council, 1179, translated text and introduction](https://www.papalencyclicals.net/councils/ecum11.htm). Strategic guidance is authored campaign copy.

### Flanders - County of Flanders

Philip of Alsace governs a county whose court stands among the important powers of the north. Flanders has interests of its own within a wider network of princely and royal relationships. Association with a greater crown does not make every local right or decision that crown's possession.

Your position invites both cooperation and pressure. Neighbours may seek the county's support, access or submission, and an agreement which appears useful at court must still serve the security of the lands behind it.

Guard the routes on which your towns depend and keep your freedom to negotiate. Make your support valuable without committing it too cheaply. The county's influence will endure if its government can defend its own interests while choosing which wider ambitions to assist.

Historical background: [Court and City Culture in the Low Countries, chapter 1](https://resolve.cambridge.org/core/services/aop-cambridge-core/content/view/8E01F97473BD2263C0D803CE1A0188B5/9780511553967c1_p11-29_CBO.pdf/court_and_city_culture_in_the_low_countries_from_1100_to_1530.pdf). Strategic guidance is authored campaign copy.

### Rum

The Seljuk sultanate of Rum is one of several powers contesting Anatolia. Its court draws upon Persian and Islamic traditions in a country with deep Byzantine and Armenian inheritances. Authority must be made effective among communities and neighbouring rulers whose interests cannot be reduced to a single frontier.

War can open a route, but continued government depends upon the places along it. A campaign which reaches farther than its support may leave an opportunity for a rival closer to home.

Secure the connections between your strongholds and choose where your strength can be used decisively. Diplomacy, protection and the careful use of force can make a claim durable. The sultanate's future will depend on what it can govern as well as what it can defeat.

Historical background: [The Art of the Seljuq Period in Anatolia, Metropolitan Museum](https://www.metmuseum.org/essays/the-art-of-the-seljuq-period-in-anatolia-1081-1307). Strategic guidance is authored campaign copy.

## Historical chronicle notices

### Chronicle: Charters and Swords

In April 1180 an imperial charter recorded judgment against Henry the Lion and a redistribution of ducal rights. The written settlement declared who should hold authority. Making that settlement effective remained a question of support, resistance and force.

Authoring date: 1180-04-13 to 1180-04-13 (day). This is historical context, without forced native events.

Sources: [The Gelnhausen Charter, 13 April 1180; Henderson translation (1896)](https://avalon.law.yale.edu/medieval/gelnhaus.asp).

### Chronicle: The French Crown

Louis VII died in September 1180, leaving Philip Augustus as sole king after their period of co-kingship. A change at the head of the court renewed the importance of agreements, princely support and royal authority. The next reign began with relationships to maintain as well as ambitions to pursue.

Authoring date: 1180-09-01 to 1180-09-30 (month). This is historical context, without forced native events.

Sources: [Louis VII of France, chronology reference](https://en.wikipedia.org/wiki/Louis_VII_of_France).

### Chronicle: A New Court at Constantinople

Manuel Komnenos died on 24 September 1180. His young successor, Alexios II, inherited an empire whose government would now depend upon a regency. Authority at court and the loyalty of those who served it became immediate concerns. The Empire's commitments remained, but a different court would have to meet them.

Authoring date: 1180-09-24 to 1180-09-24 (day). This is historical context, without forced native events.

Sources: [Bernard Hamilton, The Leper King and His Heirs, chapter 8](https://www.cambridge.org/core/books/leper-king-and-his-heirs/prince-reynalds-initiative/7E0717BA0DEE1F9D061000E95B37AD8B).

## Choice-based event drafts

### The First Council

Petitions and reports have reached the court from across your lands. Each asks for men, money or a promise of protection. Your advisers cannot pursue every demand at once. Which task should receive your attention first?

- Secure the frontiers.
- Protect commerce and communications.
- Attend to government at home.

Authoring condition: First eligible faction council after campaign opening. No numerical effects or native hook are activated.

### The Price of Service

Those expected to sustain your next campaign have sent their answer. They ask how long service will last, who will meet its cost and which lands will be left protected. The army's muster is becoming a negotiation before it becomes a march.

- Seek a limited commitment.
- Offer support for a longer campaign.
- Delay the expedition.

Authoring condition: A planned campaign creates a supported service or supply dispute; no automatic levy or army spawn. No numerical effects or native hook are activated.

### Merchants Seek Safe Passage

Merchants using an important route have asked for your protection. They report delays, uncertain passage and costs which their agreements were supposed to prevent. A dependable route would serve their business and the country around it; restoring it will require attention that might otherwise go to war.

- Prioritise protection along the route.
- Seek an agreement with the neighbouring authority.
- Leave the petition for now.

Authoring condition: A real represented trade route faces a supported disruption; route and parties must be bound before activation. No numerical effects or native hook are activated.

### Custom and the Ruler's Writ

A local authority has challenged a demand made in your name, citing an older custom and a promise it says your government must honour. Your officials insist that accepting the objection will weaken their position. Both sides are waiting for an answer.

- Hear the custom before deciding.
- Seek a negotiated settlement.
- Uphold the demand, subject to its lawful basis.

Authoring condition: A sourced or explicitly designed local-rights dispute; no region owner changes from a title or adjacency. No numerical effects or native hook are activated.

### After the Banners Depart

The field army has moved on, but local officers still ask who will protect the roads, repair the defences and answer the next alarm. The expense of holding the country is less spectacular than winning it, and more difficult to avoid.

- Review the local garrison.
- Restore the most important communications.
- Conserve resources and accept the risk.

Authoring condition: A verified withdrawal or end of local fighting; no invented battle result or automatic settlement transfer. No numerical effects or native hook are activated.

### The Work of a New Reign

A change at the head of government has brought old promises back before the court. Some ask for confirmation of their rights; others hope that a new ruler will hear a petition refused by the last. The first answers will shape expectations of the reign.

- Confirm the agreements you can sustain.
- Hear the leading petitions before committing.
- Review the government inherited from your predecessor.

Authoring condition: Consume an actual succession outcome supplied by the family-tree/leadership owner. This card creates no death, heir, marriage or ruler. No numerical effects or native hook are activated.

## Source and implementation limits

The French transition deliberately uses month precision. Its provisional tertiary chronology is labelled in the source ledger; the co-kingship description uses the existing research packet. The Byzantine transition uses an indexed academic date reference, not a claimed full chapter read. Several attempted full-page accesses were unavailable and were not promoted into full-text evidence.

The prepared localization candidate changes only twelve existing description bodies; it is not an active native source replacement. Faction title keys, identities, personalities, family data, geography and holdings are preserved. UTF-16LE BOM/header and literal newline escapes are retained. Compiled localization cache generation and native display remain integrator verification gates. The inspected legacy strings converter decodes bins using Python 2 syntax; it was not run or represented as a qualified text-to-bin compiler.

The opening and draft decisions are included in the 1180 authoring scenario. The three chronicle records join the existing catalogue and are included in the review bundle. All adapters remain null and effects empty; native event activation is a separate integration step.

## Minor faction selection policy

Minor factions remain campaign-world actors and are excluded from both playable and unlockable selection lists. Selection introductions are for owner-classified major factions; minor reference entries use the third-person opening paragraph. The faction team supplies those classifications. This writing batch neither decides which identities are minor nor emits a native selector list. Player choice cards target the current player, not a minor AI interface.
