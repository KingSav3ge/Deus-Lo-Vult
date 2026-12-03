#!/usr/bin/env python3
"""Build FAMILIES.json: royal families and notables for the Spring 1180 start.

Ages are as of 14 April 1180 (the campaign's design start). Name keys follow
DLVA's descr_names convention: one forename key and at most one surname key,
underscores display as spaces. Engine rules taken from the Kingdoms Crusades
and British Isles campaigns' descr_strat.txt (CA precedent on Ian's install):
  * under-16 children and all women are character_record lines (off map);
  * dead ancestors are character_record "dead N" lines, used to link siblings;
  * unlinked "named character" lines are adopted family members (notables);
  * each relative line is: father, wife, children..., end.

confidence: attested = date/relationship in standard references;
estimate = birth year approximate or inferred; generic = no documented
individual for 1180, name taken from the faction's own descr_names list.

Usage: python build_families.py --descr-names PATH --out FAMILIES.json
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def M(name, role, age, place=None, g="male", dead=None, conf="attested", note="", was=None, general=None):
    d = {"name": name, "role": role, "gender": g, "age": age, "confidence": conf}
    if was:
        d["was"] = was
    if general:
        # an installed on-map member who becomes an off-map child: his map
        # character turns back into a plain general with this name (army kept)
        d["general_name"] = general
    if place:
        d["place"] = place
    if dead is not None:
        d["dead_years"] = dead
    if note:
        d["note"] = note
    return d


def F(members, relatives=(), status="historical", city=None, notes="", apply=True, leader_xy=None, new_leader=None):
    d = {"status": status, "members": members, "relatives": [list(r) for r in relatives], "notes": notes, "apply": apply}
    if leader_xy:
        d["leader_xy"] = list(leader_xy)
    if new_leader:
        d["new_leader"] = {"city": list(new_leader[0]), "bodyguard": new_leader[1]}
    if city:
        d["city"] = list(city)
    return d


G = "general"  # promote the next unused placeholder general
C = "city"     # new character in the leader's settlement (or the faction's 'city')

FACTIONS = {
"byzantine_empire": F([
    M("Manouil Komnenos", "leader", 61, "leader", note="Manuel I, b. 28 Nov 1118; died 24 Sep 1180."),
    M("Renier Monferratos", "heir", 17, G, note="Renier of Montferrat, b. 1162, married Maria Porphyrogenita Feb 1180 and made Caesar. GAME DIVERGENCE: he is heir only because the engine needs an adult; historically co-emperor Alexios II succeeded on 24 Sep 1180 under regency."),
    M("Andronikos Kontostephanos", "notable", 48, G, conf="estimate", note="Megas doux, Manuel's leading admiral and general; b. c.1132."),
    M("Ioannis Komnenos", "dead", 55, dead=37, note="John II, Manuel's father, d. 1143."),
    M("Eirini", "dead", 46, g="female", dead=46, note="Piroska/Eirene of Hungary, d. 1134."),
    M("Maria", "record", 35, g="female", note="Maria of Antioch, empress, b. 1145."),
    M("Aleksios Komnenos", "child", 10, note="Alexios II, b. 14 Sep 1169, co-emperor already; married Agnes-Anna of France 2 Mar 1180."),
    # dropped 3 Dec 2026: Anna, the engine refuses a minor (9) as a wife.
    M("Maria Porfyrogenniti", "record", 27, g="female", note="Maria Komnene, b. 1152, Manuel's daughter by Bertha-Eirene."),
], [
    ("Ioannis Komnenos", "Eirini", "Manouil Komnenos"),
    ("Manouil Komnenos", "Maria", "Aleksios Komnenos", "Maria Porfyrogenniti"),
    ("Renier Monferratos", "Maria Porfyrogenniti"),
], notes="Fixes the open succession bug: Manuel no longer leaves an empty family. Maria Porphyrogenita was Manuel's daughter by his first wife, not by Maria of Antioch; the engine allows one wife per father line."),

"england": F([
    M("Henry Plantagenet", "leader", 47, "leader", note="Henry II, b. 5 Mar 1133."),
    M("Henry the_Young_King", "heir", 25, G, note="Henry the Young King, b. 28 Feb 1155, crowned co-king 1170."),
    M("Richard Plantagenet", "family", 22, G, note="Richard, Duke of Aquitaine, b. 8 Sep 1157."),
    M("William Marshal", "notable", 33, G, conf="estimate", note="William Marshal, b. c.1146/47, the Young King's tutor in arms."),
    M("Ranulf de_Glanvill", "notable", 60, G, conf="estimate", note="Chief Justiciar from 1180; birth unknown, c.1120."),
    M("Eleanor", "record", 57, g="female", conf="estimate", note="Eleanor of Aquitaine, b. c.1122/24, held in custody since 1174."),
    M("John Plantagenet", "child", 13, note="John, b. 24 Dec 1166."),
    M("Marguerite", "record", 22, g="female", note="Margaret of France, b. 1157/58, the Young King's wife."),
], [
    ("Henry Plantagenet", "Eleanor", "Henry the_Young_King", "Richard Plantagenet", "John Plantagenet"),
    ("Henry the_Young_King", "Marguerite"),
], notes="Geoffrey (b. 1158) leads Brittany. Married daughters are with their husbands: Matilda (Saxony, not modelled), Eleanor (Castile), Joan (Sicily). The old key of_Normandy is replaced by Plantagenet."),

"france": F([
    M("Louis the_Young", "leader", 59, "leader", note="Louis VII, b. 1120; paralysed by a stroke late 1179, died 18 Sep 1180."),
    M("Robert of_Dreux", "family", 57, G, conf="estimate", note="Robert I of Dreux, Louis's brother, b. c.1123."),
    M("Pierre of_Courtenay", "family", 54, C, conf="estimate", note="Peter of Courtenay, Louis's brother, b. c.1126."),
    M("Louis Capet", "dead", 56, dead=43, conf="estimate", note="Louis VI, d. 1 Aug 1137. GAME DEVICE: dynasty surname in descr_strat; shown as Louis the Fat via dlva_family_names.nut."),
    M("Adelaide", "dead", 62, g="female", dead=26, conf="estimate", note="Adelaide of Maurienne, d. 1154."),
    M("Adele", "record", 40, g="female", conf="estimate", note="Adela of Champagne, queen, b. c.1140."),
    M("Philippe Capet", "child", 14, note="Philip II, b. 21 Aug 1165, crowned co-king 1 Nov 1179; marries Isabella of Hainaut 28 Apr 1180. Comes of age Aug 1181."),
], [
    ("Louis Capet", "Adelaide", "Louis the_Young", "Robert of_Dreux", "Pierre of_Courtenay"),
    ("Louis the_Young", "Adele", "Philippe Capet"),
], notes="GAME DIVERGENCE: Philip was already crowned junior king (1 Nov 1179), but he is 14 and off map, so an adult uncle takes the crown if Louis dies before Aug 1181. Historically Philip simply continued as king."),

"holy_roman_empire": F([
    M("Friedrich Barbarossa", "leader", 57, "leader", note="Frederick I, b. Dec 1122."),
    M("Konrad von_Staufen", "family", 45, G, conf="estimate", note="Conrad, Count Palatine of the Rhine, Frederick's half-brother, b. c.1135. His adult son Gottfried (by his first wife) is not modelled."),
    M("Irmgard", "record", 40, g="female", conf="estimate", note="Irmgard of Henneberg, Conrad's second wife."),
    M("Otto von_Wittelsbach", "notable", 63, G, conf="estimate", note="Otto of Wittelsbach, b. c.1117, enfeoffed with Bavaria Sep 1180."),
    M("Bernhard von_Anhalt", "notable", 40, G, note="Bernhard of Anhalt, b. 1140, enfeoffed with Saxony Apr 1180."),
    M("Friedrich von_Staufen", "dead", 57, dead=33, conf="estimate", note="Frederick II of Swabia, d. 1147. GAME DEVICE: dynasty surname in descr_strat; shown as Friedrich der Einaeugige via dlva_family_names.nut."),
    M("Judith", "dead", 30, g="female", dead=50, conf="estimate", note="Judith of Bavaria, d. c.1130."),
    M("Beatrix", "record", 37, g="female", conf="estimate", note="Beatrice of Burgundy, empress, b. c.1143."),
    M("Heinrich von_Staufen", "child", 14, note="Henry VI, b. Nov 1165, King of the Romans since 1169."),
    # dropped 3 Dec 2026: Friedrich von_Schwaben (the engine drops a fifth child in a relative line).
    M("Otto von_Staufen", "child", 9, conf="estimate", note="Otto, later Count of Burgundy, b. 1170."),
    M("Konrad von_Rothenburg", "child", 8, note="Conrad, b. Feb 1172."),
    M("Philipp von_Schwaben", "child", 3, conf="estimate", note="Philip of Swabia, b. 1177."),
], [
    ("Friedrich von_Staufen", "Judith", "Friedrich Barbarossa", "Konrad von_Staufen"),
    ("Konrad von_Staufen", "Irmgard"),
    ("Friedrich Barbarossa", "Beatrix", "Heinrich von_Staufen", "Otto von_Staufen", "Konrad von_Rothenburg", "Philipp von_Schwaben"),
], notes="Conrad's mother was Agnes of Saarbruecken, not Judith (one wife per father line). Henry VI was elected and crowned king in 1169 and comes of age in Nov 1181. Henry the Lion, outlawed Jan 1180 but still fighting into 1181, is a rival, not a family member, and is not modelled here."),

"hungary": F([
    M("Bela Arpad", "leader", 32, "leader", conf="estimate", note="Bela III, b. c.1148."),
    M("Geza Arpad", "family", 28, G, conf="estimate", note="Geza, Bela's brother, b. after 1150. GAME DIVERGENCE: historically Bela's prisoner (released 1189); kept on the map so Hungary has a second adult."),
    M("Geza II", "dead", 32, dead=18, note="Geza II, d. 31 May 1162."),
    M("Eufrozina", "record", 50, g="female", conf="estimate", note="Euphrosyne of Kiev, queen mother, b. c.1130."),
    M("Agnes", "record", 26, g="female", conf="estimate", note="Agnes (Anna) of Antioch, queen, b. 1154."),
    M("Imre Arpad", "child", 6, conf="estimate", note="Emeric, b. 1174."),
    M("Andras Arpad", "child", 3, conf="estimate", note="Andrew II, b. c.1177."),
], [
    ("Geza II", "Eufrozina", "Bela Arpad", "Geza Arpad"),
    ("Bela Arpad", "Agnes", "Imre Arpad", "Andras Arpad"),
]),

"sicily": F([
    M("Guglielmo of_Hauteville", "leader", 26, "leader", note="William II, b. Dec 1153."),
    M("Tancredi of_Lecce", "family", 42, G, conf="estimate", note="Tancred of Lecce, b. c.1138, William's cousin; king 1189."),
    M("Sibilla", "record", 27, g="female", conf="estimate", note="Sibylla of Acerra (d'Aquino), Tancred's wife, married a few years after 1170."),
    M("Margaritone of_Brindisi", "notable", 31, G, conf="estimate", note="Margaritus of Brindisi, admiral, b. c.1149."),
    M("Ruggero of_Sicily", "dead", 58, dead=26, note="Roger II, d. 26 Feb 1154."),
    M("Elvira", "dead", 35, g="female", dead=45, conf="estimate", note="Elvira of Castile, d. 1135."),
    M("Ruggero of_Apulia", "dead", 30, dead=32, conf="estimate", note="Roger III, Duke of Apulia, d. 1148, Tancred's father."),
    M("Guglielmo the_Bad", "dead", 46, dead=14, conf="estimate", note="William I, d. 7 May 1166."),
    M("Margherita", "record", 45, g="female", conf="estimate", note="Margaret of Navarre, queen mother, b. c.1135."),
    M("Costanza", "record", 25, g="female", note="Constance, Roger II's daughter, b. 2 Nov 1154; marries Henry VI 1186."),
    M("Gemma", "dead", 30, g="female", dead=30, conf="generic", note="Tancred's mother is unnamed in the sources (the abbess Emma was his aunt); placeholder name, invented death date."),
    # dropped 3 Dec 2026: Giovanna, the engine refuses a minor (14) as a wife.
], [
    ("Ruggero of_Sicily", "Elvira", "Ruggero of_Apulia", "Guglielmo the_Bad", "Costanza"),
    ("Ruggero of_Apulia", "Gemma", "Tancredi of_Lecce"),
    ("Tancredi of_Lecce", "Sibilla"),
    ("Guglielmo the_Bad", "Margherita", "Guglielmo of_Hauteville"),
], notes="Constance's mother was Beatrice of Rethel (alive until 31 Mar 1185), not Elvira; one wife per father line. Tancred was illegitimate."),

"aragon": F([
    M("Alfonso of_Aragon", "leader", 23, "leader", note="Alfonso II, b. Mar 1157."),
    M("Ramon Berenguer", "family", 22, G, conf="estimate", note="Ramon Berenguer III of Provence, Alfonso's brother, b. c.1158; killed 1181."),
    M("Sancho of_Aragon", "family", 19, G, conf="estimate", note="Sancho, Alfonso's brother, b. c.1161."),
    M("Ramon of_Aragon", "dead", 48, dead=18, conf="estimate", note="Ramon Berenguer IV of Barcelona, d. Aug 1162. GAME DEVICE: dynasty surname in descr_strat; shown as Ramon Berenguer IV via dlva_family_names.nut."),
    M("Petronila", "dead", 37, g="female", dead=7, note="Petronilla of Aragon, d. 15 Oct 1173."),
    M("Sancha", "record", 25, g="female", conf="estimate", note="Sancha of Castile, queen, b. 1154/55."),
    M("Pedro of_Aragon", "child", 1, conf="estimate", note="Peter II, b. 1178."),
], [
    ("Ramon of_Aragon", "Petronila", "Alfonso of_Aragon", "Ramon Berenguer", "Sancho of_Aragon"),
    ("Alfonso of_Aragon", "Sancha", "Pedro of_Aragon"),
]),

"castile": F([
    M("Alfonso of_Castile", "leader", 24, "leader", note="Alfonso VIII, b. 11 Nov 1155."),
    M("Pedro Manrique_de_Lara", "notable", 40, G, conf="estimate", note="Pedro Manrique de Lara, lord of Molina; birth c.1140 estimated."),
    M("Diego Lopez_de_Haro", "notable", 28, G, conf="estimate", note="Diego Lopez II de Haro, b. c.1152."),
    M("Leonor", "record", 17, g="female", note="Eleanor of England, queen, b. 13 Oct 1162."),
], [("Alfonso of_Castile", "Leonor")],
   notes="Alfonso had no adult male kin inside Castile (his uncle Ferdinand II ruled Leon). GAME DEVICE: two leading magnates are adopted members so Castile cannot die with him; the adoption is fictional."),

"leon": F([
    M("Fernando of_Leon", "leader", 42, "leader", conf="estimate", note="Ferdinand II, b. 1137; widowed 7 Feb 1180."),
    M("Fernando Rodriguez_de_Castro", "notable", 55, G, conf="estimate", note="Fernando Rodriguez de Castro 'el Castellano', d. 1185."),
    M("Teresa", "dead", 30, g="female", dead=1, conf="estimate", note="Teresa Fernandez de Traba, Ferdinand's second wife, d. 7 Feb 1180 (two months before the start)."),
    M("Alfonso of_Leon", "child", 8, note="Alfonso IX, b. 15 Aug 1171, son of Urraca of Portugal (marriage annulled 1175)."),
    M("Fernando Fernandez", "child", 1, note="Fernando, son of Ferdinand and Teresa, b. 1178, d. 1187."),
], [("Fernando of_Leon", "Teresa", "Alfonso of_Leon", "Fernando Fernandez")],
   notes="The line shows his last wife; Alfonso IX's mother was Urraca of Portugal (one wife per father line)."),

"portugal": F([
    M("Afonso Henriques", "leader", 70, "leader", conf="estimate", note="Afonso I, b. c.1109."),
    M("Sancho of_Portugal", "heir", 25, C, note="Sancho I, b. 11 Nov 1154, co-ruling."),
    M("Mafalda", "dead", 32, g="female", dead=22, conf="estimate", note="Mafalda of Savoy, d. 1157/58."),
    M("Teresa", "record", 23, g="female", conf="estimate", note="Teresa (Matilda), b. 1157; marries Philip of Flanders 1184."),
    M("Dulce", "record", 20, g="female", conf="estimate", note="Dulce of Aragon, b. 1160, Sancho's wife."),
    M("Tareja", "child", 4, g="female", conf="estimate", note="Teresa, Sancho and Dulce's daughter, b. c.1176 (Tareja here to keep her apart from her aunt Teresa)."),
], [
    ("Afonso Henriques", "Mafalda", "Sancho of_Portugal", "Teresa"),
    ("Sancho of_Portugal", "Dulce", "Tareja"),
], city=(2263, 905), notes="The leader stands in the field; Sancho starts in Lisbon."),

"navarre": F([
    M("Sancho the_Wise", "leader", 47, "leader", note="Sancho VI, b. 21 Apr 1132."),
    M("Sancho the_Strong", "child", 10, conf="estimate", note="Sancho VII, b. c.1170 (Salazar y Acha 2021, chosen by Ian); the older chronology gives 17 Apr 1154.", was="Sancho the_Strong", general="Blasco"),
    M("Fernando of_Navarre", "child", 8, conf="estimate", note="Ferdinand, Sancho VI's son, b. c.1172 (Salazar y Acha), d. 1207.", was="Fernando of_Navarre", general="Domingo"),
    M("Sancha", "dead", 40, g="female", dead=1, conf="estimate", note="Sancha of Castile, d. Aug 1179 (some records say 1177)."),
    M("Berenguela", "record", 15, g="female", conf="estimate", note="Berengaria, b. c.1165."),
    M("Blanca", "child", 6, g="female", conf="estimate", note="Blanche, b. c.1174 (Salazar y Acha)."),
], [("Sancho the_Wise", "Sancha", "Sancho the_Strong", "Fernando of_Navarre", "Berenguela", "Blanca")]),

"scotland": F([
    M("William Dunkeld", "leader", 37, "leader", conf="estimate", note="William I the Lion, b. c.1142; unmarried until 1186."),
    M("David Dunkeld", "heir", 27, G, conf="estimate", note="David, b. 1152; later Earl of Huntingdon again (forfeited 1174, restored 1185)."),
    M("Henry Dunkeld", "dead", 38, dead=28, conf="estimate", note="Henry, Earl of Northumbria, d. 1152. GAME DEVICE: dynasty surname in descr_strat; shown as Henry of Northumbria via dlva_family_names.nut."),
    M("Ada", "dead", 58, g="female", dead=2, conf="estimate", note="Ada de Warenne, d. 1178."),
], [("Henry Dunkeld", "Ada", "William Dunkeld", "David Dunkeld")],
   leader_xy=(2262, 1201), notes="William starts in Edinburgh (Lothian) so Lerwick can pass to Norway."),

"wales": F([
    M("Rhys ap_Gruffydd", "leader", 48, "leader", note="The Lord Rhys of Deheubarth, b. 1132."),
    M("Gruffydd ap_Rhys", "heir", 28, G, conf="estimate", note="Gruffydd ap Rhys, Rhys's chosen heir; birth estimated."),
    M("Hywel Sais", "family", 30, C, conf="estimate", note="Hywel Sais, son of Rhys; birth estimated."),
    M("Dafydd ab_Owain", "notable", 35, "general:Brockwell", conf="estimate", note="Dafydd ab Owain, ruler of eastern Gwynedd (Rhodri held the west), b. c.1145. An ally under the Welsh umbrella faction, not Rhys's subject."),
    M("Emma", "record", 40, g="female", conf="estimate", note="Emma of Anjou, Henry II's half-sister, Dafydd's wife from 1174."),
    M("Gwenllian", "record", 40, g="female", conf="estimate", note="Gwenllian ferch Madog of Powys, Rhys's wife."),
], [("Rhys ap_Gruffydd", "Gwenllian", "Gruffydd ap_Rhys", "Hywel Sais"), ("Dafydd ab_Owain", "Emma")],
   notes="Gwenllian was not the mother of all Rhys's sons."),

"ireland": F([
    M("Ruaidhri Ua_Conchobhair", "leader", 64, "leader", conf="estimate", note="Rory O'Connor, High King, b. c.1116; abdicated 1183."),
    M("Conchobhar Maenmaige", "heir", 30, G, conf="estimate", note="Conchobar Maenmaige, Rory's son; birth estimated."),
    M("Cathal Crobhdhearg", "family", 29, G, conf="estimate", note="Cathal Crobderg, Rory's half-brother, b. c.1150/51, son of Derbforgaill."),
    M("Domhnall Ua_Briain", "notable", 40, G, conf="estimate", note="Domnall Mor Ua Briain, King of Thomond in his own right; an umbrella-faction ally, not kin."),
    M("Diarmaid Mac_Carthaigh", "notable", 50, G, conf="estimate", note="Diarmait Mac Carthaig, King of Desmond in his own right; an umbrella-faction ally, not kin."),
    M("Toirdhealbhach Ua_Conchobhair", "dead", 68, dead=24, note="Turlough O'Connor, d. 1156."),
    M("Caillech_De", "dead", 50, g="female", dead=30, conf="estimate", note="Caillech De, Rory's mother; death date unknown (the number is a placeholder). Cathal's mother was Derbforgaill."),
    M("Dubhchobhlaigh", "record", 50, g="female", conf="estimate", note="HOLD: the DIB names a wife of Rory Dubhchobhlaigh; the Four Masters give that patronymic to Turlough's wife, d. 1168. Kept as Rory's wife."),
], [
    ("Toirdhealbhach Ua_Conchobhair", "Caillech_De", "Ruaidhri Ua_Conchobhair", "Cathal Crobhdhearg"),
    ("Ruaidhri Ua_Conchobhair", "Dubhchobhlaigh", "Conchobhar Maenmaige"),
], leader_xy=(2201, 1157), notes="Rory starts in Connacht, his own kingdom, so Dublin can pass to England."),

"denmark": F([
    M("Valdemar Estridsen", "leader", 49, "leader", note="Valdemar I the Great, b. 14 Jan 1131."),
    M("Knud Estridsen", "heir", 16, G, note="Canute VI, b. 1163, co-king since 1170."),
    M("Absalon Hvide", "notable", 52, G, conf="estimate", note="Absalon, Archbishop of Lund and fleet commander, b. c.1128."),
    M("Esbern Snare", "notable", 53, G, conf="estimate", note="Esbern Snare, Absalon's brother, b. c.1127."),
    M("Sofia", "record", 39, g="female", conf="estimate", note="Sophia of Minsk, queen, b. c.1141."),
    M("Valdemar Sejr", "child", 9, note="Valdemar II, b. 28 Jun 1170."),
    M("Ingeborg", "child", 5, g="female", conf="estimate", note="Ingeborg, b. c.1175; marries Philip II of France 1193."),
    M("Gertrud", "record", 25, g="female", conf="estimate", note="Gertrud of Saxony, Henry the Lion's daughter, Knud's wife from 1177."),
], [("Valdemar Estridsen", "Sofia", "Knud Estridsen", "Valdemar Sejr", "Ingeborg"), ("Knud Estridsen", "Gertrud")]),

"norway": F([
    M("Magnus Erlingsson", "leader", 24, "leader", note="Magnus V, b. 1156; king 1161-1184."),
    M("Orm Ivarsson", "notable", 45, G, conf="estimate", note="Orm Ivarsson, Magnus's commander, killed at Fimreite 1184."),
    M("Erling Skakke", "dead", 64, dead=1, conf="estimate", note="Erling Skakke, Magnus's father and regent, killed 19 Jun 1179."),
    M("Kristin", "dead", 45, g="female", dead=2, conf="estimate", note="Kristin Sigurdsdatter, d. 1178."),
], [("Erling Skakke", "Kristin", "Magnus Erlingsson")],
   notes="Sverre Sigurdsson already claimed the crown and held Trondelag after 1179; he is a rival, not family, and is not modelled in this household."),

"sweden": F([
    M("Knut Eriksson", "leader", 32, "leader", conf="estimate", note="Knut I, b. before 1150; king from 1167 (secure from 1172/73) to 1195/96."),
    M("Birger Brosa", "notable", 40, G, conf="estimate", note="Birger Brosa, jarl 1174-1202."),
    M("Erik Eriksson", "dead", 40, dead=20, conf="estimate", note="Erik IX, d. 18 May 1160. GAME DEVICE: dynasty surname in descr_strat; shown as Erik the Saint via dlva_family_names.nut."),
    M("Kristina", "dead", 50, g="female", dead=10, conf="estimate", note="Christina Bjornsdotter; death date unknown."),
    M("Cecilia", "record", 25, g="female", conf="estimate", note="Queen; her name is unknown, Cecilia Johansdotter is traditional."),
], [
    ("Erik Eriksson", "Kristina", "Knut Eriksson"),
    ("Knut Eriksson", "Cecilia"),
]),

"poland": F([
    M("Kazimierz the_Just", "leader", 42, "leader", note="Casimir II, b. 1138; High Duke since 1177."),
    M("Mieszko the_Old", "family", 54, G, conf="estimate", note="Mieszko III, Casimir's deposed elder brother, b. c.1126. GAME DIVERGENCE: historically in exile and opposed to Casimir; his second wife Eudoxia is not modelled."),
    M("Odon Piast", "family", 30, G, conf="estimate", note="Odon, Mieszko's son, b. c.1149/59; historically opposed his father."),
    M("Boleslaw Piast", "dead", 52, dead=42, note="Boleslaw III, d. 28 Oct 1138. GAME DEVICE: dynasty surname in descr_strat; shown as Boleslaw Wrymouth via dlva_family_names.nut."),
    M("Salomea", "dead", 45, g="female", dead=36, conf="estimate", note="Salomea of Berg, d. 1144."),
    M("Elzbieta", "dead", 25, g="female", dead=25, conf="estimate", note="Elisabeth of Hungary, Mieszko's first wife, d. c.1155."),
    M("Helena", "record", 35, g="female", conf="estimate", note="Helen of Znojmo, Casimir's wife."),
], [
    ("Boleslaw Piast", "Salomea", "Mieszko the_Old", "Kazimierz the_Just"),
    ("Mieszko the_Old", "Elzbieta", "Odon Piast"),
    ("Kazimierz the_Just", "Helena"),
]),

"bohemia": F([
    M("Bedrich Premyslid", "leader", 38, "leader", conf="estimate", note="Duke Frederick, b. c.1142, restored 1178."),
    M("Premysl Otakar", "child", 15, conf="estimate", note="Ottokar I, Frederick's half-brother, b. c.1165 (Czech National Archives, chosen by Ian); older works give c.1155.", was="Premysl Otakar", general="Berthold"),
    M("Adleta", "record", 20, g="female", conf="estimate", note="Adleta (Adela) of Meissen, Ottokar's wife from c.1178."),
    M("Vladislav Jindrich", "family", 20, G, conf="estimate", note="Vladislaus Henry, half-brother, b. c.1160."),
    M("Konrad Ota", "notable", 44, G, conf="estimate", note="Conrad III Otto of Znojmo, b. c.1136; duke 1189."),
    M("Vladislav Premyslid", "dead", 64, dead=6, conf="estimate", note="Vladislaus II, d. 18 Jan 1174. GAME DEVICE: dynasty surname in descr_strat; shown as Vladislav II via dlva_family_names.nut."),
    M("Judita", "record", 45, g="female", conf="estimate", note="Judith of Thuringia; alive after 1174, exact death unknown."),
    M("Alzbeta", "record", 36, g="female", conf="estimate", note="Elisabeth of Hungary, Frederick's wife."),
], [
    ("Vladislav Premyslid", "Judita", "Bedrich Premyslid", "Premysl Otakar", "Vladislav Jindrich"),
    ("Bedrich Premyslid", "Alzbeta"),
    ("Premysl Otakar", "Adleta"),
], notes="Frederick's mother was Gertrude of Babenberg, not Judith."),

"serbia": F([
    M("Stefan Nemanja", "leader", 66, "leader", conf="estimate", note="Grand Prince Stefan Nemanja, b. c.1113/14."),
    M("Miroslav Zavidovic", "family", 68, G, conf="estimate", note="Miroslav, Prince of Hum, Nemanja's elder brother (Nemanja was the youngest); exact birth unknown."),
    M("Stracimir Zavidovic", "family", 67, C, conf="estimate", note="Stracimir, Nemanja's elder brother; exact birth unknown."),
    M("Zavida", "dead", 60, dead=40, conf="estimate", note="Zavida, Nemanja's father."),
    M("Zavidina", "dead", 60, g="female", dead=40, conf="generic", note="Zavida's wife is not attested; invented placeholder name and date."),
    M("Ana", "record", 50, g="female", conf="estimate", note="Ana, Nemanja's wife."),
    M("Vukan Nemanjic", "child", 15, conf="estimate", note="Vukan, b. 1160s."),
    M("Stefan Nemanjic", "child", 14, conf="estimate", note="Stefan the First-Crowned, b. c.1165."),
    M("Rastko Nemanjic", "child", 5, conf="estimate", note="Rastko (Saint Sava), b. 1174/75."),
], [
    ("Zavida", "Zavidina", "Stefan Nemanja", "Miroslav Zavidovic", "Stracimir Zavidovic"),
    ("Stefan Nemanja", "Ana", "Vukan Nemanjic", "Stefan Nemanjic", "Rastko Nemanjic"),
]),

"bosnia": F([
    M("Kulin Ban", "leader", 40, "leader", conf="estimate", note="Ban Kulin, first securely attested autumn 1180, ruled to 1204; birth unknown."),
    M("Vojislava", "record", 35, g="female", conf="estimate", note="Vojislava, Kulin's wife."),
    M("Stefan Kulinic", "child", 8, conf="estimate", note="Kulin's son; identifying him with the later Ban Stjepan is a hypothesis; birth unknown."),
], [("Kulin Ban", "Vojislava", "Stefan Kulinic")],
   notes="No adult kinsman is documented; Bosnia still has a single adult."),

"georgia": F([
    M("Giorgi Bagrationi", "leader", 50, "leader", conf="estimate", note="George III, king 1156-1184; birth year unknown."),
    M("Burdukhan", "record", 45, g="female", conf="estimate", note="Burdukhan of Alania, queen."),
    M("Tamar", "record", 20, g="female", conf="estimate", note="Tamar, b. c.1160, co-ruler since 1178 (women cannot lead in this engine)."),
    M("Gamrekeli Toreli", "notable", 40, "xy:2973,967", conf="estimate", note="Gamrekeli Toreli, eristavi of Akhalkalaki and Tori; backed Demna in 1177, then sided with George III; later amirspasalar under Tamar. Birth unknown. Not kin."),
], [("Giorgi Bagrationi", "Burdukhan", "Tamar")],
   notes="Tamar is co-ruler but women cannot lead in this engine. The magnate Gamrekeli Toreli is the second adult (an adopted notable, not kin). David Soslan married Tamar only in 1189."),

"rum": F([
    M("Kilij Arslan", "leader", 67, "leader", conf="estimate", note="Kilij Arslan II, b. c.1113."),
    M("Malikshah ibn_Kilij_Arslan", "heir", 35, G, conf="estimate", note="Qutb al-Din Malikshah, eldest son; birth estimated. His appanage (Sivas) is attested from 1181; the partition is probably 1184-85."),
    M("Suleimanshah ibn_Kilij_Arslan", "family", 30, G, conf="estimate", note="Rukn al-Din Suleiman II; birth estimated. Tokat came with the later partition."),
    M("Khatun", "record", 50, g="female", conf="generic", note="Consort not attested by name; placeholder."),
    M("Kaykhusraw ibn_Kilij_Arslan", "child", 15, conf="estimate", note="Kaykhusraw I, the youngest son, b. c.1164-69."),
], [("Kilij Arslan", "Khatun", "Malikshah ibn_Kilij_Arslan", "Suleimanshah ibn_Kilij_Arslan", "Kaykhusraw ibn_Kilij_Arslan")]),

"ayyubids": F([
    M("Salah_ad-Din", "leader", 42, "leader", conf="estimate", note="Saladin, b. 1137/38."),
    M("al-Adil", "family", 35, G, conf="estimate", note="al-Adil, Saladin's brother, governor of Egypt, b. 1145."),
    M("Turan-Shah", "family", 45, G, conf="estimate", note="Turan-Shah, Saladin's brother, died 27 Jun 1180 in Alexandria."),
    M("Taqi_ad-Din", "family", 35, G, conf="estimate", note="Taqi al-Din Umar, Saladin's nephew, lord of Hama."),
    M("Farrukh-Shah", "family", 34, G, conf="estimate", note="Farrukh-Shah, Saladin's nephew, governor of Damascus."),
    M("Najm_ad-Din", "dead", 73, dead=7, conf="estimate", note="Najm al-Din Ayyub, d. 1173; birth unknown, c.1100 chosen so his eldest son is not born to a child."),
    M("Khatun", "dead", 60, g="female", dead=20, conf="generic", note="Ayyub's wife is not named in this data; placeholder name and invented death date."),
    # dropped 3 Dec 2026: Sitt_al-Sham (the engine drops a fifth child in a relative line).
    M("Shahanshah", "dead", 28, dead=32, conf="estimate", note="Nur al-Dawla Shahanshah, Ayyub's eldest son, killed 1148; birth c.1120 estimated."),
    M("Ismat_ad-Din", "record", 40, g="female", conf="estimate", note="Ismat al-Din Khatun, Nur al-Din's widow, married Saladin 1176."),
    M("Khutlu_Khayr", "record", 55, g="female", conf="estimate", note="Khutlu-Khayr, Farrukh-Shah's mother, outlived him; Taqi al-Din was his half-brother by another mother."),
    M("al-Afdal", "child", 10, conf="estimate", note="al-Afdal Ali, b. 1169/70."),
    M("al-Aziz", "child", 8, conf="estimate", note="al-Aziz Uthman, b. 1171/72."),
    M("az-Zahir", "child", 7, conf="estimate", note="al-Zahir Ghazi, b. 1172/73."),
], [
    ("Najm_ad-Din", "Khatun", "Shahanshah", "Turan-Shah", "Salah_ad-Din", "al-Adil"),
    ("Shahanshah", "Khutlu_Khayr", "Taqi_ad-Din", "Farrukh-Shah"),
    ("Salah_ad-Din", "Ismat_ad-Din", "al-Afdal", "al-Aziz", "az-Zahir"),
], notes="Ismat al-Din was not the mother of Saladin's sons. Whether she was al-Salih of Aleppo's mother is disputed (HOLD). Turan-Shah dies 27 Jun 1180."),

"jerusalem": F([
    M("Baldwin of_Jerusalem", "leader", 19, "leader", note="Baldwin IV the Leper, b. 1161."),
    M("Guy of_Lusignan", "notable", 30, G, conf="estimate", note="Guy of Lusignan, b. c.1150; married Sibylla around Easter (20 Apr) 1180."),
    M("Renaud of_Chatillon", "notable", 55, G, conf="estimate", note="Reynald of Chatillon, lord of Oultrejordain, b. c.1125."),
    M("Balian of_Ibelin", "notable", 37, G, conf="estimate", note="Balian of Ibelin, b. c.1143."),
    M("Maria_Komnene", "record", 26, g="female", conf="estimate", note="Maria Komnene, Amalric's widow and Isabella's mother, Balian's wife from 1177."),
    M("Joscelin of_Courtenay", "notable", 40, G, conf="estimate", note="Joscelin III of Courtenay, seneschal, the king's uncle."),
    M("Amaury of_Jerusalem", "dead", 38, dead=6, note="Amalric I, d. 11 Jul 1174."),
    M("Agnes", "record", 44, g="female", conf="estimate", note="Agnes of Courtenay, the king's mother."),
    M("Sibylle", "record", 20, g="female", conf="estimate", note="Sibylla, b. c.1160."),
    M("Isabelle", "child", 8, g="female", note="Isabella, b. 1172 (daughter of Maria Komnene)."),
    M("Guillaume of_Montferrat", "dead", 30, dead=3, conf="estimate", note="William Longsword of Montferrat, d. 1177. GAME DEVICE: dynasty surname in descr_strat; shown as Guillaume Longue-Epee via dlva_family_names.nut."),
    M("Baudouin of_Montferrat", "child", 2, conf="estimate", note="Baldwin V, b. 1177."),
], [
    ("Amaury of_Jerusalem", "Agnes", "Baldwin of_Jerusalem", "Sibylle", "Isabelle"),
    ("Guillaume of_Montferrat", "Sibylle", "Baudouin of_Montferrat"),
    ("Balian of_Ibelin", "Maria_Komnene"),
], notes="HOLD: whether Guy and Sibylla were already married on 14 April is unsettled. Guy is an unlinked notable because Sibylla can appear as wife in only one relative line; her first husband carries Baldwin V."),

"tripoli": F([
    M("Raymond of_Tripoli", "leader", 40, "leader", note="Raymond III, b. 1140."),
    M("Hugues of_Tiberias", "notable", 30, C, conf="estimate", note="Hugh of Saint-Omer, Raymond's stepson."),
    M("Eschive", "record", 45, g="female", conf="estimate", note="Eschiva of Bures, Princess of Galilee."),
], [("Raymond of_Tripoli", "Eschive")], city=(2942, 826)),

"antioch": F([
    M("Bohemond the_Stammerer", "leader", 32, "leader", conf="estimate", note="Bohemond III, b. c.1148."),
    M("Theodora", "record", 25, g="female", conf="estimate", note="Theodora Komnene, Bohemond's wife in 1180; he repudiates her after Manuel's death."),
    M("Renaud Masoir", "notable", 60, "xy:2935,849", conf="estimate", note="Rainald II Masoir, lord of Margat c.1140-c.1185, attested as constable of Antioch in 1179; birth unknown. Not kin."),
    M("Raymond of_Antioch", "child", 11, conf="estimate", note="Raymond IV, b. c.1169."),
    M("Bohemond of_Antioch", "child", 8, conf="estimate", note="Bohemond IV, b. c.1172."),
], [("Bohemond the_Stammerer", "Theodora", "Raymond of_Antioch", "Bohemond of_Antioch")],
   notes="The line shows his living wife Theodora; the boys' mother was Orgueilleuse (one wife per father line). No adult male kin; the constable Rainald Masoir is an adopted notable so Antioch survives one death. Raymond comes of age c.1185."),

"venice": F([
    M("Orio Mastropiero", "leader", 70, "leader", conf="estimate", note="Doge Orio Mastropiero, 1178-1192 (not a Malipiero); birth unknown, age is a guess."),
    M("Enrico Dandolo", "notable", 73, G, conf="estimate", note="Enrico Dandolo, b. c.1107, envoy; doge 1192."),
    M("Pietro Ziani", "notable", 26, G, conf="estimate", note="Pietro Ziani, son of Doge Sebastiano, b. c.1154."),
], notes="A republic: notables stand in for a dynasty."),

"papal_states": F([
    M("Alexander_III", "leader", 77, "leader", conf="estimate", note="Pope Alexander III, b. c.1100-05."),
    M("Ubaldo Allucingoli", "notable", 67, G, conf="estimate", note="Cardinal bishop of Ostia; Pope Lucius III 1181. No secure birth date; the 1110s are favoured."),
    M("Alberto de_Morra", "notable", 70, C, conf="estimate", note="Cardinal chancellor; Pope Gregory VIII 1187."),
    M("Giacinto Bobone", "notable", 74, C, note="Cardinal deacon, b. 1106; Pope Celestine III 1191."),
    M("Paolo Scolari", "notable", 50, "general:Benedictus XI", conf="estimate", note="Cardinal; Pope Clement III 1187."),
], notes="Future popes stand in as the curia."),

"flanders": F([
    M("Philippe of_Alsace", "leader", 37, "leader", conf="estimate", note="Philip of Alsace, b. 1142/43; childless."),
    M("Baudouin of_Hainaut", "heir", 30, G, note="Baldwin V of Hainaut, b. 1150; with his wife Margaret, recognised as Philip's heir in 1177; inherits Flanders 1191."),
    M("Thierry of_Alsace", "dead", 68, dead=12, conf="estimate", note="Thierry of Alsace, d. 1168."),
    M("Sibylle", "dead", 53, g="female", dead=15, conf="estimate", note="Sibylla of Anjou, d. 1165."),
    M("Elisabeth", "record", 37, g="female", conf="estimate", note="Elisabeth of Vermandois, Philip's wife."),
    M("Marguerite", "record", 35, g="female", conf="estimate", note="Margaret of Alsace, b. 1145, Baldwin's wife."),
    M("Isabelle", "child", 10, g="female", note="Isabella of Hainaut, b. 5 Apr 1170; marries Philip II 28 Apr 1180."),
    M("Baudouin the_Younger", "child", 7, note="Baldwin VI, b. Jul 1172."),
    # dropped 3 Dec 2026: Philippe of_Namur (the engine drops a fifth child in a relative line).
    M("Yolande", "child", 6, g="female", conf="estimate", note="Yolanda, b. c.1174/75; set a year older than Philip (b. 1175) because the engine needs strictly decreasing sibling ages."),
    M("Henri of_Hainaut", "child", 4, conf="estimate", note="Henry, later Latin emperor, b. c.1176."),
], [
    ("Thierry of_Alsace", "Sibylle", "Philippe of_Alsace", "Marguerite"),
    ("Philippe of_Alsace", "Elisabeth"),
    ("Baudouin of_Hainaut", "Marguerite", "Isabelle", "Baudouin the_Younger", "Yolande", "Henri of_Hainaut"),
], leader_xy=(2377, 1122), notes="Margaret appears as daughter of Thierry and wife of Baldwin, matching CA's in-law pattern. Philip starts in Flanders so Liege can pass to the Empire."),

"brittany": F([
    M("Geoffroy Plantagenet", "leader", 21, "leader", note="Geoffrey, son of Henry II, b. 23 Sep 1158; marries Constance Jul 1181."),
    M("Raoul of_Fougeres", "notable", 55, G, conf="estimate", note="Raoul II de Fougeres, leading Breton baron."),
    M("Constance", "record", 19, g="female", note="Constance, Duchess of Brittany, b. 1161; betrothed to Geoffrey."),
], [("Geoffroy Plantagenet", "Constance")], notes="GAME DEVICE: Constance was only betrothed in 1180 (married 1181) but is linked as wife."),

"toulouse": F([
    M("Raimon of_Saint-Gilles", "leader", 46, "leader", note="Raymond V, b. 1134."),
    M("Raimon of_Toulouse", "heir", 23, C, note="Raymond VI, b. 27 Oct 1156."),
    M("Alberic Taillefer", "family", 22, C, conf="estimate", note="Alberic Taillefer, b. c.1157, d. 1183."),
    M("Constance", "record", 54, g="female", conf="estimate", note="Constance of France, separated 1165."),
    M("Baudouin of_Toulouse", "child", 15, conf="estimate", note="Baldwin, b. 1165."),
    M("Beatritz", "record", 20, g="female", conf="estimate", note="Beatrice of Beziers, Raymond VI's wife (married 1176-79)."),
], [("Raimon of_Saint-Gilles", "Constance", "Raimon of_Toulouse", "Alberic Taillefer", "Baudouin of_Toulouse"), ("Raimon of_Toulouse", "Beatritz")]),

"novgorod": F([
    M("Mstislav Rostislavich", "leader", 37, "leader", conf="estimate", note="Mstislav the Brave, prince of Novgorod 1179-80, died 13/14 Jun 1180."),
    M("Davyd Rostislavich", "heir", 40, G, note="David of Smolensk, Mstislav's brother, b. 1140."),
    M("Ryurik Rostislavich", "family", 39, C, conf="estimate", note="Ryurik, Mstislav's brother."),
    M("Rostislav Rostislavich", "dead", 57, dead=13, conf="estimate", note="Rostislav I of Kiev, d. 1167. GAME DEVICE: dynasty surname in descr_strat; shown as Rostislav Mstislavich via dlva_family_names.nut."),
    M("Rostislavna", "dead", 50, g="female", dead=20, conf="generic", note="Rostislav's wife is not attested by name; placeholder."),
    M("Mstislav Mstislavich", "child", 4, conf="estimate", note="Mstislav the Bold, birth estimated."),
    M("Glebovna", "record", 30, g="female", conf="estimate", note="Mstislav's wife, daughter of Gleb of Ryazan; given name unknown."),
], [
    ("Rostislav Rostislavich", "Rostislavna", "Mstislav Rostislavich", "Davyd Rostislavich", "Ryurik Rostislavich"),
    ("Mstislav Rostislavich", "Glebovna", "Mstislav Mstislavich"),
], notes="GAME DIVERGENCE: Mstislav died 14 Jun 1180 and Novgorod installed Vladimir Svyatoslavich (Kyiv tree) on 17 Aug; David is heir here only so the faction survives."),

"almohads": F([
    M("Yusuf ibn_Abd_al-Mumin", "leader", 43, "leader", conf="estimate", note="Caliph Abu Yaqub Yusuf I, b. 1135/38."),
    M("Yaqub ibn_Yusuf", "heir", 20, G, conf="estimate", note="Abu Yusuf Yaqub al-Mansur, b. c.1160."),
    M("Abd_al-Mumin ibn_Ali", "dead", 70, dead=17, conf="estimate", note="Abd al-Mu'min, d. 1163. GAME DEVICE: dynasty surname in descr_strat; shown as Abd al-Mumin via dlva_family_names.nut."),
    M("Zaynab", "dead", 50, g="female", dead=20, conf="estimate", note="Zaynab bint Musa al-Darir, Yusuf's mother (Bennison); death date unknown, the number is a placeholder."),
    M("Sahir", "record", 40, g="female", conf="estimate", note="Sahir, Yaqub's mother (Bennison); age estimated.", was="Sahar"),
], [
    ("Abd_al-Mumin ibn_Ali", "Zaynab", "Yusuf ibn_Abd_al-Mumin"),
    ("Yusuf ibn_Abd_al-Mumin", "Sahir", "Yaqub ibn_Yusuf"),
]),

"abbasids": F([
    M("an-Nasir", "leader", 21, "leader", note="Caliph al-Nasir li-Din Allah, b. 6 Aug 1158; succeeded 30 Mar 1180."),
    M("al-Mustadi", "dead", 38, dead=1, conf="estimate", note="Caliph al-Mustadi, an-Nasir's father, d. 30 Mar 1180 (two weeks before the start)."),
    M("Zumurrud", "record", 40, g="female", conf="estimate", note="Zumurrud Khatun, an-Nasir's mother, d. 1203."),
    M("Khatun", "record", 30, g="female", conf="generic", note="az-Zahir's mother is not identified here; placeholder."),
    M("Muhammad az-Zahir", "child", 5, conf="estimate", note="Muhammad (later Caliph al-Zahir), b. 1174/75 or 1176."),
], [("al-Mustadi", "Zumurrud", "an-Nasir"), ("an-Nasir", "Khatun", "Muhammad az-Zahir")], notes="Single adult."),

"zengids_aleppo": F([
    M("as-Salih_Ismail", "leader", 17, "leader", note="al-Salih Ismail, b. 1163, d. Dec 1181."),
    M("Zengi Imad_ad-Din", "notable", 33, C, conf="estimate", note="Imad al-Din Zengi II of Sinjar, cousin; received Aleppo by exchange 22 May 1182."),
], notes="as-Salih's mother is now Saladin's wife (Ayyubid tree)."),

"zengids_mosul": F([
    M("Ghazi Sayf_ad-Din", "leader", 31, "leader", note="Sayf al-Din Ghazi II, b. 1149, d. 29 Jun 1180. His son Sanjar Shah is not modelled (his mother is unknown)."),
    M("Masud Izz_ad-Din", "heir", 28, G, conf="estimate", note="Izz al-Din Mas'ud, younger brother and successor."),
    M("Mawdud Qutb_ad-Din", "dead", 45, dead=10, conf="estimate", note="Qutb al-Din Mawdud, d. 1170."),
    M("Khatun", "dead", 45, g="female", dead=10, conf="generic", note="Mawdud's wife; placeholder name."),
], [("Mawdud Qutb_ad-Din", "Khatun", "Ghazi Sayf_ad-Din", "Masud Izz_ad-Din")]),

# Dormant slots the regions pass activates. Each needs its settlement handed
# over in the same descr_strat (regions thread) before the leader is valid.
"kyiv": F([
    M("Svyatoslav Vsevolodovich", "leader", 57, "leader", conf="estimate", note="Sviatoslav III, Grand Prince of Kiev 1176-1194, b. c.1123."),
    M("Vsevolod Chermny", "heir", 27, C, conf="estimate", note="Vsevolod the Red, Sviatoslav's son, later Grand Prince; b. c.1153."),
    M("Vladimir Svyatoslavich", "family", 30, C, conf="estimate", note="Vladimir, Sviatoslav's son, prince of Novgorod 1180-81."),
    M("Mariya", "record", 50, g="female", conf="estimate", note="Maria Vasilkovna of Polotsk, Sviatoslav's wife."),
], [("Svyatoslav Vsevolodovich", "Mariya", "Vsevolod Chermny", "Vladimir Svyatoslavich")],
   new_leader=((2749, 1111), "EE Bodyguard"), notes="Ryurik Rostislavich (Novgorod tree) shared Kiev with Sviatoslav from 1181."),

"vladimir": F([
    M("Vsevolod Yurevich", "leader", 25, "leader", note="Vsevolod III Big Nest, Grand Prince of Vladimir 1176-1212, b. 1154."),
    M("Yuri Yurevich", "dead", 67, dead=23, conf="estimate", note="Yuri Dolgorukiy, d. 15 May 1157. GAME DEVICE: dynasty surname in descr_strat; shown as Yuri Dolgorukiy via dlva_family_names.nut."),
    M("Olga", "dead", 40, g="female", dead=15, conf="estimate", note="Vsevolod's mother; alive in 1162, death unknown (the number is a placeholder); name and Byzantine origin uncertain."),
    M("Mariya", "record", 22, g="female", conf="estimate", note="Maria Shvarnovna, Vsevolod's wife."),
    M("Sbyslava", "child", 1, g="female", conf="estimate", note="Sbyslava, b. 26 Oct 1178 (or 1179)."),
], [
    ("Yuri Yurevich", "Olga", "Vsevolod Yurevich"),
    ("Vsevolod Yurevich", "Mariya", "Sbyslava"),
], new_leader=((2823, 1205), "EE Bodyguard"), notes="Single adult; his sons were born from 1186."),

"cilicia": F([
    M("Ruben Rubenian", "leader", 35, "leader", note="Roupen III, Lord of Armenian Cilicia 1175-1187, b. 1145."),
    M("Levon Rubenian", "heir", 30, C, note="Leo (Levon II), Roupen's brother and successor, b. 1150; king 1198."),
    M("Stepane Rubenian", "dead", 50, dead=18, conf="estimate", note="Stephen, their father, d. 1162; age at death estimated."),
    M("Rita", "record", 55, g="female", conf="estimate", note="Rita of Barbaron, their mother."),
], [("Stepane Rubenian", "Rita", "Ruben Rubenian", "Levon Rubenian")],
   new_leader=((2924, 879), "SE Bodyguard"), notes="Placed at Anazarba. Roupen married Isabella of Toron in 1181."),

"khwarezm": F([
    M("Tekish Khwarazmshah", "leader", 35, "leader", conf="estimate", note="Ala al-Din Tekish, Khwarazm-Shah 1172-1200; birth estimated."),
    M("Sultanshah Khwarazmshah", "family", 33, C, conf="estimate", note="Sultan Shah, Tekish's brother. GAME DIVERGENCE: historically his rival ruling in Khurasan, not a loyal general."),
    M("Il-Arslan Khwarazmshah", "dead", 50, dead=8, conf="estimate", note="Il-Arslan, their father, d. 1172. GAME DEVICE: dynasty surname in descr_strat; shown as Il-Arslan via dlva_family_names.nut."),
    M("Terken", "dead", 45, g="female", dead=6, conf="estimate", note="Terken Khatun, Il-Arslan's wife (a different woman from Tekish's wife of the same title), killed in 1174; age estimated."),
    M("Terken_Khatun", "record", 30, g="female", conf="estimate", note="Terken Khatun of the Qangli, Tekish's wife."),
    M("Muhammad Khwarazmshah", "child", 11, conf="estimate", note="Muhammad II, b. 1169."),
], [
    ("Il-Arslan Khwarazmshah", "Terken", "Tekish Khwarazmshah", "Sultanshah Khwarazmshah"),
    ("Tekish Khwarazmshah", "Terken_Khatun", "Muhammad Khwarazmshah"),
], new_leader=((3248, 957), "ME Bodyguard"), notes="Placed at Kath; Gurganj, the capital, is not a settlement on this map."),

"iceland": F([
    M("Jon Loftsson", "leader", 56, "leader", note="Jon Loftsson of Oddi, b. 1124, the leading chieftain."),
    M("Saemundur Jonsson", "heir", 26, C, note="Saemundur, b. 1154."),
    M("Pall Jonsson", "family", 25, C, note="Pall, b. 1155, later bishop of Skalholt; his whereabouts in April 1180 are not documented."),
    M("Halldora", "record", 50, g="female", conf="estimate", note="Halldora Brandsdottir, Jon's wife (Pall's mother was Ragnheidur)."),
], [("Jon Loftsson", "Halldora", "Saemundur Jonsson", "Pall Jonsson")],
   notes="Iceland had no king; the Oddaverjar stand in as the leading house."),

# Dormant slots woken for 1180 (2 Dec 2026). Lands come from the regions
# thread's owners list (work/claude-regions-20261201/wake/owners-wake.txt);
# each capital already holds the faction's converted garrison generals.
"makuria": F([
    M("Moses Georgios", "leader", 50, "leader", conf="estimate", note="Moses George, King of Makuria (and Alodia), attested c.1155 to c.1190; birth unknown."),
], new_leader=((2921, 541), "ME Bodyguard"),
   notes="Seat: Dongola. No relative of Moses George is documented; Makuria has a single adult."),

"cumans": F([
    M("Konchak Otrokovich", "leader", 40, "leader", conf="estimate", note="Konchak, khan of the Don Cumans, son of Otrok and grandson of Sharukan; active 1170s to c.1203; birth estimated."),
    M("Gzak Burnovich", "notable", 45, C, conf="estimate", note="Gzak (Kza), khan, Konchak's ally in the 1185 campaign against Igor of Novgorod-Seversk; an allied khan, not kin."),
    M("Kobyak Karlievich", "notable", 45, C, conf="estimate", note="Kobyak, khan of the Dnieper Cumans, captured by the Rus in 1184; an allied khan, not kin."),
], new_leader=((2831, 1101), "ME Bodyguard"),
   notes="Seat: Sharukan, the town of Konchak's grandfather. The Cumans were a confederation of hordes, not one state; the other khans stand in as notables. Konchak's son Yuri and daughter Svoboda are not modelled (birth years unknown)."),

"hejaz": F([
    M("Mukthir ibn_Isa", "leader", 40, "leader", conf="estimate", note="Mukthir ibn Isa, Hashemite Sharif of Mecca 1176-1189 (and again later); birth estimated."),
    M("Daud ibn_Isa", "family", 45, C, conf="estimate", note="Daud ibn Isa, his brother, sharif 1175-76 and again from 1189; birth estimated."),
    M("Qasim ibn_Muhanna", "notable", 50, "general:Youssef", conf="estimate", note="Qasim ibn Muhanna al-Husayni, Emir of Medina, who joined Saladin's campaigns; a separate Husaynid house, not kin."),
    M("Isa ibn_Fulayta", "dead", 60, dead=5, conf="estimate", note="Isa ibn Fulayta, Sharif of Mecca, their father, d. 1175; age at death estimated."),
    M("Sharifa", "dead", 55, g="female", dead=10, conf="generic", note="Isa's wife is not identified; placeholder name and invented death date, needed only to link the brothers."),
], [("Isa ibn_Fulayta", "Sharifa", "Mukthir ibn_Isa", "Daud ibn_Isa")],
   new_leader=((3053, 600), "ME Bodyguard"),
   notes="Seat: Mecca. The sharifs acknowledged Ayyubid suzerainty. Medina had its own Husaynid emir, shown as a notable."),

"persians": F([
    M("Muhammad Jahan_Pahlavan", "leader", 45, "leader", conf="estimate", note="Muhammad Jahan Pahlavan, Eldiguzid atabeg 1175-1186, ruling at Hamadan for the Seljuk sultan Toghrul III; birth estimated."),
    M("Uthman Qizil_Arslan", "family", 40, C, conf="estimate", note="Uthman Qizil Arslan, his brother, governor of Azerbaijan, atabeg 1186-1191; birth estimated."),
    M("Eldiguz", "dead", 75, dead=5, conf="estimate", note="Shams al-Din Eldiguz, founder of the atabegate, d. 1175; birth estimated."),
    M("Mumina_Khatun", "dead", 60, g="female", dead=5, conf="estimate", note="Mu'mina Khatun, widow of Sultan Toghrul II and Eldiguz's wife, mother of the brothers, d. c.1175/76; age estimated."),
    M("Inanj_Khatun", "record", 30, g="female", conf="estimate", note="Inanj Khatun, daughter of Inanj of Rayy, Jahan Pahlavan's wife; birth estimated."),
    M("Qutlugh_Inanj", "child", 12, conf="estimate", note="Qutlugh Inanj, Jahan Pahlavan's son by Inanj Khatun; birth estimated."),
], [
    ("Eldiguz", "Mumina_Khatun", "Muhammad Jahan_Pahlavan", "Uthman Qizil_Arslan"),
    ("Muhammad Jahan_Pahlavan", "Inanj_Khatun", "Qutlugh_Inanj"),
], new_leader=((3124, 836), "ME Bodyguard"),
   notes="GAME DEVICE: the slot carries the Seljuk sultanate of Persian Iraq as actually run by the Eldiguzid atabegs. Sultan Toghrul III (b. c.1168/69, sultan 1176-1194) is a minor and not of this family, so he is not modelled. Pahlavan's son Abu Bakr (by a slave mother) is omitted."),

"berbers": F([
    M("Ishaq ibn_Ghaniya", "leader", 55, "leader", conf="estimate", note="Ishaq ibn Muhammad ibn Ghaniya, Almoravid emir of Mallorca c.1155/56-1183/84; birth estimated."),
    M("Muhammad ibn_Ishaq", "heir", 25, C, conf="estimate", note="Muhammad, Ishaq's son, emir from 1184; birth estimated."),
    M("Ali ibn_Ishaq", "family", 24, "general:Adil", conf="estimate", note="Ali ibn Ghaniya, Ishaq's son, who invaded Ifriqiya in 1184, d. 1187/88; birth estimated."),
    M("Yahya ibn_Ishaq", "child", 14, conf="estimate", note="Yahya ibn Ghaniya, Ishaq's son, fought the Almohads until c.1237; birth estimated."),
    M("Bahiyya", "record", 45, g="female", conf="generic", note="Ishaq's wife is not identified; placeholder name."),
], [("Ishaq ibn_Ghaniya", "Bahiyya", "Muhammad ibn_Ishaq", "Ali ibn_Ishaq", "Yahya ibn_Ishaq")],
   new_leader=((2431, 920), "ME Bodyguard"),
   notes="The Berbers slot carries the Banu Ghaniya of the Balearics, the last Almoravids, chosen over undocumented Saharan communities. Seat: Madina Mayurqa (Palma)."),
}

# Factions with no documented 1180 ruler (or communes not yet researched):
# keep the leader, add a generic adult kinsman and family from the faction's
# own name list so a single death does not end the faction.
GENERIC = [
    "lithuania", "lombard_league", "genoa", "pisa", "florence", "siena", "mayans",
    "cahokia", "caddo_communities", "ancestral_wichita_communities", "ancestral_pawnee_communities",
    "ancestral_pueblo_communities", "iroquoian_communities", "mikmaq_communities", "abenaki_communities",
    "taino_chiefdoms", "timucua_communities", "cree_communities", "ancestral_anishinaabe_communities",
    "ottawa_valley_communities", "ancestral_innu_communities", "northern_plains_communities",
    "upper_mississippi_communities", "cundiboyacense_communities", "sierra_nevada_communities",
    "sinu_san_jorge_chiefdoms", "marajoara_chiefdoms",
]
GENERIC_CITY = {"genoa": (2494, 1006)}
GENERIC_LEADER_XY = {"lithuania": (2620, 1185)}  # out of Konigsberg (Wizna), which passes to Poland


def name_lists(path: Path):
    t = path.read_text(encoding="latin-1").replace("\r\n", "\n")
    out = {}
    cur = sec = None
    for l in t.split("\n"):
        m = re.match(r"^faction:\s*(\S+)", l)
        if m:
            cur = m.group(1).lower(); sec = None
            out.setdefault(cur, {"characters": [], "women": []})
            continue
        m = re.match(r"^\s*(characters|surnames|women|settlements)\s*$", l)
        if m:
            sec = m.group(1); continue
        if cur and sec in ("characters", "women"):
            s = l.strip()
            if s and not s.startswith(";") and re.match(r"^[A-Za-z][A-Za-z0-9_'\-]*$", s) and s not in out[cur][sec]:
                out[cur][sec].append(s)
    return out


def generic_family(fac, lists, leader_name, taken=()):
    ch = [n for n in lists[fac]["characters"] if n != leader_name and n not in taken]
    wo = lists[fac]["women"]
    if len(ch) < 2 or not wo:
        raise SystemExit(f"{fac}: not enough names in descr_names for a generic family")
    leader_name = leader_name
    return F([
        M(leader_name, "leader", 35, "leader", conf="generic", note="Existing placeholder leader kept; no documented 1180 ruler in this data."),
        M(ch[0], "family", 30, C, conf="generic", note="Generic adult kinsman so the faction survives one death."),
        M(ch[-1], "child", 8, conf="generic"),
        M(wo[0], "record", 32, g="female", conf="generic"),
        M(ch[1] if ch[1] != ch[0] else ch[2], "dead", 60, dead=10, conf="generic"),
        M(wo[-1], "dead", 55, g="female", dead=12, conf="generic"),
    ], [
        (ch[1] if ch[1] != ch[0] else ch[2], wo[-1], leader_name, ch[0]),
        (leader_name, wo[0], ch[-1]),
    ], status="generic", city=GENERIC_CITY.get(fac), leader_xy=GENERIC_LEADER_XY.get(fac),
       notes="Generic: names from the faction's own list. Replace with documented people when research exists.")


ROLE_LABEL = {"leader": "Ruler", "heir": "Heir (on map)", "family": "Family (on map)", "notable": "Notable (on map)",
              "child": "Child (off map)", "record": "Off map", "dead": "Deceased (link only)"}


def show(name):
    return name.replace("_", " ")


def render_review(data):
    out = ["# 1180 royal families and notables: review list", "",
           "Generated from FAMILIES.json by build_families.py. Ages as of 14 April 1180. "
           "'est.' marks an estimated birth year or a relationship inferred from incomplete sources; "
           "'generic' marks a name from the faction's own name list where no individual is documented.", ""]
    hist = {f: v for f, v in data["factions"].items() if v["status"] == "historical"}
    gen = [f for f, v in data["factions"].items() if v["status"] == "generic"]
    for fac, v in hist.items():
        out.append(f"## {fac}")
        out.append("")
        for m in v["members"]:
            tag = {"estimate": " (est.)", "generic": " (generic)"}.get(m["confidence"], "")
            age = f"age {m['age']}" + (f", died {m['dead_years']} yrs ago" if m["role"] == "dead" else "")
            out.append(f"- **{show(m['name'])}**, {ROLE_LABEL[m['role']]}, {age}{tag}. {m.get('note', '')}".rstrip())
        if v.get("notes"):
            out += ["", f"Note: {v['notes']}"]
        out.append("")
    out += ["## Generic families (no documented 1180 ruler in this data)", "",
            "Each keeps its current leader and gains an adult kinsman, a wife and a child named from its own list: "
            + ", ".join(gen) + ".", ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--descr-names", required=True, type=Path)
    ap.add_argument("--strat", required=True, type=Path, help="descr_strat used to read current placeholder leader names")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--review", type=Path, help="also write a readable REVIEW.md")
    a = ap.parse_args()
    lists = name_lists(a.descr_names)
    strat = a.strat.read_text(encoding="latin-1").replace("\r\n", "\n")
    leaders = {}
    taken = {}
    cur = None
    for l in strat.split("\n"):
        m = re.match(r"^faction\s+(\w+)", l)
        if m:
            cur = m.group(1)
        t = re.match(r"^character\s+([^,]+),", l)
        if t and cur:
            taken.setdefault(cur, set()).add(t.group(1).strip())
        m = re.match(r"^character\s+([^,]+), named character,.*\bleader\b", l)
        if m and cur:
            leaders[cur] = m.group(1).strip()
    fams = dict(FACTIONS)
    for fac in GENERIC:
        fams[fac] = generic_family(fac, lists, leaders[fac], taken.get(fac, ()))
    data = {
        "schema": "dlva-royal-families/1",
        "as_of": "1180-04-14",
        "built_by": "campaigns/royal-families-1180/build_families.py",
        "display": {},
        "factions": fams,
    }
    a.out.write_text(json.dumps(data, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
    if a.review:
        a.review.write_text(render_review(data), encoding="utf-8")
    print(f"wrote {len(fams)} factions -> {a.out}")


if __name__ == "__main__":
    main()
