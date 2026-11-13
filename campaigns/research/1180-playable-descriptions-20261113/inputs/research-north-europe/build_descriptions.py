import json
import re
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROWS = []

def source(id, url, title, scope, access='relevant_text_read'):
    return dict(id=id, url=url, title=title, evidence_scope=scope, access=access)

def claim(text, ids, confidence='high'):
    return dict(claim=text, source_ids=ids.split(), confidence=confidence)

def add(actor_id, body, leadership, sources, claims, uncertainties=()):
    ROWS.append(dict(actor_id=actor_id, body=body.strip(), leadership_summary=leadership,
                     sources=sources, claims=claims, uncertainties=list(uncertainties),
                     status='AUTHORED_1180_RESEARCH_READY_WITH_STATED_CAVEATS'))

add('denmark', '''Valdemar I rules Denmark in summer 1180, with his son Knud already crowned alongside him in 1170. The settlement that followed the civil wars has given the royal house greater continuity, while Archbishop Absalon joins ecclesiastical authority to the king's cause. Yet the crown still depends upon the cooperation of powerful families and provincial communities.

Campaigns against the Wends, including the conquest of Rügen in 1169, have carried Danish power across the Baltic. Ships make the sea a road between the kingdom's scattered shores and its southern interests. The same ventures demand men and cooperation from magnates whose willingness to serve cannot be assumed. Relations with the emperor and the Church also require careful judgment.

Denmark's opportunity lies in making victories endure. A secure succession, dependable provincial loyalties and influence along the Baltic shores can reinforce one another. The king must turn the prestige of successful expeditions into a lasting political settlement, while ensuring that ambitions overseas do not loosen the bonds holding his own kingdom together.''',
'Valdemar I is senior king; Knud has held junior royal status since 1170; Absalon is archbishop of Lund.',
[source('NE-DK1','https://danmarkshistorien.lex.dk/Valdemar_den_Store,_1131-1182','Erik Ulsig, Danmarkshistorien / Lex: Valdemar den Store','1157 settlement; Rügen in 1169; Knud crowned in 1170; Absalon and magnate cooperation.'),
 source('NE-DK2','https://danmarkshistorien.lex.dk/Blypladen_fra_Valdemar_den_Stores_grav_1183_og_senere','Danmarkshistorien / Lex: lead plate from Valdemar\'s grave','Edited primary inscription and introduction; posthumous testimony to civil-war settlement and Rügen.')],
[claim('Valdemar rules; Knud was crowned in 1170.','NE-DK1'), claim('Rügen was conquered in 1169 and provincial magnates remained politically important.','NE-DK1 NE-DK2'), claim('Consolidating succession and provincial cooperation is an authored strategic inference.','NE-DK1','interpretive')],
['No exact phase of the Scania disturbances is assigned to the unspecified summer opening. The 1183 grave inscription is retrospective evidence.'])

add('portugal', '''Afonso Henriques remains king of Portugal in summer 1180. Pope Alexander III's recognition of his royal dignity in 1179 has strengthened the kingdom's standing, but recognition alone cannot secure its frontiers. His son Sancho already undertakes important military and governmental responsibilities beside him, joining the experience of the founding ruler to an increasingly active heir.

Portugal faces the Almohad power to the south and the competing ambitions of León along its inland approaches. Frontier strongholds and the communities sustaining them matter as much as the success of any single expedition. Churches, military orders and settlers help make possession durable, while the king must preserve their cooperation without surrendering the direction of the realm.

The Portuguese task is to give permanence to hard-won independence. Careful diplomacy can protect room for expansion, but each advance must be supported by inhabitants, defended roads and reliable local authority. A kingdom rooted securely in its towns and countryside can withstand reverses and leave the royal house stronger than a succession of distant raids could do.''',
'Afonso Henriques is reigning king; Sancho is an active associated heir, without assuming a settled legal definition of co-regency.',
[source('NE-PT1','https://www.amap.pt/p/hist-afonso-henriques-dux-que-se-fez-rei-2','Arquivo Municipal Alfredo Pimenta: Afonso Henriques, o Dux que se fez Rei','Archival exhibit identifies Manifestis probatum, 23 May 1179, and its recognition of Portuguese kingship.'),
 source('NE-PT2','https://arquivomunicipal3.cm-lisboa.pt/X-arqWEB/Result.aspx?id=12022&type=Autoridade','Arquivo Municipal de Lisboa: Sancho I authority record','Afonso remains king to 1185; Sancho\'s growing governmental and military responsibilities and 1174 marriage.'),
 source('NE-PT3','https://www.academia.edu/100541078/The_neglected_reconquest_Portugal_as_a_European_frontier_1064_1250_','Stephen Lay, The Neglected Reconquest: Portugal as a European Frontier','Academic monograph relevant passages: Sancho commands operations from 1178; cautions against treating delegated authority as proven independent co-regency; frontier settlement.','indexed_relevant_passages_read')],
[claim('Afonso remains king; papal recognition dates to 1179.','NE-PT1 NE-PT2'), claim('Sancho held active responsibilities, but the legal character of co-rule is uncertain.','NE-PT2 NE-PT3'), claim('Settlement and balancing León with the Almohads inform the authored outlook.','NE-PT3','interpretive')],
['Lisbon authority record calls the arrangement co-regency from 1169; Lay cautions that actual division of sovereign power is not established. Prose uses responsibilities beside Afonso.'])

add('poland', '''The Polish principalities share the Piast inheritance but answer to several ducal courts in summer 1180. Casimir the Just holds Kraków after the displacement of his elder brother Mieszko, with his supremacy resting upon political support rather than an uncontested rule of succession. The senior duke's position does not erase the powers of his kinsmen in their own lands.

Churchmen, leading families and regional dukes all help determine whether a settlement will hold. The memory of common rule offers an argument for cooperation, while rival branches of the dynasty provide ready alternatives whenever authority becomes burdensome. Cultivated districts and established ecclesiastical centres give the principalities resources, but disputes over precedence can consume strength needed at their borders.

The first challenge is to make leadership acceptable beyond a single court. Privileges, marriages and negotiated obligations may bind allies more effectively than a demand for obedience unsupported by trust. A durable Polish settlement must reconcile the ambitions of the Piasts with the interests of the men who sustain them, turning shared inheritance into common purpose without assuming unity already exists.''',
'Casimir II the Just holds Kraków and a contested senior position; multiple Piast dukes govern separate principalities.',
[source('NE-PL1','https://zpe.gov.pl/watek/LP1BwiJacP/0/a/testament-boleslawa-krzywoustego-i-jego-skutki/D6lISy78F','Polish Ministry of Education ZPE: Rozbicie dzielnicowe w Polsce','Partition after 1138; separate Piast duchies; Casimir at Kraków in 1177–1194; magnate and Church support.'),
 source('NE-PL2','https://zpe.gov.pl/a/demokracja-szlachecka/D1G77MEZ3','Polish Ministry of Education ZPE: Demokracja szlachecka, privilege chronology','Dates Casimir\'s Łęczyca ecclesiastical concessions to 1180, without a securely resolved opening-day phase.')],
[claim('Poland is divided among Piast principalities; Casimir holds Kraków in 1180.','NE-PL1'), claim('Clerical and magnate support matters to ducal supremacy.','NE-PL1 NE-PL2'), claim('Negotiated leadership and dynastic reconciliation form the authored outlook.','NE-PL1','interpretive')],
['ZPE text internally mentions Mieszko\'s expulsion in 1176 while its reign chronology says Casimir 1177–1194. Body omits the transition year. Łęczyca 1180 is not presented as completed before an unspecified summer day.'])

add('hungary', '''Béla III holds the Hungarian crown in summer 1180, having succeeded his brother in 1172. Raised for years at the court of Manuel I, he brings unusually close knowledge of Byzantine government to his own kingship. The emperor is still alive, and the good relations maintained since Béla's return remain part of the kingdom's political setting.

The Árpád monarchy commands a substantial realm in the Carpathian Basin, joined to Croatia under the same king. Royal authority draws upon landed resources and the service of leading men, while dynastic connections link the court to neighbours on several sides. Along the southern approaches, however, earlier Byzantine victories still shape the balance of power. Ambition must reckon with obligations as well as opportunity.

Hungary's immediate advantage is the ability to negotiate between political worlds whose customs its ruler understands. Béla can strengthen his position by cultivating dependable servants and preserving the crown's resources, while judging when friendship abroad best serves authority at home. Southern expansion requires a favourable moment; the strength to choose that moment must first be secured.''',
'Béla III reigns from 1172; Manuel I remains alive in summer 1180. Post-Manuel territorial recoveries are excluded.',
[source('NE-HU1','https://www.enciklopedija.hr/clanak/bela-iii-arpadovic','Hrvatska enciklopedija: Bela III Arpadović','Accession 1172, Byzantine upbringing and good relations until Manuel\'s death; southern recoveries explicitly follow that death.'),
 source('NE-HU2','https://mnm.hu/en/en/collection/department-archaeology/arpadian-period-collection','Hungarian National Museum: Árpádian Period Collection','Institutional archaeological context and Béla III\'s reign 1172–1196.'),
 source('NE-HU3','https://www.mdpi.com/2313-5778/6/4/93','Klára Berzeviczy and Gyula Pályi, King Béla III of the Árpád Dynasty and Byzantium','Academic study used narrowly for Byzantine education and Manuel\'s death on 24 September 1180; unrelated genealogical errors excluded.')],
[claim('Béla became king in 1172 and had been educated at Manuel\'s court.','NE-HU1 NE-HU2'), claim('Southern recovery followed Manuel\'s death and is not opening possession evidence.','NE-HU1 NE-HU3'), claim('Using diplomatic experience while preserving royal resources is an authored outlook.','NE-HU1','interpretive')],
['No precise Dalmatian, Bosnian or Syrmian holding is assigned. NE-HU3 contains errors in ancillary genealogy, including Géza II\'s death year, and is not accepted for those claims.'])

add('timurids', '''George III rules the Kingdom of Georgia in summer 1180, with his daughter Tamar already associated in royal authority. The defeat of a great aristocratic revolt in the preceding decade has allowed the king to reshape the highest offices and secure her place in the succession. The monarchy's apparent strength therefore carries a recent memory of dangerous division at court.

Georgia stands within the political and cultural world of the Caucasus, where royal ambition depends upon the service of powerful regional families. George's victory has opened opportunities for trusted supporters, but offices and rewards must still hold together men with interests of their own. The relationship between the reigning king and his designated successor gives continuity a public form without removing the need for consent and loyalty.

The royal house must turn a recovered command of the court into lasting allegiance. Supporting capable servants, managing aristocratic expectations and protecting the succession can give Georgia freedom to act beyond its heartlands. Prestige won abroad will carry greater weight if the throne remains secure whenever its armies depart.''',
'George III is reigning king; Tamar holds associated royal status before 1180. This actor is Georgia despite the legacy actor_id timurids.',
[source('NE-GE1','https://geonumismatics.tsu.ge/en/catalogue/types?type=68','Tbilisi State University: Online English-Georgian Catalogue of Georgian Numismatics','Tamar co-rule from 1178; joint coin attribution and George\'s survival to 1184.','indexed_relevant_passages_read; direct_open_502'),
 source('NE-GE2','https://chronos.ihe.tsu.ge/index.php/journal/article/download/41/19','James Baillie, The Dating and Significance of the Orbeli Rebellion: A Reassessment','Academic reassessment of revolt chronology, appointments after royal victory and securing Tamar\'s succession.'),
 source('NE-GE3','https://geo.sourcestudies.ge/index.php/papers/article/view/136','Irakli Paghava, Who is Giorgi Acknowledged on the Coins of Tamar and Giorgi?','Academic numismatic article uses 1179 for Tamar\'s coronation; evidence of dating variation.','indexed_relevant_passage_read')],
[claim('George III and associated ruler Tamar are alive and royal in 1180.','NE-GE1 NE-GE3'), claim('Victory over aristocratic rebels enabled appointments and succession arrangements.','NE-GE2'), claim('Court cohesion and succession security inform the authored strategic outlook.','NE-GE2','interpretive')],
['Tamar\'s association is dated 1178 by TSU catalogue and 1179 in NE-GE3; prose gives no year. Conventional Orbeli revolt date 1177 is challenged by Baillie in favour of 1173–75, probably 1174; prose uses the preceding decade. No Timurid history belongs to this actor context.'])

add('ireland', '''Ireland in summer 1180 contains several Irish kingdoms alongside expanding Anglo-Norman lordships. Ruaidrí Ua Conchobair remains king of Connacht and a claimant to wider high-kingship, but his authority cannot be treated as command over the whole island. The settlement negotiated with Henry II at Windsor in 1175 has failed to restrain either colonial expansion or the independent policies of Irish rulers.

Royal families retain followers, territorial loyalties and experience in a politics of hostages and shifting alliances. These resources can sustain resistance, yet rivalries within and between dynasties make common action difficult. In the east, Hugh de Lacy's lordship of Meath and John de Courcy's invasion of Ulaid show that the newcomers can establish new centres of power beyond their first footholds.

The Irish kingdoms face the task of choosing where cooperation matters more than an old quarrel. A successful ruler must protect his own following while building agreements broad enough to contain further encroachment. Diplomacy with neighbouring kings, churchmen and settlers offers possibilities, but each bargain must rest on power that can actually uphold it.''',
'Plural Irish kingships; Ruaidrí Ua Conchobair is king of Connacht and high-kingship claimant, not a unitary island sovereign.',
[source('NE-IE1','https://www.dib.ie/biography/ua-conchobair-ruaidri-a8725','Ailbhe Mac Shamhráin, Dictionary of Irish Biography: Ruaidrí Ua Conchobair','Connacht kingship, limits of high-kingship, Windsor 1175 and breakdown by 1177; continuing 1180 diplomacy.'),
 source('NE-IE2','https://www.dib.ie/biography/lacy-hugh-de-i-a4630','David Beresford, Dictionary of Irish Biography: Hugh de Lacy','Meath lordship and political relationships; precise sequence of 1180 marriage/recall remains qualified.'),
 source('NE-IE3','https://www.dib.ie/biography/courcy-john-de-a2105','David Beresford, Dictionary of Irish Biography: John de Courcy','Ulaid invasion from 1177; does not establish comprehensive control of Ulster.')],
[claim('Ruaidrí\'s high-kingship did not amount to command of all Ireland; Windsor had broken down.','NE-IE1'), claim('De Lacy holds Meath and de Courcy invaded Ulaid in 1177.','NE-IE2 NE-IE3'), claim('Coalition building and enforceable bargains form the authored outlook.','NE-IE1','interpretive')],
['Ruaidrí\'s 1180 revolt and de Lacy\'s marriage/recall have unresolved intra-year phases and are not assigned to a particular summer day. No later death of Lorcán Ua Tuathail is backdated.'])

add('lit', '''In summer 1180 the Lithuanian lands are held together by neighbouring communities, leading families and the followings they can gather. Authority remains local, and no single crown gives their separate interests a common direction. Agreements between leaders must therefore create the cooperation that a central court might otherwise demand, leaving room for both shared action and determined independence.

Local autonomy gives these communities resilience: the loss of one leader need not place every neighbouring district under an enemy's command. The same independence limits the reach of any common undertaking. Contacts with neighbouring Baltic peoples and the lands of Rus' create both possibilities and rivalries, while established Christian powers beyond the Lithuanian lands present political worlds with different expectations of authority.

Their future depends upon making cooperation useful enough to endure. Shared defence, dependable agreements and leaders able to retain followers can give scattered strength a wider purpose. Any attempt to concentrate power must offer partners a reason to accept it, while preserving the local loyalties on which collective action would have to rest.''',
'Collective local leadership; no securely evidenced all-Lithuanian monarch in SUMMER1180.',
[source('NE-LT1','https://www.vle.lt/straipsnis/lietuvos-valstybe-iki-krevos-sutarties/','Edvardas Gudavičius, Visuotinė lietuvių enciklopedija: Lietuvos valstybė iki Krėvos sutarties','State formation is thirteenth century; late-twelfth/early-thirteenth-century confederation and 1219 princes do not supply a named ruler for 1180.'),
 source('NE-LT2','https://www.vle.lt/straipsnis/lietuvos-uzsienio-politika/','Visuotinė lietuvių enciklopedija: Lietuvos užsienio politika','First precisely dated Lithuanian diplomatic document is the 1219 treaty; guards against inventing an 1180 centralized foreign policy.','indexed_relevant_passage_read')],
[claim('No unitary Lithuanian monarchy or named all-Lithuanian ruler is established by these sources for 1180.','NE-LT1 NE-LT2','high_with_sparse_evidence'), claim('Local leadership and negotiated cooperation are a cautious reconstruction, not a documented 1180 constitutional map.','NE-LT1','qualified_reconstruction'), claim('The outlook about making cooperation durable is authored strategic inference.','NE-LT1','interpretive')],
['Evidence for exact 1180 leadership and internal boundaries is sparse. No Mindaugas, 1219 signatory, thirteenth-century grand duchy, or established Teutonic/Livonian state is backdated. Local institutions and diplomatic contacts are described without invented formal offices or treaties.'])

add('norway', '''Norway is divided by competing royal claims in summer 1180. Magnus Erlingsson retains the kingship supported by the Church and leading men of his party, while Sverre leads the Birkebeiner and asserts a rival right to rule. The death of Magnus's father Erling Skakke in battle in 1179 has removed the veteran who long directed his cause, without ending its resistance.

Both sides must turn military success into recognition across a kingdom whose coastal communities are linked by sea. Magnus possesses the prestige of an established, crowned monarchy; Sverre has shown that a determined challenger can survive and gather support. Regional loyalties and access to ships matter because a defeated following may withdraw, recover and appear elsewhere along the coast.

The struggle demands more than winning the next encounter. The claimant who can retain followers, secure dependable havens and persuade wavering communities to accept his authority may convert temporary advantage into a kingdom. Every settlement must address the rival basis of legitimacy, for force alone leaves another party ready to raise its banner.''',
'Magnus Erlingsson and Sverre\'s Birkebeiner claim coexist; neither an uncontested Magnus nor sole king Sverre is an adequate opening summary.',
[source('NE-NO1','https://snl.no/Magnus_5._Erlingsson','Knut Helle and Helge Salvesen, Store norske leksikon: Magnus V Erlingsson','Magnus reign 1161–1184; Church and magnate support; Erling\'s death in 1179; rival kingship.'),
 source('NE-NO2','https://snl.no/Sverre_-_norsk_konge','Store norske leksikon: Sverre Sigurdsson','Claimant from 1177 and sole rule only from 1184; disputed descent; Birkebeiner leadership and civil war.')],
[claim('Magnus and Sverre represent rival royal claims in 1180.','NE-NO1 NE-NO2'), claim('Erling died in 1179; Magnus retains Church and magnate support.','NE-NO1'), claim('Coastal mobility, recognition and sustained followings inform the authored outlook.','NE-NO1 NE-NO2','interpretive')],
['Sverre\'s claimed paternity is disputed and not certified. Sources vary between calling him king from 1177 and claimant until 1184; prose preserves the rival claim. No post-1180 exile, excommunication, Bagler phase or sole rule is imported.'])

add('aragon', '''Alfonso II, king of Aragon and count of Barcelona, governs a composite inheritance in summer 1180. The connection between his Aragonese and Catalan lands gives the crown several directions of interest, while his commitments north of the Pyrenees draw him into the affairs of Provence and Toulouse. His agreement with Castile at Cazola in 1179 has also revised expectations of future conquest in the peninsula.

The king can draw upon different regional resources and traditions, but must persuade distinct political communities to sustain his ambitions. A southern frontier, relations with Navarre and continuing Occitan rivalries compete for attention. Negotiations with maritime powers offer further possibilities, though a proposed expedition is no substitute for the ships, money and cooperation needed to undertake it.

The crown's challenge is to connect its opportunities without exhausting its supporters. Diplomacy can keep one frontier quiet while resources are directed elsewhere, and a convincing common purpose can make a varied inheritance stronger. Alfonso must decide which ambition deserves immediate effort and which can wait until his position is secure.''',
'Alfonso II is king of Aragon and count of Barcelona; Catalan sources number him Alfons I. No birth year or later successor is asserted.',
[source('NE-AR1','https://www.enciclopedia.cat/gran-enciclopedia-catalana/alfons-i-de-catalunya','Gran Enciclopèdia Catalana: Alfons I de Catalunya','Dated pre-1180 activity, Cazola 1179, Occitan commitments and maritime negotiations in 1178; Catalan/Aragonese numbering distinction.'),
 source('NE-AR2','https://www.enciclopedia.cat/historia.-politica-societat-i-cultura-dels-paisos-catalans/lestat-feudal','Enciclopèdia Catalana: L\'estat feudal','Cazola settlement concerned prospective conquest zones, not possession of the kingdom of Valencia.','indexed_relevant_passage_read')],
[claim('Alfonso\'s crown combines the Aragonese kingship and Barcelona inheritance.','NE-AR1'), claim('Cazola dates to 1179; Occitan and maritime initiatives precede the opening.','NE-AR1 NE-AR2'), claim('Balancing separate regional commitments forms the authored outlook.','NE-AR1','interpretive')],
['Existing admission contract preserves Alfonso\'s disputed birth year 1154/1157 and Peter\'s 1177/1178; neither is used. Future conquest zones are not represented as owned land. Later Mediterranean conquests are excluded.'])

add('wales', '''The Welsh principalities have several centres of authority in summer 1180. Rhys ap Gruffydd, the Lord Rhys, commands Deheubarth and has reached an accommodation with Henry II. In Gwynedd, the sons of Owain remain divided: Dafydd holds power in the east, while Rhodri has recovered the western position from which his brother had expelled him. No single ruler commands all Wales.

Rhys has combined recovery of territory with royal recognition, new fortifications and religious patronage. Dafydd's connection to Henry's family offers another route to security, yet also ties him to English politics. The princes must contend with one another as well as the interests of neighbouring marcher lords, and a marriage or royal favour can alter the balance as readily as a successful raid.

Welsh strength lies in preserving room for local rule while preventing rivalries from inviting outside intervention. A prudent prince must judge when to bargain, when to resist and which kinship ties can support a durable peace. The challenge is to make autonomy survive the ambitions of both neighbours and relatives.''',
'Rhys ap Gruffydd in Deheubarth; Dafydd and Rhodri ab Owain in divided Gwynedd; other Welsh lordships are not collapsed into their command.',
[source('NE-WA1','https://biography.wales/article/s-RHYS-APG-1132.html','Thomas Jones Pierce, Dictionary of Welsh Biography: Rhys ap Gruffydd','Rhys\'s Deheubarth rule, agreement and office under Henry, Cardigan patronage in 1176; later changes not backdated.'),
 source('NE-WA2','https://biography.wales/article/s-DAFY-ABO-1203.html','J. E. Lloyd, Dictionary of Welsh Biography: Dafydd ab Owain Gwynedd','Dafydd\'s 1174 marriage; division with Rhodri from 1175 and royal grants in 1177.'),
 source('NE-WA3','https://biography.wales/article/s-RHOD-ABO-1195.html','Thomas Jones Pierce, Dictionary of Welsh Biography: Rhodri ab Owain','Rhodri\'s western Gwynedd position; guards against treating Dafydd as ruler of undivided Gwynedd.')],
[claim('Wales is plural: Rhys rules Deheubarth; Dafydd and Rhodri divide Gwynedd.','NE-WA1 NE-WA2 NE-WA3'), claim('Accommodation and kinship with Henry shape the princes\' positions.','NE-WA1 NE-WA2'), claim('Preserving autonomy through selective cooperation forms the authored outlook.','NE-WA1 NE-WA2','interpretive')],
['The description names leading examples without claiming an exhaustive ruler roster or exact 1180 border map. Rhys is Lord Rhys; no later prince of all Wales is installed.'])

add('kingdom_of_leon', '''Fernando II rules León in summer 1180, maintaining the separate kingship established when Alfonso VII's inheritance was divided in 1157. His realm's interests reach from its northern churches and aristocratic families towards the contested southern frontier. Castile is governed by another king, and shared dynastic origins have not made the neighbouring crowns a single political authority.

Fernando has already demonstrated that frontier policy can require bargains across religious boundaries. His intervention against Portuguese ambitions at Badajoz brought cooperation with the Almohads, while his patronage of the emerging Order of Santiago served the defence and ambitions of his own realm. Bishops and other powerful supporters supply resources, influence and armed service, yet bring priorities the crown must take seriously.

León must preserve a path for its own advancement between neighbouring Christian kingdoms and the southern powers. Fortified positions, dependable supporters and carefully chosen agreements can protect that freedom. The king's task is to ensure that devotion, dynastic rivalry and frontier ambition serve a coherent policy instead of drawing the realm into incompatible commitments.''',
'Fernando II is reigning king of León; Alfonso IX is not yet king. León and Castile are separate crowns.',
[source('NE-LE1','https://medievalistas.es/wp-content/uploads/attachments/00158.pdf','Carlos de Ayala Martínez, Los obispos leoneses y las guerras santas de Fernando II','Academic article: reign 1157–1188, bishops, Badajoz 1169–70 and Santiago\'s mixed frontier purposes.'),
 source('NE-LE2','https://historia-hispanica.rah.es/biografias/16454-fernando-ii-de-leon','Real Academia de la Historia: Fernando II de León','Existing qualified admission-contract research: Fernando II reign 1157–1188; indexed border diplomacy. Full text not available.','indexed_relevant_passage_only; qualified_prior_contract_retained')],
[claim('Fernando II holds the separate Leonese kingship in 1180.','NE-LE1 NE-LE2'), claim('Badajoz cooperation with Almohads and early Santiago patronage had strategic as well as religious purposes.','NE-LE1'), claim('Preserving an independent frontier policy forms the authored outlook.','NE-LE1','interpretive')],
['Teresa Fernández de Traba\'s death is only secured to 1180 in the admission contract; she is not asserted alive or dead at the unspecified opening. No later Leonese-Castilian unification or Alfonso IX accession is backdated.'])

add('kingdom_of_navarre', '''Sancho VI the Wise rules Navarre in summer 1180. His long reign has sustained the dynasty restored after the separation from Aragon, but the kingdom remains pressed by larger neighbours. The agreement with Castile in 1179 has given a renewed basis for peace after years of conflict, while the Navarrese crown must continue to defend its distinct place among the Iberian monarchies.

Navarre's position joins Pyrenean approaches to the routes and settlements south of the mountains. Such connections give a relatively small kingdom significance beyond the size of its armies. Yet the allegiance of local lords and communities matters greatly where neighbouring rulers can offer competing advantages. Royal authority must therefore be made useful and credible within the realm as well as respected abroad.

The immediate task is to turn a breathing space into lasting security. Dependable towns, carefully cultivated loyalties and diplomacy that prevents isolation can strengthen Sancho's position. Every border agreement needs a political foundation behind it, for a small kingdom preserves its freedom through the support it can gather as much as through the ground it can defend.''',
'Sancho VI the Wise reigns 1150–1194; no later accession, 1200 loss or post-1180 urban foundation is treated as completed.',
[source('NE-NA1','https://dialnet.unirioja.es/descarga/articulo/497680.pdf','Ángel J. Martín Duque, Hechura medieval de Navarra','Academic overview: restored monarchy, Sancho VI, territorial pressures, towns and changing foundations of royal power.'),
 source('NE-NA2','https://dialnet.unirioja.es/descarga/articulo/26318.pdf','Ricardo Cierbide Martinena, Elciego y la Rioja alavesa: Intento de explicación lingüística','Academic article identifies peace between Sancho VI and Alfonso VIII on 15 April 1179; later town charters are dated separately.','indexed_relevant_passages_read'),
 source('NE-NA3','https://en.unav.edu/web/catedra-patrimonio/activities/cycles-and-conferences/2009/palacios-reales','Universidad de Navarra: Palacios reales','Institutional lecture summary confirms Sancho VI\'s reign 1150–1194 and royal curia.','indexed_relevant_passage_read')],
[claim('Sancho VI is reigning king in 1180.','NE-NA1 NE-NA3'), claim('Peace with Castile dates to 1179; towns and aristocratic loyalties matter to royal consolidation.','NE-NA1 NE-NA2'), claim('Using the peace to strengthen internal loyalties forms the authored outlook.','NE-NA1','interpretive')],
['San Sebastián\'s charter is associated with 1180, but its exact phase is not fixed here; no completed charter is asserted. Vitoria 1181 and other later foundations are excluded. Exact 1179 territorial transfers are not mapped.'])

add('sweden', '''Knut Eriksson holds the Swedish kingship in summer 1180, having secured his position after the struggles that followed his seizure of power in 1167. Birger Brosa, jarl since 1174, is a powerful supporter of the crown. Their cooperation gives the monarchy a firmer footing, although the kingdom's leading families remain essential partners in the exercise of authority.

Knut's rule belongs to a period in which royal power must be expressed through personal allegiance as well as institutions. Coinage and contacts with the trading world reveal resources and connections extending beyond the royal household. Across the Scandinavian region, competing dynasties and the struggle for Norway make neighbouring affairs a matter of practical concern for the crown's security and its choices abroad.

The crown's opportunity is to make a recovered authority endure beyond the circumstances that secured it. Reliable cooperation with the jarl, attention to regional interests and careful use of outside connections can strengthen the realm. A ruler who gathers support without making every partner fear displacement may turn a disputed inheritance into a more dependable kingship.''',
'Knut Eriksson is king; Birger Brosa holds the jarldom from 1174. No securely named queen is asserted.',
[source('NE-SE1','https://samlingar.shm.se/person/F6644E87-B0C4-4309-9373-E4589236EDD4','Swedish Historical Museums: Knut Eriksson authority record','Kingship from 1167, unchallenged after 1172, Birger Brosa jarl from 1174; reign-wide commerce and Norwegian connections require temporal caution.'),
 source('NE-SE2','https://samlingar.shm.se/object/55C1FC6F-19A1-4C81-B929-8F0795C9509E','Swedish Historical Museums / Royal Coin Cabinet: Knut Eriksson penning','Material evidence for royal coinage dated within the reign, 1167–1196; does not give an exact minting year.')],
[claim('Knut rules and Birger Brosa has been jarl since 1174.','NE-SE1'), claim('Knut\'s coinage is materially attested, without a precise 1180 specimen date.','NE-SE2'), claim('The strategic outlook about sustaining king-jarl and regional cooperation is authored inference.','NE-SE1','interpretive')],
['Reign-wide trade agreements and Norwegian marriage ties lack a secure 1180 phase in this evidence and are not called completed opening events. Sigtuna\'s 1187 burning is excluded. Queen\'s name and Knut\'s disputed birth/death years are unused.'])

add('bohemia', '''Duke Frederick, known as Bedřich, holds Bohemia in summer 1180. He recovered Prague in 1178 and defeated Soběslav II in January 1179, restoring the position lost after his father's attempted succession arrangement. Imperial support has helped him regain authority, but the Přemyslid dynasty and the leading men of the land still offer several centres around which opposition can gather.

The recent struggle has shown both the importance of Prague and the limits of possessing it without dependable allies. Frederick's wife Elizabeth helped preserve his hold on the castle during the fighting, while his relationship with Emperor Frederick Barbarossa remains politically valuable. Moravian princes and Bohemian magnates have interests of their own, making consultation and rewards necessary parts of ducal government.

Bohemia's immediate task is to make restoration into stability. The duke needs a following strong enough to survive a change in imperial favour and a settlement broad enough to reduce the appeal of rival kinsmen. Securing cooperation within the dynasty and among the great families offers the best foundation for sustained influence beyond the duchy's borders.''',
'Frederick/Bedřich is duke, restored 1178 and secure after January 1179; the actor context is a duchy, not a kingdom.',
[source('NE-BO1','https://biography.hiu.cas.cz/wiki/BED%C5%98ICH_%3F1144%E2%80%931189','Josef Žemlička, Czech Academy of Sciences, Biografický slovník českých zemí: Bedřich','Restoration 1178, battle 27 January 1179, Elizabeth\'s defence, magnate and Moravian opposition, imperial relationship.')],
[claim('Frederick recovered Prague in 1178 and defeated Soběslav in January 1179.','NE-BO1'), claim('Elizabeth, imperial support, dynastic rivals and local elites shaped ducal security.','NE-BO1'), claim('Broadening support beyond imperial favour forms the authored outlook.','NE-BO1','interpretive')],
['Later 1182 division arrangements and 1187 episcopal status are excluded. The academic biography explicitly rejects a simple claim that Moravia became an immediately imperial margraviate in 1182. No royal title is carried forward from Vladislav II to his son.'])

add('serbia', '''Stefan Nemanja governs the Serbian grand principality in summer 1180 as grand župan. His submission to Manuel I after the Byzantine intervention of 1172 still defines the relationship with the emperor, who remains alive. Nemanja has retained his own authority, but must exercise it within a balance shaped by a stronger imperial neighbour and the ambitions of his ruling family.

His position rests upon consolidating power in Raška and cultivating supporters able to sustain the court. Religious patronage helps give the ruler's authority a durable public form, while the memory of conflict among brothers warns against taking dynastic cooperation for granted. The empire's presence makes the southern political horizon especially sensitive: opportunities must be weighed against the costs of another unsuccessful challenge.

The principality's task is to gather strength while preserving freedom of judgment. Reliable followers, a secure internal settlement and carefully maintained foreign relationships can provide a foundation for wider influence. Nemanja must decide when restraint protects what he has built and when a favourable balance permits his authority to reach further.''',
'Stefan Nemanja is grand župan; Manuel I is still the living imperial overlord. Serbia is not yet a kingdom.',
[source('NE-RS1','https://enciklopedija.hr/clanak/stefan-nemanja','Hrvatska enciklopedija: Stefan Nemanja','Grand župan, 1172 Byzantine submission, later expansion after Manuel\'s death, family conflict and church patronage.'),
 source('NE-RS2','https://www.enciklopedija.hr/clanak/43329','Hrvatska enciklopedija: Nemanjići','Dynastic context; renewed submission in 1172 and major expansion only after 1180.','indexed_relevant_passage_read')],
[claim('Nemanja is grand župan under the settlement following submission in 1172.','NE-RS1 NE-RS2'), claim('Imperial death and later conquests are not completed summer events.','NE-RS1 NE-RS2'), claim('Consolidation and selective restraint form the authored outlook.','NE-RS1','interpretive')],
['Accession year varies: 1166 in other modern scholarship, 1168 in NE-RS1/2. The body omits it. Later Zeta conquests, Studenica completion, Hilandar, royal coronation and autocephalous Serbian church are not backdated.'])

add('bosnia', '''Bosnia in summer 1180 is a banate within the contested political world between the Byzantine Empire and the Hungarian crown. Kulin, first attested as ban in this year, belongs to the circle of rulers whose position has been shaped by Manuel I's influence. With the emperor still alive, the banate must find room for its own interests within a regional order dominated by stronger powers.

Local leadership must preserve room for action amid the claims of larger powers. A ban able to secure cooperation within Bosnia can make external recognition useful, but dependence upon one patron also carries obligations and risks. The country's political position therefore requires attention to relationships as well as force, with changes at distant courts capable of altering the value of an existing arrangement.

Bosnia's immediate task is to establish an authority that can outlast those changes. Dependable local support, guarded diplomacy and a clear sense of which commitments can be sustained offer a foundation for greater security. The banate must make itself a partner whose interests require consideration whenever its powerful neighbours bargain over the region.''',
'Kulin is first attested as ban in 1180; exact summer accession phase remains unproved. No post-Manuel release from Byzantine supremacy is assumed.',
[source('NE-BA1','https://proleksis.lzmk.hr/33125/','Proleksis / Miroslav Krleža Lexicographical Institute: Kulin','First attestation 1180; approximate rule c.1180–c.1204; later Hungarian vassalage is not dated to a summer day.'),
 source('NE-BA2','https://www.enciklopedija.hr/clanak/kulin','Hrvatska enciklopedija: Kulin','Rise as supporter of Manuel I; later removal of Byzantine supremacy and Hungarian vassalage, with no exact phase; 1189 charter excluded from opening facts.'),
 source('NE-BA3','https://www.enciklopedija.hr/clanak/bela-iii-arpadovic','Hrvatska enciklopedija: Bela III Arpadović','Southern Hungarian expansion follows Manuel\'s death in 1180; prevents backdating completed transition.')],
[claim('Kulin first appears as ban in 1180; exact summer phase is unresolved.','NE-BA1','high_with_intra_year_hold'), claim('Kulin\'s rise relates to Manuel; later Hungarian supremacy is not assigned to summer.','NE-BA2 NE-BA3'), claim('Local consolidation and guarded diplomacy form the authored outlook.','NE-BA1 NE-BA2','interpretive')],
['Exact summer 1180 office admission remains qualified. NE-BA2 gives an implausible circa-1170 birth date; it is excluded. The 1189 Dubrovnik charter, later confessional accusations and 1203 abjuration are not opening events. No fixed Bosnian Church identity or completed independence is invented.'])

add('iceland', '''Iceland in summer 1180 is governed through its Commonwealth institutions, with the Alþingi at Þingvellir bringing together chieftains and the communities bound to them. The lawspeaker presides over the assembly's formal proceedings and recites the law, while the law council and courts provide a common framework for disputes. Political authority remains distributed among leading men rather than gathered in a king's household.

This order gives Iceland a shared public arena without making every local interest identical. Assembly meetings bring farmers, litigants, traders and travellers into contact, joining legal business to the exchange of information and influence. A chieftain's strength depends upon the people prepared to support him, and disagreements can strain the cooperation on which common institutions depend.

The Commonwealth's task is to keep rivalry within a political order its participants still find worth sustaining. A durable agreement may preserve more authority than a quarrel that forces every neighbour to choose a side. Influence earned through dependable alliances and respect for settlements can travel further than commands unsupported by an enduring following.''',
'Collective chieftain leadership through Alþingi, Lögrétta and courts; lawspeaker is not a monarch or executive sovereign.',
[source('NE-IS1','https://www.althingi.is/pdf/enska.pdf','Alþingi: Althingi, historical background, pp. 6–7','Official parliamentary history: goðar, law council, lawspeaker, courts, summer assembly and Norwegian submission only 1262–64.')],
[claim('Commonwealth government uses Alþingi, goðar, lawspeaker, law council and courts in 1180.','NE-IS1'), claim('The assembly also serves as a social and exchange centre.','NE-IS1'), claim('Maintaining settlements and followings forms the authored strategic outlook.','NE-IS1','interpretive')],
['No named lawspeaker is admitted without a verified 1180 term. Commonwealth institutions are not equated with a modern elected democracy. Later Sturlung-era civil war and Norwegian sovereignty are excluded from opening facts.'])

def main():
    expected = ['denmark','portugal','poland','hungary','timurids','ireland','lit','norway','aragon','wales','kingdom_of_leon','kingdom_of_navarre','sweden','bohemia','serbia','bosnia','iceland']
    assert [r['actor_id'] for r in ROWS] == expected
    checks = []
    for r in ROWS:
        words = len(re.findall(r"\S+", r['body']))
        paragraphs = len(r['body'].split('\n\n'))
        ids = {s['id'] for s in r['sources']}
        assert all(set(c['source_ids']) <= ids for c in r['claims']), r['actor_id']
        assert 140 <= words <= 190, (r['actor_id'], words)
        assert paragraphs == 3, (r['actor_id'], paragraphs)
        checks.append(dict(actor_id=r['actor_id'], words=words, paragraphs=paragraphs, claim_sources_resolve=True))
    target = ROOT / 'DESCRIPTIONS.json'
    target.write_text(json.dumps(ROWS, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    notes = dict(schema='dlva.playable-description-research-notes.v1', opening='SUMMER1180', opening_day=None,
                 actor_ids=expected, scope='Player prose and supporting research only; no source-owner, native, UI, library or save edits.',
                 prior_contract=r'C:\Users\ian_c\Documents\Codex\2026-11-02\task\fp-history-admission-contract-1180-20261110',
                 interpretation='Third paragraphs are authored strategic inference, not claims about mechanics, modifiers or predetermined later history.',
                 conflicts=[dict(actor_id=r['actor_id'], uncertainties=r['uncertainties']) for r in ROWS if r['uncertainties']])
    (ROOT / 'REVIEW-NOTES.json').write_text(json.dumps(notes, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    validation = dict(schema='dlva.playable-description-validation.v1', result='PASS', checks=checks,
                      source_access='Source access is described separately per source. Indexed passages are never represented as full-text access.',
                      historical_validation='Manual date/title review with material uncertainty retained. Not whole-entry certification or runtime testing.',
                      artifacts=[dict(file=p.name, sha256=hashlib.sha256(p.read_bytes()).hexdigest(), bytes=p.stat().st_size) for p in (target, ROOT / 'REVIEW-NOTES.json')])
    (ROOT / 'VALIDATION.json').write_text(json.dumps(validation, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(validation, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
