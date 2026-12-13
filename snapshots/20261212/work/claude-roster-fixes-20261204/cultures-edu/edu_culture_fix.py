# Cultures stage companion: units owned through the culture name "middle_eastern" also get the new cultures african and steppe,
# so the 20 factions moving to those cultures keep them (16 mercenary types + dhow). Idempotent; only ownership lines change.
# usage: edu_culture_fix.py <EDU in> <EDU out>
import re,sys
t=open(sys.argv[1],encoding='latin-1',newline='').read();n=0
def fix(m):
    global n
    fs=[x.strip() for x in m.group(2).split(',') if x.strip()]
    if 'middle_eastern' not in fs: return m.group(0)
    add=[c for c in ('african','steppe') if c not in fs]
    if not add: return m.group(0)
    n+=1;return m.group(1)+m.group(2).rstrip()+', '+', '.join(add)+m.group(3)
t=re.sub(r'(?m)^(ownership\s+)(.+?)(\r?)$',fix,t)
open(sys.argv[2],'w',encoding='latin-1',newline='').write(t);print('ownership lines extended:',n)
