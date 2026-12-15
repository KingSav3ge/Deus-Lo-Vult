import sys,re
FIX={'Ali ibn_Ishaq':['Berber Spearmen','Desert Archers'],'Qasim ibn_Muhanna':['ME Spear Militia','ME Archer Militia']}
p=sys.argv[1]; raw=open(p,'rb').read().decode('latin-1'); nl='\r\n' if '\r\n' in raw else '\n'; L=raw.split(nl); out=[]; i=0; n=0
fmt=lambda u: f'unit\t\t{u}\t\texp 0 armour 0 weapon_lvl 0'
while i<len(L):
    m=re.match(r'^character\t([^,]+), named character',L[i])
    if m and m.group(1) in FIX:
        j=i+1
        while j<len(L) and re.match(r'^(army|unit|traits|ancillaries)\b',L[j]): j+=1
        blk=L[i:j]; us=[k for k,x in enumerate(blk) if x.startswith('unit')]
        keep=blk[:us[0]+1]; out+=keep+[fmt(u) for u in FIX[m.group(1)]]+blk[us[-1]+1:]; n+=1; i=j; continue
    out.append(L[i]); i+=1
assert n==2, n
open(p,'wb').write(nl.join(out).encode('latin-1')); print('fixed',n)
