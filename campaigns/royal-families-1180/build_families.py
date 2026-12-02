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


def M(name, role, age, place=None, g="male", dead=None, conf="attested", note=""):
    d = {"name": name, "role": role, "gender": g, "age": age, "confidence": conf}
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
    M("Renier Monferratos", "heir", 17, G, note="Renier of Montferrat, b. 1162, married Maria Porphyrogenita Feb 1180 and made Caesar; adult heir so the empire survives Manuel. Historically Alexios II succeeded under regency."),
    M("Andronikos Kontostephanos", "notable", 48, G, conf="estimate", note="Megas doux, Manuel's leading admiral and general; b. c.1132."),
    M("Ioannis Komnenos", "dead", 55, dead=37, note="John II, Manuel's father, d. 1143."),
    M("Eirini", "dead", 46, g="female", dead=46, note="Piroska/Eirene of Hungary, d. 1134."),
    M("Maria", "record", 35, g="female", note="Maria of Antioch, empress, b. 1145."),
    M("Aleksios Komnenos", "child", 10, note="Alexios II, b. 14 Sep 1169, co-emperor; married Agnes-Anna of France 2 Mar 1180 (she is 9 and omitted)."),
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
    M("Louis the_Fat", "dead", 56, dead=43, conf="estimate", note="Louis VI, d. 1 Aug 1137."),
    M("Adelaide", "dead", 62, g="female", dead=26, conf="estimate", note="Adelaide of Maurienne, d. 1154."),
    M("Adele", "record", 40, g="female", conf="estimate", note="Adela of Champagne, queen, b. c.1140."),
    M("Philippe Capet", "child", 14, note="Philip II, b. 21 Aug 1165, crowned co-king 1 Nov 1179; marries Isabella of Hainaut 28 Apr 1180. Comes of age Aug 1181."),
], [
    ("Louis the_Fat", "Adelaide", "Louis the_Young", "Robert of_Dreux", "Pierre of_Courtenay"),
    ("Louis the_Young", "Adele", "Philippe Capet"),
], notes="Philip is 14, so an uncle holds the crown if Louis dies before Philip turns 16. No explicit heir is set so the engine picks the eldest adult."),

"holy_roman_empire": F([
    M("Friedrich Barbarossa", "leader", 57, "leader", note="Frederick I, b. Dec 1122."),
    M("Konrad von_Staufen", "family", 45, G, conf="estimate", note="Conrad, Count Palatine of the Rhine, Frederick's half-brother, b. c.1135."),
    M("Otto von_Wittelsbach", "notable", 63, G, conf="estimate", note="Otto of Wittelsbach, b. c.1117, enfeoffed with Bavaria Sep 1180."),
    M("Bernhard von_Anhalt", "notable", 40, G, note="Bernhard of Anhalt, b. 1140, enfeoffed with Saxony Apr 1180."),
    M("Friedrich der_Einaeugige", "dead", 57, dead=33, conf="estimate", note="Frederick II of Swabia, d. 1147."),
    M("Judith", "dead", 30, g="female", dead=50, conf="estimate", note="Judith of Bavaria, d. c.1130."),
    M("Beatrix", "record", 37, g="female", conf="estimate", note="Beatrice of Burgundy, empress, b. c.1143."),
    M("Heinrich von_Staufen", "child", 14, note="Henry VI, b. Nov 1165, King of the Romans since 1169."),
    M("Friedrich von_Schwaben", "child", 13, note="Frederick VI of Swabia, b. Feb 1167."),
    M("Otto von_Staufen", "child", 9, conf="estimate", note="Otto, later Count of Burgundy, b. 1170."),
    M("Konrad von_Rothenburg", "child", 8, note="Conrad, b. Feb 1172."),
    M("Philipp von_Schwaben", "child", 3, conf="estimate", note="Philip of Swabia, b. 1177."),
], [
    ("Friedrich der_Einaeugige", "Judith", "Friedrich Barbarossa", "Konrad von_Staufen"),
    ("Friedrich Barbarossa", "Beatrix", "Heinrich von_Staufen", "Friedrich von_Schwaben", "Otto von_Staufen", "Konrad von_Rothenburg", "Philipp von_Schwaben"),
], notes="Conrad's mother was Agnes of Saarbruecken, not Judith (one wife per father line). Henry the Lion, deposed Jan 1180, is not modelled."),

"hungary": F([
    M("Bela Arpad", "leader", 32, "leader", conf="estimate", note="Bela III, b. c.1148."),
    M("Geza Arpad", "family", 28, G, conf="estimate", note="Geza, Bela's brother, b. after 1150; imprisoned by Bela 1177-1189."),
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
    M("Margaritone of_Brindisi", "notable", 31, G, conf="estimate", note="Margaritus of Brindisi, admiral, b. c.1149."),
    M("Ruggero of_Sicily", "dead", 58, dead=26, note="Roger II, d. 26 Feb 1154."),
    M("Elvira", "dead", 35, g="female", dead=45, conf="estimate", note="Elvira of Castile, d. 1135."),
    M("Ruggero of_Apulia", "dead", 30, dead=32, conf="estimate", note="Roger III, Duke of Apulia, d. 1148, Tancred's father."),
    M("Guglielmo the_Bad", "dead", 46, dead=14, conf="estimate", note="William I, d. 7 May 1166."),
    M("Margherita", "record", 45, g="female", conf="estimate", note="Margaret of Navarre, queen mother, b. c.1135."),
    M("Costanza", "record", 25, g="female", note="Constance, Roger II's daughter, b. 2 Nov 1154; marries Henry VI 1186."),
    M("Emma", "dead", 30, g="female", dead=30, conf="estimate", note="Emma of Lecce, Tancred's mother; death date unknown."),
    M("Giovanna", "record", 14, g="female", note="Joan of England, queen, b. Oct 1165, married 1177."),
], [
    ("Ruggero of_Sicily", "Elvira", "Ruggero of_Apulia", "Guglielmo the_Bad", "Costanza"),
    ("Ruggero of_Apulia", "Emma", "Tancredi of_Lecce"),
    ("Guglielmo the_Bad", "Margherita", "Guglielmo of_Hauteville"),
    ("Guglielmo of_Hauteville", "Giovanna"),
], notes="Constance's mother was Beatrice of Rethel, not Elvira. Tancred was illegitimate."),

"aragon": F([
    M("Alfonso of_Aragon", "leader", 23, "leader", note="Alfonso II, b. Mar 1157."),
    M("Ramon Berenguer", "family", 22, G, conf="estimate", note="Ramon Berenguer III of Provence, Alfonso's brother, b. c.1158; killed 1181."),
    M("Sancho of_Aragon", "family", 19, G, conf="estimate", note="Sancho, Alfonso's brother, b. c.1161."),
    M("Ramon Berenguer_IV", "dead", 48, dead=18, conf="estimate", note="Ramon Berenguer IV of Barcelona, d. Aug 1162."),
    M("Petronila", "dead", 37, g="female", dead=7, note="Petronilla of Aragon, d. 15 Oct 1173."),
    M("Sancha", "record", 25, g="female", conf="estimate", note="Sancha of Castile, queen, b. 1154/55."),
    M("Pedro of_Aragon", "child", 1, conf="estimate", note="Peter II, b. 1178."),
], [
    ("Ramon Berenguer_IV", "Petronila", "Alfonso of_Aragon", "Ramon Berenguer", "Sancho of_Aragon"),
    ("Alfonso of_Aragon", "Sancha", "Pedro of_Aragon"),
]),

"castile": F([
    M("Alfonso of_Castile", "leader", 24, "leader", note="Alfonso VIII, b. 11 Nov 1155."),
    M("Pedro Manrique_de_Lara", "notable", 40, G, conf="estimate", note="Pedro Manrique de Lara, lord of Molina; birth c.1140 estimated."),
    M("Diego Lopez_de_Haro", "notable", 28, G, conf="estimate", note="Diego Lopez II de Haro, b. c.1152."),
    M("Leonor", "record", 17, g="female", note="Eleanor of England, queen, b. 13 Oct 1162."),
], [("Alfonso of_Castile", "Leonor")],
   notes="Alfonso had no adult male kin in 1180; two leading magnates stand in as adopted members so Castile cannot die with him."),

"leon": F([
    M("Fernando of_Leon", "leader", 42, "leader", conf="estimate", note="Ferdinand II, b. 1137; widowed 7 Feb 1180."),
    M("Fernando Rodriguez_de_Castro", "notable", 55, G, conf="estimate", note="Fernando Rodriguez de Castro 'el Castellano', d. 1185."),
    M("Urraca", "record", 31, g="female", conf="estimate", note="Urraca of Portugal, b. c.1148/51; marriage annulled 1175."),
    M("Alfonso of_Leon", "child", 8, note="Alfonso IX, b. 15 Aug 1171."),
], [("Fernando of_Leon", "Urraca", "Alfonso of_Leon")]),

"portugal": F([
    M("Afonso Henriques", "leader", 70, "leader", conf="estimate", note="Afonso I, b. c.1109."),
    M("Sancho of_Portugal", "heir", 25, C, note="Sancho I, b. 11 Nov 1154, co-ruling."),
    M("Mafalda", "dead", 32, g="female", dead=22, conf="estimate", note="Mafalda of Savoy, d. 1157/58."),
    M("Teresa", "record", 23, g="female", conf="estimate", note="Teresa (Matilda), b. 1157; marries Philip of Flanders 1184."),
    M("Dulce", "record", 20, g="female", conf="estimate", note="Dulce of Aragon, b. 1160, Sancho's wife."),
], [
    ("Afonso Henriques", "Mafalda", "Sancho of_Portugal", "Teresa"),
    ("Sancho of_Portugal", "Dulce"),
], city=(2263, 905), notes="The leader stands in the field; Sancho starts in Lisbon."),

"navarre": F([
    M("Sancho the_Wise", "leader", 47, "leader", note="Sancho VI, b. 21 Apr 1132."),
    M("Sancho the_Strong", "heir", 25, G, note="Sancho VII, b. 17 Apr 1154."),
    M("Fernando of_Navarre", "family", 20, C, conf="estimate", note="Ferdinand, Sancho VI's son, d. 1207; birth estimated."),
    M("Sancha", "dead", 40, g="female", dead=1, conf="estimate", note="Sancha of Castile, d. Aug 1179."),
    M("Berenguela", "record", 15, g="female", conf="estimate", note="Berengaria, b. c.1165."),
    M("Blanca", "child", 3, g="female", conf="estimate", note="Blanche, b. c.1177."),
], [("Sancho the_Wise", "Sancha", "Sancho the_Strong", "Fernando of_Navarre", "Berenguela", "Blanca")]),

"scotland": F([
    M("William Dunkeld", "leader", 37, "leader", conf="estimate", note="William I the Lion, b. c.1142; unmarried until 1186."),
    M("David Dunkeld", "heir", 27, G, conf="estimate", note="David, Earl of Huntingdon, b. 1152."),
    M("Henry of_Northumbria", "dead", 38, dead=28, conf="estimate", note="Henry, Earl of Northumbria, d. 1152."),
    M("Ada", "dead", 58, g="female", dead=2, conf="estimate", note="Ada de Warenne, d. 1178."),
], [("Henry of_Northumbria", "Ada", "William Dunkeld", "David Dunkeld")],
   leader_xy=(2262, 1201), notes="William starts in Edinburgh (Lothian) so Lerwick can pass to Norway."),

"wales": F([
    M("Rhys ap_Gruffydd", "leader", 48, "leader", note="The Lord Rhys of Deheubarth, b. 1132."),
    M("Gruffydd ap_Rhys", "heir", 28, G, conf="estimate", note="Gruffydd ap Rhys, Rhys's chosen heir; birth estimated."),
    M("Hywel Sais", "family", 30, C, conf="estimate", note="Hywel Sais, son of Rhys; birth estimated."),
    M("Dafydd ab_Owain", "notable", 35, "general:Brockwell", conf="estimate", note="Dafydd ab Owain, ruler of Gwynedd, b. c.1145."),
    M("Gwenllian", "record", 40, g="female", conf="estimate", note="Gwenllian ferch Madog of Powys, Rhys's wife."),
], [("Rhys ap_Gruffydd", "Gwenllian", "Gruffydd ap_Rhys", "Hywel Sais")],
   notes="Gwenllian was not the mother of all Rhys's sons."),

"ireland": F([
    M("Ruaidhri Ua_Conchobhair", "leader", 64, "leader", conf="estimate", note="Rory O'Connor, High King, b. c.1116; abdicated 1183."),
    M("Conchobhar Maenmaige", "heir", 30, G, conf="estimate", note="Conchobar Maenmaige, Rory's son; birth estimated."),
    M("Cathal Crobhdhearg", "family", 27, G, conf="estimate", note="Cathal Crobderg, Rory's half-brother, b. 1153."),
    M("Domhnall Ua_Briain", "notable", 40, G, conf="estimate", note="Domnall Mor Ua Briain, King of Thomond."),
    M("Diarmaid Mac_Carthaigh", "notable", 50, G, conf="estimate", note="Diarmait Mac Carthaig, King of Desmond."),
    M("Toirdhealbhach Ua_Conchobhair", "dead", 68, dead=24, note="Turlough O'Connor, d. 1156."),
    M("Tailtiu", "dead", 50, g="female", dead=30, conf="estimate", note="Tailtiu, Turlough's wife; Cathal's mother was another woman."),
    M("Dubhchobhlaigh", "record", 50, g="female", conf="generic", note="Consort name not attested; Rory had several wives."),
], [
    ("Toirdhealbhach Ua_Conchobhair", "Tailtiu", "Ruaidhri Ua_Conchobhair", "Cathal Crobhdhearg"),
    ("Ruaidhri Ua_Conchobhair", "Dubhchobhlaigh", "Conchobhar Maenmaige"),
], leader_xy=(2201, 1157), notes="Rory starts in Connacht, his own kingdom, so Dublin can pass to England."),

"denmark": F([
    M("Valdemar Estridsen", "leader", 49, "leader", note="Valdemar I the Great, b. 14 Jan 1131."),
    M("Knud Estridsen", "heir", 16, G, note="Canute VI, b. 1163, co-king since 1170."),
    M("Absalon Hvide", "notable", 52, G, conf="estimate", note="Absalon, Archbishop of Lund and fleet commander, b. c.1128."),
    M("Esbern Snare", "notable", 53, G, conf="estimate", note="Esbern Snare, Absalon's brother, b. c.1127."),
    M("Sofia", "record", 39, g="female", conf="estimate", note="Sophia of Minsk, queen, b. c.1141."),
    M("Valdemar Sejr", "child", 9, note="Valdemar II, b. 28 Jun 1170."),
], [("Valdemar Estridsen", "Sofia", "Knud Estridsen", "Valdemar Sejr")]),

"norway": F([
    M("Magnus Erlingsson", "leader", 24, "leader", note="Magnus V, b. 1156; king 1161-1184."),
    M("Orm Ivarsson", "notable", 45, G, conf="estimate", note="Orm Ivarsson, Magnus's commander, killed at Fimreite 1184."),
    M("Erling Skakke", "dead", 64, dead=1, conf="estimate", note="Erling Skakke, Magnus's father and regent, killed 19 Jun 1179."),
    M("Kristin", "dead", 45, g="female", dead=2, conf="estimate", note="Kristin Sigurdsdatter, d. 1178."),
], [("Erling Skakke", "Kristin", "Magnus Erlingsson")],
   notes="Sverre Sigurdsson (Birkebeiner pretender) is not modelled here."),

"sweden": F([
    M("Knut Eriksson", "leader", 32, "leader", conf="estimate", note="Knut I, b. before 1150; king 1173-1195/96."),
    M("Birger Brosa", "notable", 40, G, conf="estimate", note="Birger Brosa, jarl 1174-1202."),
    M("Erik the_Saint", "dead", 40, dead=20, conf="estimate", note="Erik IX, d. 18 May 1160."),
    M("Kristina", "dead", 50, g="female", dead=10, conf="estimate", note="Christina Bjornsdotter; death date unknown."),
    M("Cecilia", "record", 25, g="female", conf="estimate", note="Cecilia Johansdotter (name traditional), queen."),
], [
    ("Erik the_Saint", "Kristina", "Knut Eriksson"),
    ("Knut Eriksson", "Cecilia"),
]),

"poland": F([
    M("Kazimierz the_Just", "leader", 42, "leader", note="Casimir II, b. 1138; High Duke since 1177."),
    M("Mieszko the_Old", "family", 54, G, conf="estimate", note="Mieszko III, Casimir's deposed elder brother, b. c.1126."),
    M("Odon Piast", "family", 30, G, conf="estimate", note="Odon, Mieszko's son, b. c.1149/59."),
    M("Boleslaw Wrymouth", "dead", 52, dead=42, note="Boleslaw III, d. 28 Oct 1138."),
    M("Salomea", "dead", 45, g="female", dead=36, conf="estimate", note="Salomea of Berg, d. 1144."),
    M("Elzbieta", "dead", 25, g="female", dead=25, conf="estimate", note="Elisabeth of Hungary, Mieszko's first wife, d. c.1155."),
    M("Helena", "record", 35, g="female", conf="estimate", note="Helen of Znojmo, Casimir's wife."),
], [
    ("Boleslaw Wrymouth", "Salomea", "Mieszko the_Old", "Kazimierz the_Just"),
    ("Mieszko the_Old", "Elzbieta", "Odon Piast"),
    ("Kazimierz the_Just", "Helena"),
]),

"bohemia": F([
    M("Bedrich Premyslid", "leader", 38, "leader", conf="estimate", note="Duke Frederick, b. c.1142, restored 1178."),
    M("Premysl Otakar", "family", 25, G, conf="estimate", note="Ottokar I, Frederick's half-brother, b. c.1155."),
    M("Vladislav Jindrich", "family", 20, G, conf="estimate", note="Vladislaus Henry, half-brother, b. c.1160."),
    M("Konrad Ota", "notable", 44, G, conf="estimate", note="Conrad III Otto of Znojmo, b. c.1136; duke 1189."),
    M("Vladislav II", "dead", 64, dead=6, conf="estimate", note="Vladislaus II, d. 18 Jan 1174."),
    M("Judita", "record", 45, g="female", conf="estimate", note="Judith of Thuringia; alive after 1174, exact death unknown."),
    M("Alzbeta", "record", 36, g="female", conf="estimate", note="Elisabeth of Hungary, Frederick's wife."),
], [
    ("Vladislav II", "Judita", "Bedrich Premyslid", "Premysl Otakar", "Vladislav Jindrich"),
    ("Bedrich Premyslid", "Alzbeta"),
], notes="Frederick's mother was Gertrude of Babenberg, not Judith."),

"serbia": F([
    M("Stefan Nemanja", "leader", 66, "leader", conf="estimate", note="Grand Prince Stefan Nemanja, b. c.1113/14."),
    M("Miroslav Zavidovic", "family", 55, G, conf="estimate", note="Miroslav, Prince of Hum, Nemanja's brother."),
    M("Stracimir Zavidovic", "family", 55, C, conf="estimate", note="Stracimir, Nemanja's brother."),
    M("Zavida", "dead", 60, dead=40, conf="estimate", note="Zavida, Nemanja's father."),
    M("Zavidina", "dead", 60, g="female", dead=40, conf="generic", note="Zavida's wife is not attested; placeholder name."),
    M("Ana", "record", 50, g="female", conf="estimate", note="Ana, Nemanja's wife."),
    M("Vukan Nemanjic", "child", 15, conf="estimate", note="Vukan, b. 1160s."),
    M("Stefan Nemanjic", "child", 15, conf="estimate", note="Stefan the First-Crowned, b. c.1165."),
    M("Rastko Nemanjic", "child", 5, conf="estimate", note="Rastko (Saint Sava), b. 1174/75."),
], [
    ("Zavida", "Zavidina", "Stefan Nemanja", "Miroslav Zavidovic", "Stracimir Zavidovic"),
    ("Stefan Nemanja", "Ana", "Vukan Nemanjic", "Stefan Nemanjic", "Rastko Nemanjic"),
]),

"bosnia": F([
    M("Kulin Ban", "leader", 40, "leader", conf="estimate", note="Ban Kulin, ruled 1180-1204; birth unknown."),
    M("Vojislava", "record", 35, g="female", conf="estimate", note="Vojislava, Kulin's wife."),
    M("Stefan Kulinic", "child", 8, conf="estimate", note="Stefan, Kulin's son and successor; birth unknown."),
], [("Kulin Ban", "Vojislava", "Stefan Kulinic")],
   notes="No adult kinsman is documented; Bosnia still has a single adult."),

"georgia": F([
    M("Giorgi Bagrationi", "leader", 50, "leader", conf="estimate", note="George III, king 1156-1184; birth year unknown."),
    M("Burdukhan", "record", 45, g="female", conf="estimate", note="Burdukhan of Alania, queen."),
    M("Tamar", "record", 20, g="female", conf="estimate", note="Tamar, b. c.1160, co-ruler since 1178 (women cannot lead in this engine)."),
], [("Giorgi Bagrationi", "Burdukhan", "Tamar")],
   notes="No adult male Bagrationi survived in 1180 (Demna was blinded in 1177). Single adult; a magnate notable could be added once researched."),

"rum": F([
    M("Kilij Arslan", "leader", 67, "leader", conf="estimate", note="Kilij Arslan II, b. c.1113."),
    M("Malikshah ibn_Kilij_Arslan", "heir", 35, G, conf="estimate", note="Qutb al-Din Malikshah, lord of Sivas; birth estimated."),
    M("Suleimanshah ibn_Kilij_Arslan", "family", 30, G, conf="estimate", note="Rukn al-Din Suleiman II, lord of Tokat; birth estimated."),
    M("Khatun", "record", 50, g="female", conf="generic", note="Consort not attested by name; placeholder."),
    M("Kaykhusraw ibn_Kilij_Arslan", "child", 15, conf="estimate", note="Kaykhusraw I, the youngest son, b. c.1164-69."),
], [("Kilij Arslan", "Khatun", "Malikshah ibn_Kilij_Arslan", "Suleimanshah ibn_Kilij_Arslan", "Kaykhusraw ibn_Kilij_Arslan")]),

"ayyubids": F([
    M("Salah_ad-Din", "leader", 42, "leader", conf="estimate", note="Saladin, b. 1137/38."),
    M("al-Adil", "family", 35, G, conf="estimate", note="al-Adil, Saladin's brother, governor of Egypt, b. 1145."),
    M("Turan-Shah", "family", 45, G, conf="estimate", note="Turan-Shah, Saladin's brother, died 27 Jun 1180 in Alexandria."),
    M("Taqi_ad-Din", "family", 35, G, conf="estimate", note="Taqi al-Din Umar, Saladin's nephew, lord of Hama."),
    M("Farrukh-Shah", "family", 35, G, conf="estimate", note="Farrukh-Shah, Saladin's nephew, governor of Damascus."),
    M("Najm_ad-Din", "dead", 60, dead=7, conf="estimate", note="Najm al-Din Ayyub, d. 1173."),
    M("Sitt_al-Sham", "dead", 50, g="female", dead=20, conf="generic", note="Ayyub's wife is not attested by name; placeholder (Sitt al-Sham was actually his daughter's name)."),
    M("Shahanshah", "dead", 30, dead=32, conf="estimate", note="Nur al-Dawla Shahanshah, killed 1148, father of Taqi al-Din and Farrukh-Shah."),
    M("Ismat_ad-Din", "record", 40, g="female", conf="estimate", note="Ismat al-Din Khatun, Nur al-Din's widow, married Saladin 1176."),
    M("Sitt_al-Mulk", "dead", 30, g="female", dead=20, conf="generic", note="Shahanshah's wife is not attested; placeholder."),
    M("al-Afdal", "child", 10, conf="estimate", note="al-Afdal Ali, b. 1169/70."),
    M("al-Aziz", "child", 8, conf="estimate", note="al-Aziz Uthman, b. 1171/72."),
    M("az-Zahir", "child", 7, conf="estimate", note="al-Zahir Ghazi, b. 1172/73."),
], [
    ("Najm_ad-Din", "Sitt_al-Sham", "Salah_ad-Din", "Turan-Shah", "al-Adil", "Shahanshah"),
    ("Shahanshah", "Sitt_al-Mulk", "Taqi_ad-Din", "Farrukh-Shah"),
    ("Salah_ad-Din", "Ismat_ad-Din", "al-Afdal", "al-Aziz", "az-Zahir"),
], notes="Ismat al-Din was not the mother of Saladin's sons. Shahanshah is listed as a dead son of Ayyub in the same line."),

"jerusalem": F([
    M("Baldwin of_Jerusalem", "leader", 19, "leader", note="Baldwin IV the Leper, b. 1161."),
    M("Guy of_Lusignan", "notable", 30, G, conf="estimate", note="Guy of Lusignan, b. c.1150; married Sibylla around Easter (20 Apr) 1180."),
    M("Renaud of_Chatillon", "notable", 55, G, conf="estimate", note="Reynald of Chatillon, lord of Oultrejordain, b. c.1125."),
    M("Balian of_Ibelin", "notable", 37, G, conf="estimate", note="Balian of Ibelin, b. c.1143."),
    M("Joscelin of_Courtenay", "notable", 40, G, conf="estimate", note="Joscelin III of Courtenay, seneschal, the king's uncle."),
    M("Amaury of_Jerusalem", "dead", 38, dead=6, note="Amalric I, d. 11 Jul 1174."),
    M("Agnes", "record", 44, g="female", conf="estimate", note="Agnes of Courtenay, the king's mother."),
    M("Sibylle", "record", 20, g="female", conf="estimate", note="Sibylla, b. c.1160."),
    M("Isabelle", "child", 8, g="female", note="Isabella, b. 1172 (daughter of Maria Komnene)."),
    M("Guillaume Longue-Epee", "dead", 30, dead=3, conf="estimate", note="William Longsword of Montferrat, d. 1177."),
    M("Baudouin of_Montferrat", "child", 2, conf="estimate", note="Baldwin V, b. 1177."),
], [
    ("Amaury of_Jerusalem", "Agnes", "Baldwin of_Jerusalem", "Sibylle", "Isabelle"),
    ("Guillaume Longue-Epee", "Sibylle", "Baudouin of_Montferrat"),
], notes="Guy is an unlinked notable because Sibylla can appear as wife in only one relative line; her first husband carries Baldwin V."),

"tripoli": F([
    M("Raymond of_Tripoli", "leader", 40, "leader", note="Raymond III, b. 1140."),
    M("Hugues of_Tiberias", "notable", 30, C, conf="estimate", note="Hugh of Saint-Omer, Raymond's stepson."),
    M("Eschive", "record", 45, g="female", conf="estimate", note="Eschiva of Bures, Princess of Galilee."),
], [("Raymond of_Tripoli", "Eschive")], city=(2942, 826)),

"antioch": F([
    M("Bohemond the_Stammerer", "leader", 32, "leader", conf="estimate", note="Bohemond III, b. c.1148."),
    M("Orgueilleuse", "dead", 25, g="female", dead=5, conf="estimate", note="Orgueilleuse of Harenc, d. c.1175."),
    M("Raymond of_Antioch", "child", 11, conf="estimate", note="Raymond IV, b. c.1169."),
    M("Bohemond of_Antioch", "child", 8, conf="estimate", note="Bohemond IV, b. c.1172."),
], [("Bohemond the_Stammerer", "Orgueilleuse", "Raymond of_Antioch", "Bohemond of_Antioch")],
   notes="No adult male kin; Raymond comes of age c.1185."),

"venice": F([
    M("Orio Mastropiero", "leader", 70, "leader", conf="estimate", note="Doge Orio Mastropiero (Malipiero), 1178-1192; birth unknown."),
    M("Enrico Dandolo", "notable", 73, G, conf="estimate", note="Enrico Dandolo, b. c.1107, envoy; doge 1192."),
    M("Pietro Ziani", "notable", 26, G, conf="estimate", note="Pietro Ziani, son of Doge Sebastiano, b. c.1154."),
], notes="A republic: notables stand in for a dynasty."),

"papal_states": F([
    M("Alexander_III", "leader", 77, "leader", conf="estimate", note="Pope Alexander III, b. c.1100-05."),
    M("Ubaldo Allucingoli", "notable", 83, G, conf="estimate", note="Cardinal bishop of Ostia; Pope Lucius III 1181."),
    M("Alberto de_Morra", "notable", 70, C, conf="estimate", note="Cardinal chancellor; Pope Gregory VIII 1187."),
    M("Giacinto Bobone", "notable", 74, C, note="Cardinal deacon, b. 1106; Pope Celestine III 1191."),
    M("Paolo Scolari", "notable", 50, "general:Benedictus XI", conf="estimate", note="Cardinal; Pope Clement III 1187."),
], notes="Future popes stand in as the curia."),

"flanders": F([
    M("Philippe of_Alsace", "leader", 37, "leader", conf="estimate", note="Philip of Alsace, b. 1142/43; childless."),
    M("Baudouin of_Hainaut", "heir", 30, G, note="Baldwin V of Hainaut, b. 1150, Philip's brother-in-law; inherits Flanders 1191."),
    M("Thierry of_Alsace", "dead", 68, dead=12, conf="estimate", note="Thierry of Alsace, d. 1168."),
    M("Sibylle", "dead", 53, g="female", dead=15, conf="estimate", note="Sibylla of Anjou, d. 1165."),
    M("Elisabeth", "record", 37, g="female", conf="estimate", note="Elisabeth of Vermandois, Philip's wife."),
    M("Marguerite", "record", 35, g="female", conf="estimate", note="Margaret of Alsace, b. 1145, Baldwin's wife."),
    M("Isabelle", "child", 10, g="female", note="Isabella of Hainaut, b. 5 Apr 1170; marries Philip II 28 Apr 1180."),
    M("Baudouin the_Younger", "child", 7, note="Baldwin VI, b. Jul 1172."),
    M("Philippe of_Namur", "child", 4, conf="estimate", note="Philip of Namur, b. 1175."),
], [
    ("Thierry of_Alsace", "Sibylle", "Philippe of_Alsace", "Marguerite"),
    ("Philippe of_Alsace", "Elisabeth"),
    ("Baudouin of_Hainaut", "Marguerite", "Isabelle", "Baudouin the_Younger", "Philippe of_Namur"),
], leader_xy=(2377, 1122), notes="Margaret appears as daughter of Thierry and wife of Baldwin, matching CA's in-law pattern. Philip starts in Flanders so Liege can pass to the Empire."),

"brittany": F([
    M("Geoffroy Plantagenet", "leader", 21, "leader", note="Geoffrey, son of Henry II, b. 23 Sep 1158; marries Constance Jul 1181."),
    M("Raoul of_Fougeres", "notable", 55, G, conf="estimate", note="Raoul II de Fougeres, leading Breton baron."),
    M("Constance", "record", 19, g="female", note="Constance, Duchess of Brittany, b. 1161; betrothed to Geoffrey."),
], [("Geoffroy Plantagenet", "Constance")], notes="Constance is linked as wife a year early."),

"toulouse": F([
    M("Raimon of_Saint-Gilles", "leader", 46, "leader", note="Raymond V, b. 1134."),
    M("Raimon of_Toulouse", "heir", 23, C, note="Raymond VI, b. 27 Oct 1156."),
    M("Alberic Taillefer", "family", 22, C, conf="estimate", note="Alberic Taillefer, b. c.1157, d. 1183."),
    M("Constance", "record", 54, g="female", conf="estimate", note="Constance of France, separated 1165."),
    M("Baudouin of_Toulouse", "child", 15, conf="estimate", note="Baldwin, b. 1165."),
], [("Raimon of_Saint-Gilles", "Constance", "Raimon of_Toulouse", "Alberic Taillefer", "Baudouin of_Toulouse")]),

"novgorod": F([
    M("Mstislav Rostislavich", "leader", 37, "leader", conf="estimate", note="Mstislav the Brave, prince of Novgorod 1179-80, died 13/14 Jun 1180."),
    M("Davyd Rostislavich", "heir", 40, G, note="David of Smolensk, Mstislav's brother, b. 1140."),
    M("Ryurik Rostislavich", "family", 40, C, conf="estimate", note="Ryurik, Mstislav's brother."),
    M("Rostislav Mstislavich", "dead", 57, dead=13, conf="estimate", note="Rostislav I of Kiev, d. 1167."),
    M("Rostislavna", "dead", 50, g="female", dead=20, conf="generic", note="Rostislav's wife is not attested by name; placeholder."),
    M("Mstislav Mstislavich", "child", 4, conf="estimate", note="Mstislav the Bold, birth estimated."),
    M("Glebovna", "record", 30, g="female", conf="estimate", note="Mstislav's wife, daughter of Gleb of Ryazan; given name unknown."),
], [
    ("Rostislav Mstislavich", "Rostislavna", "Mstislav Rostislavich", "Davyd Rostislavich", "Ryurik Rostislavich"),
    ("Mstislav Rostislavich", "Glebovna", "Mstislav Mstislavich"),
], notes="Mstislav dies in June 1180 historically; his brother David is the adult heir."),

"almohads": F([
    M("Yusuf ibn_Abd_al-Mumin", "leader", 43, "leader", conf="estimate", note="Caliph Abu Yaqub Yusuf I, b. 1135/38."),
    M("Yaqub ibn_Yusuf", "heir", 20, G, conf="estimate", note="Abu Yusuf Yaqub al-Mansur, b. c.1160."),
    M("Abd_al-Mumin", "dead", 70, dead=17, conf="estimate", note="Abd al-Mu'min, d. 1163."),
    M("Zaynab", "dead", 50, g="female", dead=20, conf="generic", note="Yusuf's mother is not attested in this data; placeholder."),
    M("Sahar", "record", 40, g="female", conf="generic", note="Yaqub's mother is not attested in this data; placeholder."),
], [
    ("Abd_al-Mumin", "Zaynab", "Yusuf ibn_Abd_al-Mumin"),
    ("Yusuf ibn_Abd_al-Mumin", "Sahar", "Yaqub ibn_Yusuf"),
]),

"abbasids": F([
    M("an-Nasir", "leader", 21, "leader", note="Caliph al-Nasir li-Din Allah, b. 6 Aug 1158; succeeded 30 Mar 1180."),
    M("Zumurrud", "record", 40, g="female", conf="generic", note="Placeholder consort name; the mother of az-Zahir is not given here."),
    M("Muhammad az-Zahir", "child", 4, conf="estimate", note="Muhammad (later Caliph al-Zahir), b. 1176."),
], [("an-Nasir", "Zumurrud", "Muhammad az-Zahir")], notes="Single adult."),

"zengids_aleppo": F([
    M("as-Salih_Ismail", "leader", 17, "leader", note="al-Salih Ismail, b. 1163, d. Dec 1181."),
    M("Zengi Imad_ad-Din", "notable", 33, C, conf="estimate", note="Imad al-Din Zengi II of Sinjar, cousin; took Aleppo 1181."),
], notes="as-Salih's mother is now Saladin's wife (Ayyubid tree)."),

"zengids_mosul": F([
    M("Ghazi Sayf_ad-Din", "leader", 31, "leader", note="Sayf al-Din Ghazi II, b. 1149, d. 29 Jun 1180."),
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
    M("Yuri Dolgorukiy", "dead", 67, dead=23, conf="estimate", note="Yuri Dolgorukiy, d. 15 May 1157."),
    M("Olga", "dead", 40, g="female", dead=20, conf="estimate", note="Vsevolod's mother, a Byzantine princess; name uncertain."),
    M("Mariya", "record", 22, g="female", conf="estimate", note="Maria Shvarnovna, Vsevolod's wife."),
    M("Sbyslava", "child", 2, g="female", conf="estimate", note="Sbyslava, b. 1178."),
], [
    ("Yuri Dolgorukiy", "Olga", "Vsevolod Yurevich"),
    ("Vsevolod Yurevich", "Mariya", "Sbyslava"),
], new_leader=((2823, 1205), "EE Bodyguard"), notes="Single adult; his sons were born from 1186."),

"cilicia": F([
    M("Ruben Rubenian", "leader", 35, "leader", note="Roupen III, Lord of Armenian Cilicia 1175-1187, b. 1145."),
    M("Levon Rubenian", "heir", 30, C, note="Leo (Levon II), Roupen's brother and successor, b. 1150; king 1198."),
    M("Stepane Rubenian", "dead", 50, dead=15, conf="estimate", note="Stephen, their father, d. 1165."),
    M("Rita", "record", 55, g="female", conf="estimate", note="Rita of Barbaron, their mother."),
], [("Stepane Rubenian", "Rita", "Ruben Rubenian", "Levon Rubenian")],
   new_leader=((2924, 879), "SE Bodyguard"), notes="Placed at Anazarba. Roupen married Isabella of Toron in 1181."),

"khwarezm": F([
    M("Tekish Khwarazmshah", "leader", 35, "leader", conf="estimate", note="Ala al-Din Tekish, Khwarazm-Shah 1172-1200; birth estimated."),
    M("Sultanshah Khwarazmshah", "family", 33, C, conf="estimate", note="Sultan Shah, Tekish's rival brother, ruling in Khurasan."),
    M("Il-Arslan", "dead", 50, dead=8, conf="estimate", note="Il-Arslan, their father, d. 1172."),
    M("Terken", "dead", 45, g="female", dead=5, conf="generic", note="Il-Arslan's wife; placeholder (Terken Khatun was Tekish's wife)."),
    M("Terken_Khatun", "record", 30, g="female", conf="estimate", note="Terken Khatun of the Qangli, Tekish's wife."),
    M("Muhammad Khwarazmshah", "child", 11, conf="estimate", note="Muhammad II, b. 1169."),
], [
    ("Il-Arslan", "Terken", "Tekish Khwarazmshah", "Sultanshah Khwarazmshah"),
    ("Tekish Khwarazmshah", "Terken_Khatun", "Muhammad Khwarazmshah"),
], new_leader=((3248, 957), "ME Bodyguard"), notes="Placed at Kath; Gurganj, the capital, is not a settlement on this map."),

"iceland": F([
    M("Jon Loftsson", "leader", 56, "leader", note="Jon Loftsson of Oddi, b. 1124, the leading chieftain."),
    M("Saemundur Jonsson", "heir", 26, C, note="Saemundur, b. 1154."),
    M("Pall Jonsson", "family", 25, C, note="Pall, b. 1155, later bishop of Skalholt."),
    M("Halldora", "record", 50, g="female", conf="estimate", note="Halldora Brandsdottir, Jon's wife (Pall's mother was Ragnheidur)."),
], [("Jon Loftsson", "Halldora", "Saemundur Jonsson", "Pall Jonsson")],
   notes="Iceland had no king; the Oddaverjar stand in as the leading house."),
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
