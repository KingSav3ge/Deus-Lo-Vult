import re, os, collections
D=r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
def rd(p):
    b=open(p,'rb').read()
    if b[:2] in (b'\xff\xfe',b'\xfe\xff'): return b.decode('utf-16')
    try: return b.decode('utf-8-sig')
    except: return b.decode('latin-1')
def nc(t): return "\n".join(l.split(';')[0] for l in t.splitlines())
def dup(xs): return [k for k,v in collections.Counter(xs).items() if v>1]
edb=nc(rd(D+r"\export_descr_buildings.txt"))
print('EDB braces', edb.count('{'), edb.count('}'), 'trees', len(re.findall(r'^building\s+\w+',edb,re.M)), 'dup trees', dup(re.findall(r'^building\s+(\w+)',edb,re.M))[:5])
edu=nc(rd(D+r"\export_descr_unit.txt"))
types=re.findall(r'^type\s+(.+?)\s*$',edu,re.M); dicts=re.findall(r'^dictionary\s+(\S+)',edu,re.M)
print('EDU types',len(types),'dup types',dup(types)[:5],'dup dict',dup(dicts)[:5])
eut=rd(D+r"\text\english\export_units.txt"); k=set(x.lower() for x in re.findall(r'\{(\w+)\}',eut))
print('EDU dict without export_units name key', len([d for d in dicts if d.lower() not in k]), [d for d in dicts if d.lower() not in k][:8])
# recruit references in EDB -> EDU types
rec=set(re.findall(r'recruit_pool\s+"([^"]+)"',edb)); ts=set(types)
print('EDB recruit_pool units not in EDU', len(rec-ts), sorted(rec-ts)[:8])
edct=nc(rd(D+r"\export_descr_character_traits.txt"))
traits=re.findall(r'^Trait\s+(\S+)',edct,re.M); print('EDCT traits',len(traits),'dup',dup(traits)[:5])
tr_refs=set(re.findall(r'^\s*Affects\s+(\S+)',edct,re.M)); print('EDCT Affects unknown trait', sorted(tr_refs-set(traits))[:8])
levels=re.findall(r'^\s*Level\s+(\S+)',edct,re.M); print('EDCT levels',len(levels),'dup level names',len(dup(levels)), dup(levels)[:5])
edan=nc(rd(D+r"\export_descr_ancillaries.txt"))
ancs=re.findall(r'^Ancillary\s+(\S+)',edan,re.M); print('EDAN ancs',len(ancs),'dup',dup(ancs)[:5])
ac=set(re.findall(r'^\s*AcquireAncillary\s+(\S+)',edan,re.M)); print('EDAN Acquire unknown', sorted(ac-set(ancs))[:8])
ex=set(re.findall(r'ExcludedAncillaries\s+(.+)',edan)); exn=set(n.strip() for e in ex for n in e.split(',') if n.strip())
print('EDAN Excluded unknown', len(exn-set(ancs)), sorted(exn-set(ancs))[:8])
vnv=rd(D+r"\text\english\export_VnVs.txt"); vk=set(re.findall(r'\{(\w+)\}',vnv))
print('EDCT levels without VnVs text', len([l for l in levels if l not in vk]), [l for l in levels if l not in vk][:6])
an=rd(D+r"\text\english\export_ancillaries.txt") if os.path.exists(D+r"\text\english\export_ancillaries.txt") else ''
ak=set(re.findall(r'\{(\w+)\}',an)); 
ad=re.findall(r'^\s*Description\s+(\S+)',edan,re.M); print('EDAN descr keys without text', len([a for a in ad if a not in ak]), [a for a in ad if a not in ak][:6])
