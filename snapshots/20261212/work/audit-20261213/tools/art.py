"""Missing-art check on live: unit cards, info cards, building icons, ancillary images, event pics, strat models. Read-only."""
import os,re,sys,glob,collections
G=r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'; D=G+r'\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
sys.path.insert(0,r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
import packreader
H=set()
for root in (D,G+r'\data'):
    for sub in ('ui','models_strat','menu','banners','loading_screen','DLV_ext'):
        for dp,_,fn in os.walk(os.path.join(root,sub)):
            for f in fn: H.add(os.path.relpath(os.path.join(dp,f),root).replace(os.sep,'/').lower())
src=open(r'C:\Users\ian_c\Documents\DLVA\work\claude-battle-check-20261209\check.py').read()
print([l for l in src.splitlines() if 'packreader.' in l][:4])
for pp in sorted(glob.glob(G+r'\packs\*.pack')):
    try:
        for e in packreader.Pack(pp).entries:
            n=e if isinstance(e,str) else e[0]; n=n.replace('\\','/').lower(); H.add(n[5:] if n.startswith('data/') else n)
    except Exception as x: print('pack',os.path.basename(pp),repr(x)[:120]); print([a for a in dir(packreader) if a[0]!='_'][:20]); break
print('files indexed',len(H))
rd=lambda p:"\n".join(l.split(';')[0].rstrip() for l in open(p,'rb').read().decode('latin-1').replace('\r','').split('\n'))
def show(t,x,n=15): x=sorted(x); print(f'[{len(x)}] {t}'); x and print('     ',' | '.join(map(str,x[:n])))
F=re.findall(r'(?m)^faction\s+([^\s,]+)',rd(D+r'\descr_sm_factions.txt')); SM=rd(D+r'\descr_sm_factions.txt'); cult={b.split()[0].rstrip(','):re.search(r'(?m)^culture\s+(\S+)',b)[1] for b in re.split(r'(?m)^faction\s+',SM)[1:]}
E=rd(D+r'\export_descr_unit.txt'); mc=collections.Counter(); mi=collections.Counter(); ex1=[]; ex2=[]; none=[]
for b in re.split(r'(?m)^type\s+',E)[1:]:
    ty=b.split('\n')[0].strip(); d=re.search(r'(?m)^dictionary\s+(\S+)',b)[1].lower(); ow=[x.strip() for x in re.search(r'(?m)^ownership\s+(.+)$',b)[1].split(',')]
    cd=re.search(r'(?m)^card_pic_dir\s+(\S+)',b); idr=re.search(r'(?m)^info_pic_dir\s+(\S+)',b); fs=set()
    for o in ow: fs|= set(F) if o=='all' else {o} if o in F else {f for f in F if cult[f]==o}
    for f in fs:
        if f'ui/units/{(cd[1].lower() if cd else f)}/#{d}.tga' not in H and f'ui/units/mercs/#{d}.tga' not in H: mc[f]+=1; ex1.append((f,ty))
        if f'ui/unit_info/{(idr[1].lower() if idr else f)}/{d}_info.tga' not in H and f'ui/unit_info/merc/{d}_info.tga' not in H: mi[f]+=1; ex2.append((f,ty))
print('unit card gaps',len(ex1),mc.most_common(8)); show('units with a card gap',{t for f,t in ex1}); print('info gaps',len(ex2),mi.most_common(8)); show('units with info gap',{t for f,t in ex2})
B=rd(D+r'\export_descr_buildings.txt'); cs=sorted(set(cult.values())); lv=[];
for m in re.finditer(r'(?m)^\s*levels\s+(.+)$',B): lv+=m[1].split()
for pat,lab in (('#{c}_{l}.tga','icon'),('#{c}_{l}_constructed.tga','constructed')):
    miss=collections.defaultdict(list)
    for l in lv:
        for c in cs:
            if f'ui/{c}/buildings/'+pat.format(c=c,l=l.lower()) not in H: miss[l].append(c)
    show(f'building levels missing {lab} in some culture',[f'{l}:{len(v)}' for l,v in miss.items()],30); show(f'  missing {lab} in ALL cultures',[l for l,v in miss.items() if len(v)==len(cs)],30)
A=rd(D+r'\export_descr_ancillaries.txt'); im=set(re.findall(r'(?m)^\s*Image\s+(\S+)',A)); show('ancillary images missing',{i for i in im if 'ui/ancillaries/'+i.lower() not in H})
S=rd(D+r'\descr_model_strat.txt'); r=set(x.replace('\\','/').lower() for x in re.findall(r'(data/[\w/\. \-]+?\.(?:tga|cas))',S));
have=lambda x: x[5:] in H or x[5:]+'.dds' in H or os.path.exists(os.path.join(D,x[5:]))
show('descr_model_strat files missing',{x for x in r if not have(x)})
C=rd(D+r'\descr_character.txt'); mdl=set(re.findall(r'(?m)^type\s+(\S+)',S)); show('descr_character strat models undefined',set(re.findall(r'(?m)^strat_model\s+(\S+)',C))-mdl)
cs2=open(D+r'\world\maps\campaign\imperial_campaign\campaign_script.txt',encoding='latin-1').read(); he=set(re.findall(r'(?m)^\s*historic_event\s+(\w+)',cs2))
ep=[h for h in he if not any(f'ui/{c}/eventpics/{h.lower()}.tga' in H for c in cs)]; print('historic events',len(he)); show('historic events with no picture in any culture',ep,10)
show('captain card absent (mod+packs)',[f for f in F if f'ui/captain banners/captain_card_{f}.tga' not in H],30); show('captain cards for names that are no longer factions',{os.path.basename(x)[13:-4] for x in H if x.startswith('ui/captain banners/captain_card_') and not x.endswith('_rebel.tga') and os.path.basename(x)[13:-4] not in F},40)
for pat in ('loading_screen/symbols/symbol128_{f}.tga','menu/symbols/fe_buttons_48/symbol48_{f}.tga','menu/symbols/fe_symbols_48/symbol48_{f}.tga','ui/faction_symbols/{f}.tga','menu/symbols/fe_buttons_24/symbol24_{f}.tga'): show('absent '+pat,[f for f in F if pat.format(f=f) not in H],8)
