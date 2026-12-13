"""Check every strat unit is owned by its faction and every character/record name is in its faction's pool. usage: validate_b4.py STRAT EDU NAMES [factions...]"""
import re,sys
S,E,N,*F=sys.argv[1:]
t=open(S,encoding='latin-1').read(); edu=open(E,encoding='latin-1').read(); nm=open(N,encoding='latin-1').read()
own={}
for b in re.split(r'(?m)^type\s+',edu)[1:]:
  n=b.split('\n')[0].strip(); o=re.search(r'(?m)^ownership\s+(.*)',b)
  if o: own[n]={x.strip() for x in o.group(1).split(',')}
pools={}
for m in re.finditer(r'(?m)^faction:\s*(\w+)\s*$',nm):
  e=re.search(r'(?m)^faction:',nm[m.end():]); body=nm[m.end():m.end()+(e.start() if e else len(nm))]
  pools[m.group(1)]={x.strip() for x in body.splitlines() if x.strip()}
bad=0
for m in re.finditer(r'(?ms)^faction\s+(\w+)\b(.*?)(?=^faction\s|^;;;;)',t):
  f,s=m.group(1),m.group(2)
  if F and f not in F: continue
  for u in re.findall(r'(?m)^\s*unit\s+(.+?)\s+exp',s):
    if f not in own.get(u,()): print('UNIT',f,u); bad+=1
  for nmline in re.findall(r'(?m)^character(?:_record)?\s+(?:sub_faction\s+\w+,\s*)?([^,]+),',s):
    for w in nmline.split():
      if w not in pools.get(f,()): print('NAME',f,nmline); bad+=1; break
print('problems',bad)
