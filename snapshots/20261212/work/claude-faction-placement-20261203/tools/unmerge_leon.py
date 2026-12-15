"""Undo the batch-4 Castile y Leon merge on LIVE: restore leon's section (from the pre-batch-4 backup strat), take its settlements,
characters and family back out of castile, put leon back in the playable list, restore set_ai_personality leon.
usage: unmerge_leon.py LIVE_DATA BACKUP_DATA OUT_DATA"""
import sys,re,os
L,BK,O=sys.argv[1:]; C='/world/maps/campaign/imperial_campaign/'
rd=lambda p:open(p,'rb').read().decode('latin-1')
t=rd(L+C+'descr_strat.txt'); nl='\r\n' if '\r\n' in t else '\n'; b=rd(BK+C+'descr_strat.txt'); bnl='\r\n' if '\r\n' in b else '\n'
assert not re.search(r'(?m)^faction\s+leon\b',t)
def span(s,f):
    m=re.search(r'(?ms)^faction\s+'+f+r'\b.*?(?=^faction\s|^;;;;|^; >>>> start of diplomacy)',s); assert m,f; return m.start(),m.end()
a,z=span(b,'leon'); leon=b[a:z].replace(bnl,nl)
prev=re.findall(r'(?m)^faction\s+(\w+)',b[:a])[-1]
# castile: remove leon's material
ca,cz=span(t,'castile'); cs=t[ca:cz]; lines=cs.split(nl); out=[]; i=0
LEONREG={'Leon_Province','Oviedo_Province','Nemetobriga_Province','Corunna_Province'}
LEONCH=[r'Fernando of_Leon, named character',r'Fernando Rodriguez_de_Castro, named character',r'Agostinho, general']
RECS={'Teresa','Alfonso of_Leon','Fernando Fernandez','Alfonso the_Emperor','Berenguela','Sancho of_Castile','Blanca'}
removed=[]
while i<len(lines):
    l=lines[i]
    if l.startswith('settlement'):
        j=i; d=0; seen=False; reg=None
        while True:
            d+=lines[j].count('{')-lines[j].count('}'); seen|='{' in lines[j]
            m=re.match(r'^\s*region\s+(\S+)',lines[j]); reg=reg or (m and m.group(1))
            if seen and d==0: break
            j+=1
        if reg in LEONREG: removed.append(reg); i=j+1; continue
        out+=lines[i:j+1]; i=j+1; continue
    if l.startswith('character\t') or l.startswith('character '):
        if any(k in l for k in LEONCH):
            j=i+1
            while j<len(lines) and lines[j].strip() and not re.match(r'^(character|relative|settlement)',lines[j]): j+=1
            removed.append(l[:40]); i=j; continue
    m=re.match(r'^character_record\s+([^,]+),',l)
    if m and m.group(1).strip() in RECS: removed.append(l[:40]); i+=1; continue
    if re.match(r'^relative\s+(Fernando of_Leon|Alfonso the_Emperor|Sancho of_Castile),',l): removed.append(l[:40]); i+=1; continue
    out.append(l); i+=1
cs2=re.sub('('+re.escape(nl)+r'){3,}',nl+nl,nl.join(out))
t=t[:ca]+cs2+t[cz:]
pa,pz=span(t,prev); t=t[:pz]+leon.rstrip(nl)+nl+nl+t[pz:]
# playable list: leon back after castile's neighbour as in backup
bl=b.split(bnl); i=next(k for k,x in enumerate(bl) if x.strip()=='leon'); before=bl[i-1].strip()
tl=t.split(nl); assert not any(x.strip()=='leon' for x in tl[:200])
k=next(k for k,x in enumerate(tl) if x.strip()==before and k<300); tl.insert(k+1,bl[i])
t=nl.join(tl)
os.makedirs(O+C,exist_ok=True); open(O+C+'descr_strat.txt','wb').write(t.encode('latin-1'))
# campaign_script
s=rd(L+C+'campaign_script.txt'); snl='\r\n' if '\r\n' in s else '\n'
if not re.search(r'(?m)^set_ai_personality leon ',s):
    bs=rd(BK+C+'campaign_script.txt'); line=re.search(r'(?m)^set_ai_personality leon .*$',bs).group(0).rstrip('\r')
    m=re.search(r'(?m)^set_ai_personality castile .*$',s); s=s[:m.end()]+snl+line+s[m.end():]
open(O+C+'campaign_script.txt','wb').write(s.encode('latin-1'))
print('prev',prev,'removed',len(removed),removed)
