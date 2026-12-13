"""Batch 4 leaders/families + Castile y Leon merge, on a build_slots output (in place).
usage: b4_families.py STAGE_DATA"""
import re,sys
D=sys.argv[1]; SP=D+'/world/maps/campaign/imperial_campaign/descr_strat.txt'; NP=D+'/descr_names.txt'
t=open(SP,'rb').read().decode('latin-1'); nl='\r\n' if '\r\n' in t else '\n'
n=open(NP,'rb').read().decode('latin-1'); nnl='\r\n' if '\r\n' in n else '\n'
# ---- name pools ----
def pool_add(fac, sec, names):
    global n
    m=re.search(r'^faction:\s*'+fac+r'\s*$',n,re.M); assert m,fac
    e=re.search(r'^faction:',n[m.end():],re.M); end=m.end()+(e.start() if e else len(n)-m.end())
    body=n[m.end():end]; s=re.search(r'^\s*'+sec+r'\s*$',body,re.M); assert s,(fac,sec)
    have={x.strip() for x in body.split(nnl)}
    add=''.join('\t\t%s%s'%(x,nnl) for x in names if x not in have)
    if add:
        p=m.end()+s.end()+len(nnl); n=n[:p]+add+n[p:]
pool_add('champagne','surnames',['of_Champagne','le_Jeune'])
pool_add('savoy','characters',['Humbert','Thomas','Amedee','Pierre','Aymon','Boniface','Guillaume','Louis','Philippe','Amadeus'])
pool_add('savoy','surnames',['of_Savoy','of_Maurienne'])
pool_add('savoy','women',['Beatrice','Agnes','Alix','Marguerite','Sophie'])
pool_add('wanka','characters',['Huaman','Atoc','Rumi','Apu','Huaraca','Cusi','Yauri','Chuqui','Llacsa','Tupa'])
pool_add('wanka','surnames',['of_Xauxa','of_Hatun_Xauxa','of_Huancayo'])
pool_add('wanka','women',['Ocllo','Quilla','Coya','Rahua'])
pool_add('cajamarca','characters',['Cuismanco','Chuquimango','Guzmango','Tantarica','Colquemango','Huaman'])
pool_add('cajamarca','surnames',['of_Caxamarca','of_Cuismanco'])
pool_add('cajamarca','women',['Quilla','Ocllo','Chuqui'])
pool_add('burgundy','characters',['Hugues','Eudes','Alexandre','Robert','Henri','Gautier'])
pool_add('burgundy','surnames',['of_Burgundy'])
pool_add('burgundy','women',['Alix','Mathilde','Sibylle'])
pool_add('montferrat','characters',['Guglielmo','Corrado','Bonifacio','Ranieri','Federico','Oberto'])
pool_add('montferrat','surnames',['of_Monferrato'])
pool_add('montferrat','women',['Giuditta','Azalais','Agnese'])
pool_add('brandenburg','characters',['Otto','Heinrich','Albrecht','Siegfried','Bernhard','Dietrich'])
pool_add('brandenburg','surnames',['of_Ballenstedt','of_Brandenburg','of_Gardelegen'])
pool_add('brandenburg','women',['Judith','Adelheid','Sophie'])
pool_add('chimor','characters',['Guacricaur','Nancenpinco','Tacaynamo','Minchancaman','Fempellec','Cium'])
pool_add('chimor','surnames',['of_Chimor','of_Chan_Chan'])
pool_add('chimor','women',['Chornancap','Ciquic','Llampayec'])
# Castile y Leon: castile gets every Leonese name it lacks
mL=re.search(r'^faction:\s*leon\s*$',n,re.M); eL=re.search(r'^faction:',n[mL.end():],re.M); lb=n[mL.end():mL.end()+(eL.start() if eL else len(n))]
cur=None; lsec={'characters':[],'surnames':[],'women':[]}
for x in lb.split(nnl):
    s=x.strip()
    if s in lsec: cur=s; continue
    if cur and s and not s.startswith(';'): lsec[cur].append(s)
for k,v in lsec.items(): pool_add('castile',k,v)
pool_add('castile','surnames',['the_Emperor'])
open(NP,'wb').write(n.encode('latin-1'))
# ---- strat ----
def captain_swap(old_line, new_line, unit_from, unit_to):
    global t
    i=t.index(old_line); lines=t[i:].split(nl); lines[0]=new_line; k=1
    while k<len(lines) and re.match(r'^\s*(army|unit)\b',lines[k]):
        lines[k]=lines[k].replace(unit_from,unit_to) if re.match(r'^\s*unit\s+'+re.escape(unit_from)+r'\s',lines[k]) else lines[k]; k+=1
    t=t[:i]+nl.join(lines)
def sec_span(f):
    m=re.search(r'^faction\s+'+f+r'\b.*?(?=^faction\s|^;;;;)',t,re.M|re.S); assert m,f; return m.start(),m.end()
def append_to(f, txt):
    global t
    a,b=sec_span(f); t=t[:b].rstrip(nl)+nl+nl+txt.replace('\n',nl).rstrip(nl)+nl+nl+t[b:]
captain_swap('character	Agostino, general, male, age 30, x 2483, y 1016','character	Oberto, general, male, age 30, x 2483, y 1016','Peasants','Southern Peasants')
def army(name,meta,x,y,units):
    return 'character\t%s, %s, x %d, y %d\narmy\n'%(name,meta,x,y)+''.join('unit\t\t%s\t\texp %d armour 0 weapon_lvl 0\n'%(u,1 if i==0 else 0) for i,u in enumerate(units))+'\n'
# moved generic generals: give names/units from the new faction's pool/roster
t=t.replace('character\tAndreas, general, male, age 30, x 2473, y 1016'+nl+'army'+nl+'unit\t\tPeasants\t\texp 0 armour 0 weapon_lvl 0',
            'character\tAymon, general, male, age 30, x 2473, y 1016'+nl+'army'+nl+'unit\t\tSouthern Peasants\t\texp 0 armour 0 weapon_lvl 0')
append_to('champagne', army('Henri of_Champagne','named character, male, leader, age 53',2403,1073,['NE Bodyguard','Peasants','Peasants'])+
 'character_record\tMarie, female, age 35, alive, never_a_leader\ncharacter_record\tHenri le_Jeune, male, age 14, alive, never_a_leader\n'
 'character_record\tThibaut of_Champagne, male, age 1, alive, never_a_leader\nrelative\tHenri of_Champagne, Marie, Henri le_Jeune, Thibaut of_Champagne, end\n')
append_to('savoy', army('Humbert of_Savoy','named character, male, leader, age 44',2473,1016,['SE Bodyguard','Southern Peasants','Southern Peasants'])+
 'character_record\tBeatrice, female, age 19, alive, never_a_leader\ncharacter_record\tThomas of_Savoy, male, age 2, alive, never_a_leader\n'
 'relative\tHumbert of_Savoy, Beatrice, Thomas of_Savoy, end\n')
def xy(region):
    s=re.search(r'region\s+'+region+r'\b',t); return s
append_to('wanka', army('Huaman of_Xauxa','named character, male, leader, age 45',1289,14,['Aztec Bodyguard','Americas Spear Warriors','Americas Bowmen'])+
'character_record\tAtoc of_Xauxa, male, age 35, alive, never_a_leader\n'
 'character_record\tRumi of_Xauxa, male, age 70, dead 4, never_a_leader\ncharacter_record\tOcllo, female, age 66, dead 6, never_a_leader\n'
 'relative\tRumi of_Xauxa, Ocllo, Huaman of_Xauxa, Atoc of_Xauxa, end\n')
append_to('cajamarca', army('Cuismanco of_Caxamarca','named character, male, leader, age 45',1241,96,['Aztec Bodyguard','Americas Spear Warriors','Americas Bowmen'])+
'character_record\tChuquimango of_Caxamarca, male, age 35, alive, never_a_leader\n'
 'character_record\tGuzmango of_Caxamarca, male, age 70, dead 3, never_a_leader\ncharacter_record\tQuilla, female, age 66, dead 5, never_a_leader\n'
 'relative\tGuzmango of_Caxamarca, Quilla, Cuismanco of_Caxamarca, Chuquimango of_Caxamarca, end\n')
def R(n,meta,x,y,units): return army(n,meta,x,y,units)
T='\t'; N='\n'
def rec(s): return 'character_record'+T+s+N
def rel(s): return 'relative'+T+s+', end'+N
append_to('burgundy', R('Hugues of_Burgundy','named character, male, leader, age 38',2424,1055,['NE Bodyguard','Peasants','Peasants'])+
 rec('Alix, female, age 35, alive, never_a_leader')+rec('Eudes of_Burgundy, male, age 14, alive, never_a_leader')+
 rec('Alexandre of_Burgundy, male, age 10, alive, never_a_leader')+rel('Hugues of_Burgundy, Alix, Eudes of_Burgundy, Alexandre of_Burgundy'))
append_to('montferrat', R('Guglielmo of_Monferrato','named character, male, leader, age 65',2483,1016,['SE Bodyguard','Southern Peasants','Southern Peasants'])+
 R('Corrado of_Monferrato','named character, male, heir, age 34',2483,1016,['SE Bodyguard'])+
 rec('Giuditta, female, age 55, alive, never_a_leader')+rec('Bonifacio of_Monferrato, male, age 30, alive, never_a_leader')+
 rec('Ranieri of_Monferrato, male, age 18, alive, never_a_leader')+
 rel('Guglielmo of_Monferrato, Giuditta, Corrado of_Monferrato, Bonifacio of_Monferrato, Ranieri of_Monferrato'))
append_to('brandenburg', R('Otto of_Ballenstedt','named character, male, leader, age 52',2492,1146,['NE Bodyguard','Peasants','Peasants'])+
 R('Otto of_Brandenburg','named character, male, heir, age 33',2492,1146,['NE Bodyguard'])+
 rec('Judith, female, age 45, dead 5, never_a_leader')+rec('Heinrich of_Gardelegen, male, age 30, alive, never_a_leader')+
 rec('Albrecht of_Brandenburg, male, age 25, alive, never_a_leader')+
 rel('Otto of_Ballenstedt, Judith, Otto of_Brandenburg, Heinrich of_Gardelegen, Albrecht of_Brandenburg'))
append_to('chimor', R('Guacricaur of_Chimor','named character, male, leader, age 45',1233,84,['Aztec Bodyguard','Americas Spear Warriors','Americas Bowmen'])+
 rec('Nancenpinco of_Chimor, male, age 20, alive, never_a_leader')+rec('Tacaynamo of_Chimor, male, age 75, dead 10, never_a_leader')+
 rec('Chornancap, female, age 70, dead 12, never_a_leader')+rec('Ciquic, female, age 40, alive, never_a_leader')+
 rel('Tacaynamo of_Chimor, Chornancap, Guacricaur of_Chimor')+rel('Guacricaur of_Chimor, Ciquic, Nancenpinco of_Chimor'))
# inland carve-outs must not use the template's sailor economy
for f,h in [('savoy','fortified caesar'),('montferrat','fortified caesar')]:
    t=re.sub(r'(?m)^faction\s+'+f+r',\s*\w+\s+\w+',  'faction '+f+', '+h, t)
# ---- Castile y Leon ----
a,b=sec_span('leon'); L=t[a:b]; body=L.split(nl,1)[1]
body=re.sub(r'^(ai_label|denari)\b.*'+nl,'',body,flags=re.M)
body=body.replace('character\tFernando of_Leon, named character, male, leader, age 42','character\tFernando of_Leon, named character, male, age 42')
t=t[:a]+t[b:]
# family link: Alfonso VII -> Sancho III (father of Alfonso VIII) and Fernando II
body+=nl+'character_record\tAlfonso the_Emperor, male, age 75, dead 23, never_a_leader'+nl+'character_record\tBerenguela, female, age 64, dead 31, never_a_leader'+nl+\
 'character_record\tSancho of_Castile, male, age 46, dead 22, never_a_leader'+nl+'character_record\tBlanca, female, age 43, dead 24, never_a_leader'+nl+\
 'relative\tAlfonso the_Emperor, Berenguela, Sancho of_Castile, Fernando of_Leon, end'+nl+'relative\tSancho of_Castile, Blanca, Alfonso of_Castile, end'+nl
append_to('castile', body)
# drop leon from the playable/unlockable/nonplayable lists (it keeps its sm_factions slot, landless, like a future emergent faction)
t=re.sub(r'^\t?leon[ \t]*'+nl,'',t,count=1,flags=re.M)
def reorder(f):
    global t
    a,b=sec_span(f); lines=t[a:b].split(nl)
    head=[];sets=[];chars=[];recs=[];rels=[];i=0
    while i<len(lines) and not re.match(r'^(settlement|character|relative)',lines[i]): head.append(lines[i]); i+=1
    while i<len(lines):
        l=lines[i]
        if l.startswith('settlement'):
            j=i; d=0; seen=False
            while True:
                d+=lines[j].count('{')-lines[j].count('}'); seen|='{' in lines[j]
                if seen and d==0: break
                j+=1
            sets.append(nl.join(lines[i:j+1])); i=j+1; continue
        if l.startswith('character_record'): recs.append(l); i+=1; continue
        if l.startswith('relative'): rels.append(l); i+=1; continue
        if l.startswith('character'):
            j=i+1
            while j<len(lines) and lines[j].strip() and not re.match(r'^(character|relative|settlement)',lines[j]): j+=1
            chars.append(nl.join(lines[i:j])); i=j; continue
        i+=1
    while head and not head[-1].strip(): head.pop()
    out=nl.join(head)+nl+nl+(nl+nl).join(sets+chars)+nl+nl+nl.join(recs+rels)+nl+nl
    t=t[:a]+out+t[b:]
for f in ['castile','champagne','savoy','wanka','cajamarca','burgundy','montferrat','brandenburg','chimor']: reorder(f)
open(SP,'wb').write(t.encode('latin-1'))
print('ok')
