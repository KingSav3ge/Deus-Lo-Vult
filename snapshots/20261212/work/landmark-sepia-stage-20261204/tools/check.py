import json,os,hashlib,re,sys
from PIL import Image
U=r"C:\Users\ian_c\Documents\DLVA\work\art-inbox\landmarks-sepia-review-20261204\unzipped"
L=r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
exec(open(os.path.join(os.path.dirname(__file__),'levels.py')).read())
WONDERS=['tower_of_london','dome_of_the_rock','hagia_sophia','house_of_wisdom','kaaba','doges_palace','notre_dame','cordoba','kremlin']
out={}
seen={}
for b in ['01','02','03','04','05']:
    r={'problems':[],'cards':[]}
    mp=os.path.join(U,b,'art-return-manifest.json')
    m=json.load(open(mp,encoding='utf-8'))
    if m.get('format')!='dlva-art-return/1': r['problems'].append('bad format '+str(m.get('format')))
    listed={it['file']:it for it in m['items']}
    bfiles=['buildings/'+f for f in os.listdir(os.path.join(U,b,'buildings'))]
    for f in bfiles:
        if f not in listed: r['problems'].append('unlisted file '+f)
    for f,it in listed.items():
        p=os.path.join(U,b,f)
        if not os.path.exists(p): r['problems'].append('listed but missing '+f); continue
        mm=re.match(r'buildings/(.+?)_(card|icon)\.png$',f)
        if not mm: r['problems'].append('bad name '+f); continue
        stem,kind=mm.groups()
        lv=stem; cult=None
        if lv not in LEVELS:
            for c in CULTS:
                if lv.endswith('_'+c) and lv[:-len(c)-1] in LEVELS: lv,cult=lv[:-len(c)-1],c
        if lv not in LEVELS:
            r['problems'].append(f'{f}: id {lv} not a landmark level'+(' (EXISTING WONDER)' if any(w in lv for w in WONDERS) else ''))
        if it.get('id')!=lv: r['problems'].append(f'{f}: manifest id {it.get("id")} != {lv}')
        data=open(p,'rb').read(); sha=hashlib.sha256(data).hexdigest()
        if it.get('sha256') and it['sha256']!=sha: r['problems'].append(f'{f}: sha mismatch')
        im=Image.open(p); im.load()
        want=(1048,828) if kind=='card' else (312,248)
        info=dict(file=f,id=lv,culture=cult,kind=kind,size=im.size,mode=im.mode,sha=sha)
        if im.size!=want: r['problems'].append(f'{f}: size {im.size}')
        if im.mode not in('RGB','RGBA'): r['problems'].append(f'{f}: mode {im.mode}')
        if im.mode=='RGBA':
            a=im.getchannel('A').getextrema(); info['alpha']=a
            if a!=(255,255): r['problems'].append(f'{f}: not opaque {a}')
        icc=im.info.get('icc_profile'); info['icc']='sRGB' if icc and b'sRGB' in icc else ('none' if not icc else 'other')
        if info['icc']=='other': r['problems'].append(f'{f}: non-sRGB ICC')
        # sepia check: mean saturation / hue
        hsv=im.convert('RGB').resize((256,202)).convert('HSV')
        h,s,v=[list(ch.getdata()) for ch in hsv.split()]
        info['mean_sat']=round(sum(s)/len(s),1)
        hh=[x for x,ss in zip(h,s) if ss>20]
        info['hue_med']=sorted(hh)[len(hh)//2] if hh else None
        info['hue_spread_pct_outside']=round(100*sum(1 for x in hh if not (5<=x<=40))/max(1,len(hh)),1)
        # edge check for frame: compare border rows variance
        r['cards'].append(info)
        # targets
        for t in it.get('intended_targets',[]):
            c=t['culture']; l=t['level']; st=t['state']; pth=t['path_under_data']
            exp={'icon':f'ui/{c}/buildings/#{c}_{l}.tga','construction':f'ui/{c}/buildings/construction/#{c}_{l}.tga','constructed':f'ui/{c}/buildings/#{c}_{l}_constructed.tga'}.get(st)
            if pth!=exp: r['problems'].append(f'target path mismatch {pth} (expected {exp})')
            if not os.path.exists(os.path.join(L,pth)): r['problems'].append(f'target not live {pth}')
            if l!=lv: r['problems'].append(f'target level {l} != {lv}')
        r.setdefault('target_count',0); r['target_count']+=len(it.get('intended_targets',[]))
        key=(lv,cult,kind)
        if key in seen: r['problems'].append(f'DUPLICATE {key} also in batch {seen[key]}')
        seen.setdefault(key,[]); 
        seen[key]=b if not isinstance(seen[key],list) else b
    out[b]=r
json.dump(out,open(os.path.join(os.path.dirname(__file__),'check.json'),'w'),indent=1,default=str)
for b,r in out.items():
    print('==',b,'targets',r.get('target_count'),'problems',r['problems'])
    for c in r['cards']: print('  ',c['id'],c['culture'],c['size'],c['mode'],c.get('alpha'),c['icc'],'sat',c['mean_sat'],'hue',c['hue_med'],'off-hue%',c['hue_spread_pct_outside'])
