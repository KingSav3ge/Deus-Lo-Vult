"""Add small garrisons for moved settlements + Jerusalem heir fix + name 4 nameless rebel generals (fatal Descr link error). usage: garrison_heirs.py IN_STRAT OUT_STRAT"""
import re,sys
t=open(sys.argv[1],'rb').read().decode('latin-1'); nl='\r\n' if '\r\n' in t else '\n'
G={'byzantine_empire':[('Aleksios',2956,944,'Southern Peasants')],
   'ayyubids':[('Abdul-Aziz',2975,831,'ME Peasants'),('Abdul-Jalil',2901,671,'ME Peasants'),('Abdul-Karim',2812,737,'ME Peasants'),('Abdul-Malik',2981,723,'ME Peasants')]}
for f,gs in G.items():
  m=re.search(r'^faction\s+'+f+r'\b.*?(?=^character_record|^relative|^faction\s)',t,re.M|re.S)
  blk=''.join('character\t%s, general, male, age 30, x %d, y %d%sarmy%s'%(n,x,y,nl,nl)+('unit\t\t%s\t\texp 0 armour 0 weapon_lvl 0%s'%(u,nl))*2+nl for n,x,y,u in gs)
  t=t[:m.end()]+blk+t[m.end():]
a='character_record\tGuillaume of_Montferrat, male, age 33, dead 3, never_a_leader'+nl
r1='relative\tGuillaume of_Montferrat, Sibylle, Baudouin of_Montferrat, end'+nl
assert t.count(a)==1 and t.count(r1)==1
t=t.replace(a,'').replace(r1,'relative\tGuy of_Lusignan, Sibylle, Baudouin of_Montferrat, end'+nl)
FIX={(2969,474):'makuria, Georgios',(2985,501):'makuria, Zacharias',(2559,976):'papal_states, Benedictus',(2644,1169):'polotsk, Andrei'}
for (x,y),n in FIX.items():
  old='character	sub_faction norway, general, male, age 30, x %d, y %d'%(x,y)
  if t.count(old)==1: t=t.replace(old,'character	sub_faction %s, general, male, age 30, x %d, y %d'%(n,x,y))
assert not re.search(r'^character\s+(sub_faction\s+\w+,\s*)?(general|named character|admiral|spy|merchant|diplomat|priest)\s*,',t,re.M), 'nameless character left'
open(sys.argv[2],'wb').write(t.encode('latin-1'))
