"""Build the donor-picture stage on the live files. Adds new TGAs only; edits Image lines and the titles nut."""
import os,re,sys,csv,glob,struct,hashlib,collections
from pathlib import Path
from PIL import Image
import maps as M
R=Path(__file__).resolve().parents[1]; W=R.parent; S=W.parent/'Sources'
G=Path('C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War')
L=G/'mods/Deus_Lo_Vult_Ascendance_Beta_1180/data'; NUT=G/'script/modules/dlva_titles.nut'
sys.path.insert(0,str(W/'claude-titles-20261207/tools'))
from offices import group
SRC={'ts':S/'Tsardoms-3.0.15/Tsardoms-3.0/data/ui/ancillaries','bc':S/'BCBuff/data/ui/ancillaries','vku':S/'vanilla_kingdoms_uncompromised/data/ui/ancillaries'}
IDX={k:{p.stem.lower():p for p in d.glob('*.tga')} for k,d in SRC.items()}
RENAME={'bc:blackslave':'bc_african_lord'}
used={}
def pic(ref):
    if ':' not in ref: ref='ts:'+ref
    k,n=ref.split(':')
    if k=='live':
        assert (L/'ui/ancillaries'/(n+'.tga')).exists(); return n+'.tga'
    out='dlva_'+RENAME.get(ref,k+'_'+n.replace(' ','_'))+'.tga'; used[out]=IDX[k][n]; return out
def tga(p):
    im=Image.open(p).convert('RGBA'); bg=Image.new('RGBA',im.size,(226,208,170,255)); im=Image.alpha_composite(bg,im)
    w,h=im.size
    if h!=41: im=im.resize((round(w*41/h),41),Image.LANCZOS); w=im.size[0]
    if w>33: x=(w-33)//2; im=im.crop((x,0,x+33,41))
    elif w<33: im=im.resize((33,41),Image.LANCZOS)
    r=im.convert('RGB').transpose(Image.FLIP_TOP_BOTTOM).tobytes()
    b=bytearray(r); b[0::3],b[2::3]=r[2::3],r[0::3]
    return struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,33,41,24,0)+bytes(b)
def build(out):
    used.clear(); raw=(L/'export_descr_ancillaries.txt').read_bytes().decode('latin-1')
    sm=(L/'descr_sm_factions.txt').read_text('latin-1')
    fac={}
    for m in re.finditer(r'(?ms)^faction\s+([\w]+)(.*?)(?=^faction\s|\Z)',sm):
        c=re.search(r'(?m)^culture\s+(\w+)',m[2]); r=re.search(r'(?m)^religion\s+(\w+)',m[2]); fac[m[1]]=(c and c[1],r and r[1])
    names={r['ancillary'][11:]:r['shown_as'] for r in csv.DictReader(open(W/'claude-titles-20261207/stage/TITLE-NAMES.csv',encoding='utf-8-sig')) if r['ancillary'].startswith('dlva_title_')}
    prov={r['ancillary']:r['province'] for r in csv.DictReader(open(W/'claude-ebii-careers-20261209/stage/PROVINCES.csv',encoding='utf-8-sig'))}
    ro={}
    for p in M.ROSETTE: ro[p]='ts:wali_%d'%(len(ro)+1)
    cnt=collections.Counter(re.findall(r'(?m)^\s+Image\s+(\S+)',raw)); changes=[]; hitp=set(); hita=set(); hitv=set()
    place={k:pic(v) for k,v in M.PLACE.items() if v}
    grp={g:[pic(x) for x in v] for g,v in M.GROUP.items()}
    def want(n,old):
        if n.startswith('dlva_title_'):
            d=names.get(n[11:],'').replace(' (renamed in game for the owner)','').split(' of ',1)[-1]
            if d in place: hitp.add(d); return place[d]
            return None
        m=re.match(r'dlva_(ruler|heir)_(.+)$',n)
        if m:
            if m[1]=='ruler' and m[2] in M.RULER: return pic(M.RULER[m[2]])
            g=group(m[2],*fac[m[2]]); return grp[g][2 if m[1]=='ruler' else 1]
        m=re.match(r'dlva_office_(commander|marshal|admiral)_(.+)$',n)
        if m:
            if m[2] in M.NO_OFFICE: return None
            o=M.OFFICE[m[1]]; return pic(o.get(M.FAMILY.get(m[2],''),o['']))
        if n in prov:
            p=prov[n]
            if p in M.PROVINCE: hitv.add(p); return pic(M.PROVINCE[p])
            if p in ro: hitv.add(p); return pic(ro[p])
            return pic('ts:privy_seal')
        if n in M.ANC:
            hita.add(n)
            assert cnt[old]>1 or old.startswith('relic'),('unique picture',n,old)
            return pic(M.ANC[n])
    def sub(m):
        new=want(m[2],m[4])
        if not new or new==m[4]: return m[0]
        changes.append((m[2],m[4],new)); return m[1]+m[2]+m[3]+new
    txt=re.sub(r'(?m)^(Ancillary[ \t]+)(\S+)((?:(?!^Ancillary )[\s\S])*?^[ \t]+Image[ \t]+)(\S+)',sub,raw)
    print('places unmatched',set(place)-hitp,'| ancs unmatched',set(M.ANC)-hita,'| provinces unmatched',(set(M.PROVINCE)|set(ro))-hitv)
    # nut
    n=NUT.read_text('utf-8')
    for g,v in grp.items():
        n,k=re.subn(r'(?m)^(    %s\s*= \[\[[^\]]*\], )"[^"]+"\]'%g,lambda m:m[1]+'['+', '.join('"%s"'%x for x in v)+']]',n); assert k==1,g
    def rep(a,b):
        nonlocal n; assert n.count(a)==1,a; n=n.replace(a,b)
    rep('local BY_FACTION = {','// Arms of a place, shown while a realm of one of these groups holds it.\nlocal ARMS = {\n'+''.join('    ["%s"] = "%s",\n'%x for x in sorted(place.items()))+'}\nlocal ARMS_GROUPS = ['+', '.join('"%s"'%x for x in M.ARMS_GROUPS)+']\nlocal BY_FACTION = {')
    rep('return [w, T[g][1]]','local img = T[g][1][t], d = sname(s)\n    if (d in ARMS && ARMS_GROUPS.find(g) != null) img = ARMS[d]\n    return [w, img]')
    # sname must be defined before titleWord uses it
    line=re.search(r'(?m)^local function sname\(s\).*\n',n)[0]; n=n.replace(line,''); rep('local function titleWord(f, s) {',line+'local function titleWord(f, s) {')
    out=Path(out); (out/'ui/ancillaries').mkdir(parents=True,exist_ok=True); (out/'script').mkdir(exist_ok=True)
    live={x.lower() for x in os.listdir(L/'ui/ancillaries')}
    for f,p in used.items():
        b=tga(p); q=L/'ui/ancillaries'/f
        assert f not in live or q.read_bytes()==b,('would overwrite',f)
        (out/'ui/ancillaries'/f).write_bytes(b)
    (out/'export_descr_ancillaries.txt').write_bytes(txt.encode('latin-1')); (out/'script/dlva_titles.nut').write_text(n,'utf-8',newline='')
    return changes,dict(used),raw,txt
if __name__=='__main__':
    c,u,raw,txt=build(R/'stage')
    with open(R/'stage/CHANGES.csv','w',newline='',encoding='utf-8') as f: csv.writer(f).writerows([('ancillary','old_picture','new_picture')]+c)
    print(len(c),'records;',len(u),'pictures',collections.Counter(x.split('_')[1] for x in u))
    print(collections.Counter(re.sub(r'^dlva_([a-z]+)_.*','\\1',x[0]) if x[0].startswith('dlva_') else 'retainer/relic' for x in c))
    strip=lambda t:re.sub(r'(?m)^(\s+Image\s+)\S+','\\1',t); assert strip(raw)==strip(txt); print('only Image lines differ')
