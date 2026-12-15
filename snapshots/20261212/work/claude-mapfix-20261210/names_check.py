import re,sys,collections
D=r"C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/"
names=collections.defaultdict(lambda: collections.defaultdict(set)); fac=None; sec=None
for ln in open(D+'descr_names.txt',encoding='latin-1'):
    s=ln.split(';')[0].strip()
    if not s: continue
    m=re.match(r'faction:\s*(\S+)',s)
    if m: fac=m.group(1); sec=None; continue
    if s in('characters','surnames','women','settlements'): sec=s; continue
    if fac and sec: names[fac][sec].add(s)
fac=None; miss=collections.Counter(); ex=collections.defaultdict(list)
for i,ln in enumerate(open(D+'world/maps/campaign/imperial_campaign/descr_strat.txt',encoding='latin-1'),1):
    s=ln.split(';')[0].strip()
    m=re.match(r'faction\s+([^\s,]+)',s)
    if m: fac=m.group(1); continue
    m=re.match(r'(character_record|character)\s+([^,]+),\s*(.*)',s)
    if not m or not fac: continue
    full=m.group(2).strip(); rest=m.group(3)
    female='female' in rest.split(',')[0:3] or ' female' in rest
    parts=full.split(' ',1); first=parts[0]; sur=parts[1] if len(parts)>1 else None
    N=names.get(fac)
    if N is None: miss[(fac,'NO FACTION IN descr_names')]+=1; ex[fac].append(i); continue
    pool='women' if re.search(r'\bfemale\b',rest) else 'characters'
    if first not in N[pool]: miss[(fac,'first '+pool)]+=1; ex[(fac,pool)].append((i,first))
    if sur and sur not in N['surnames']: miss[(fac,'surname')]+=1; ex[(fac,'s')].append((i,sur))
print(len(miss),'problem kinds; total',sum(miss.values()))
for k,v in sorted(miss.items(),key=lambda x:-x[1])[:60]: print(v,k)
import json; json.dump({str(k):v[:8] for k,v in ex.items()},open('names_missing.json','w'),indent=0)
