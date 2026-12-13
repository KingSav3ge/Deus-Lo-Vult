# Batch-3 extra recruit grants for units added outside the donor roster (run after build_b3 + faith_fix_b3 + fix_religion_tests).
import sys,re
EXTRA=[('Muslim Swordsmen','islam','shewa'),('Sudanese Javelinmen','african','damot')]
p=sys.argv[1];t=open(p,encoding='latin-1',newline='').read().split('\n')
for unit,rel,f in EXTRA:
    for k,ln in enumerate(t):
        if 'recruit_pool "%s"'%unit in ln and re.search(r'region_religion %s\b'%rel,ln) and 'requires factions {' in ln:
            if re.search(r'[{,]\s*%s\s*,'%f,ln): break
            t[k]=ln.replace('requires factions {','requires factions { %s,'%f,1);print('added',f,'to',unit);break
    else: print('NO LINE',unit,rel)
open(p,'w',encoding='latin-1',newline='').write('\n'.join(t))
