"""1180 owners for the VKU units in donor-merge-plan vku_units.csv -> vku_owners_1180.csv.
gate: now = recruitable from 1180; mid = after 1200; later = move to the later-era batch; wait = owner holds no land in 1180."""
import csv, re, os
from collections import Counter
D="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
IR='ireland, thomond, desmond, cenel_neogain'; J,A,T='jerusalem','antioch','tripoli'; MAYA='mayans, mayapan, miskito'
Z='zengids_aleppo, zengids_mosul, sinjar'; AP='apachean, utes'; PL='northern_plains_communities, ancestral_pawnee_communities, ancestral_wichita_communities, '
B='byzantine_empire'
O={
'Teulu Skirmishers':'wales','Mathrafal Horsemen':'wales','Helwyr':'wales','Saethwyr':'wales, slave','Welsh Skirmishers':'wales','Rhyfelwyr':'wales, slave','Meirionnydd Spearmen':'wales','Morgannwg Spearmen':'wales, slave','Welsh Militiamen':'wales','Gwent Raiders':'wales, slave',
'Horseboys':IR,'Hobiguir':(IR+', slave','mid','hobelars are a 13th-century type'),'Ridire':IR,'Lords Retinue':IR,'Welsh Hunters Mercs':('ireland','now','Welsh archers came with the Dublin lordship Ireland now holds'),'Saighdeoir':IR+', slave','Deisi Javelinmen':('ireland, thomond, desmond','now','the Deisi are a Munster people'),'Ulster Swordsmen':('ireland, cenel_neogain, slave','now','Ulaid is Ireland\'s, the north-west is Cenel nEogain\'s'),'Muire':IR,'Cliathairi':IR,'Ceitherne':IR+', slave','Ostmen':('ireland, thomond, desmond','now','Norse of Dublin, Limerick and Cork'),'Bonnacht':(IR,'mid','hired galloglass quartering is 13th century'),
'Dzukijan Horsemen':'lithuania','L Cavalry Militia':'lithuania','Dievas Guard':'lithuania, semigallians, prussians','Baltic Archers':'lithuania, semigallians, prussians, estonians','Lettish Crossbowmen':('lithuania, semigallians, estonians','mid','crossbows reach the Baltic with the crusade after 1200'),'Followers of Perkunas':('lithuania, semigallians, prussians','now','a Baltic god, not an Estonian one'),'Sudovian Tribesmen':('prussians, lithuania, slave','now','Yotvingians, neighbours of both'),'Estonian Rebels':('estonians, slave','now','VKU had no Estonian faction; DLVA does. Retitle the unit, they are not rebels here'),'Samogitian Axemen':'lithuania, semigallians','Giltines Chosen':'lithuania, semigallians, prussians',
'NEC Bodyguard':f'{J}, {A}, {T}, slave','Seljuk Auxiliary':f'{A}, {T}','J Knights Templar':f'{J}, {T}','A Knights Hospitaller':f'{A}, {T}','Knights of Jerusalem':J,'Templar Confrere Knights':J,'Knights of Tripoli':(T,'now','VKU had no Tripoli faction; DLVA does'),'Constable of Jerusalem':J,'Marshall of the Templars':J,'Knights of Antioch':A,'Knights of Edessa':(f'{A}, {J}','now','Edessan exiles; Joscelin of Courtenay served in Jerusalem'),'Marshall of the Hospitallers':f'{A}, {T}','Sodeer Archers':f'{J}, {A}, {T}','Maronites of Lebanon':(f'{T}, {J}','now','Mount Lebanon lay in the county of Tripoli'),'Templar Crossbowmen':f'{J}, {T}','Armenians of Celicia':f'{A}, cilicia, slave','Hospitaller Crossbowmen':f'{A}, {T}','Tripolitan Squires':T,'Dismounted Knights Of Jerusalem':J,'Syrian Militia':f'{J}, {A}, {T}','Frankish Axemen':f'{J}, {T}, slave','Dismounted Knights of Antioch':A,'Hospitaller Sergeant':f'{A}, {T}','Antioch Militia':A,'Frankish Swordsmen':f'{J}, {A}, slave','Mangonel':f'{J}, {A}, {T}, teutonic_order',
'Sibyan al Khass':('ayyubids','now','a Fatimid guard corps Saladin broke up by 1171; keep it rare'),"iqta'dar":f'rum, {Z}, karaman','Khassaki':('ayyubids','mid','the khassakiyya is late Ayyubid and Mamluk'),'Abid al Shira':('ayyubids','now','Fatimid black infantry, broken 1169; VKU also gave it to Makuria, which is wrong'),'Turkish Crossbowmen':f'rum, {Z}, karaman','Al Haqa Infantry':('ayyubids','now','Saladin\'s halqa'),'al Ashair':'ayyubids, zengids_aleppo','Khasseki':('ayyubids','mid','as Khassaki'),'Kurdish Auxiliaries':f'ayyubids, {Z}, inalids, ahlatshahs','Ahdath':('ayyubids, zengids_aleppo','now','town militia of Damascus and Aleppo, not of Rum'),
'Elephants':('ghurids, timurids','now','Ghor is the only 1180 owner with Indian elephants'),'Afghan Javelinmen':'ghurids, timurids','Sabadar Militia':('nishapur, timurids','later','the Sarbadars are 14th century'),
'Elephants Mercs':'slave','Serbian Knights':'slave','Bulgarian Brigands':'slave','Welsh Longbowmen':'slave','Welsh Spearmen':'slave','Mercenary Frankish Swordsmen':'slave','Albanian Cavalry':'slave',
'War Captain':'cholula, culhuacan, tarascans, tlaxcalans, slave','Priests of Quetzalcoatl':('cholula, culhuacan, tlaxcalans','now','Cholula was the cult\'s great centre'),
'Chichimec War Leader':('chichimeca, slave','wait',''),'Chichimec Scout':('chichimeca, slave','wait','hireable in north Mexico until then'),'Zacatecos Archers':('chichimeca, slave','wait',''),'Guachichil Warriors':('chichimeca, slave','wait',''),'Chichimec Archers':('culhuacan, chichimeca, slave','now','Chichimec bowmen served in the Valley of Mexico'),'Zacatecos Raiders':('chichimeca, slave','wait',''),'Chichimec Shamen':('chichimeca','wait',''),
'War Chief':PL+AP+', slave','Medicine Men':PL+AP,'Rabbit Boys':PL+AP,'Apachean Scouts':(AP+', slave','wait',''),"Onde's Men":(AP,'wait',''),'Apachean Brave':(AP+', slave','wait',''),'Dog Soldiers':(AP+', slave','later','Cheyenne society of the 18th-19th centuries'),'Koitsenko':(AP,'later','Kiowa society of the 18th-19th centuries'),
'canoe':('mesoamerican, nativeindian','now','every American faction, by culture'),
}
r=[x for x in csv.DictReader(open('../donor-merge-plan-20261212/vku_units.csv',encoding='utf-8')) if x['period']=='1180-1300']
for x in r:
    u,g=x['unit'],x['group']
    if u in O: continue
    if g=='Maya': O[u]=MAYA+(', slave' if 'slave' in x['vku_owners'] else '')
    elif g=='Teutonic': O[u]=('teutonic_order','wait','the Order is founded in 1190' if u!='Sword Brethren' else 'the Sword Brothers are founded in 1202')
    elif g=='Byzantium': O[u]={'SE Town Militia':B+', serbia, duklja, bulgaria','Byzantine Spearmen':B+', serbia, duklja, bulgaria'}.get(u,B)
    elif u.startswith('Tlaxcalan'): O[u]=('cholula, tlaxcalans','now','same valley and people; Tlaxcala holds no land yet')
    elif u.startswith('Tarascan'): O[u]=('tarascans','wait','the Tarascan state forms about 1300')
sm=set(re.findall(r'(?m)^faction\s+(\w+)',open(D+'/descr_sm_factions.txt',encoding='latin-1').read()))|{'mesoamerican','nativeindian'}
miss=[x['unit'] for x in r if x['unit'] not in O]; extra=set(O)-{x['unit'] for x in r}; assert not miss and not extra,(miss,extra)
DUP={'Latinkon':'Latinikon','Skythikon':'Skythikoi','Greek Firethrower':'Siphonatores','Pronoia Infantry':'Pronoiarii (foot)','Byzantine Guard Archers':'Toxotae','Greek Militia Cavalry':'Stratiotae','NEC Bodyguard':'NE Bodyguard','J Knights Templar':'Knights Templar','A Knights Hospitaller':'Knights Hospitaller','Greek Mangonel':'existing mangonels','Mangonel':'GR Mangonel','Ceitherne':'Irish Kerns','Bonnacht':'Galloglaich','Teulu Skirmishers':'Teulu','Lettish Crossbowmen':'Letts Crossbowmen'}
c=Counter(); w=csv.writer(open('vku_owners_1180.csv','w',newline='',encoding='utf-8')); w.writerow(['unit','group','category','class','owners_1180','gate','model','possible_duplicate','note'])
for x in r:
    v=O[x['unit']]; v=(v,'now','') if isinstance(v,str) else v
    for f in v[0].split(', '): assert f in sm,(x['unit'],f); c[f]+=v[1] in('now','mid')
    w.writerow([x['unit'],x['group'],x['category'],x['class'],v[0],v[1],x['model'],DUP.get(x['unit'],''),v[2]])
print(len(r),Counter((O[x['unit']][1] if isinstance(O[x['unit']],tuple) else 'now') for x in r)); print(c.most_common())
