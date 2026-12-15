import os,json,hashlib,shutil,csv,struct
from PIL import Image,ImageFilter,ImageChops,ImageDraw,ImageFont
exec(open('levels.py').read())
U=r"C:\Users\ian_c\Documents\DLVA\work\art-inbox\landmarks-sepia-review-20261204\unzipped"
LIVE=r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
ST=r"C:\Users\ian_c\Documents\DLVA\work\landmark-sepia-stage-20261204"
EURO=['northern_european','southern_european','eastern_european','greek','middle_eastern']
WIN=(19,19,262,207)
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
# collect cards, newest batch wins
cards={}  # (lv,cult)->(batch,path,kind)
icons={}
for b in ['01','02','03','04','05']:
    m=json.load(open(os.path.join(U,b,'art-return-manifest.json'),encoding='utf-8'))
    for it in m['items']:
        f=it['file']; lv=it['id']
        if lv not in LEVELS: continue
        stem=os.path.basename(f)[:-4]
        kind='icon' if stem.endswith('_icon') else 'card'
        stem=stem.rsplit('_',1)[0]
        cult=None
        for c in CULTS:
            if stem.endswith('_'+c): cult=c
        d=cards if kind=='card' else icons
        d[(lv,cult)]=(b,os.path.join(U,b,f))
def src(d,lv,c):
    return d.get((lv,c)) or d.get((lv,None))
def paper_of(im):
    w,h=im.size; px=[]
    for x in range(0,w,8): px+= [im.getpixel((x,2)),im.getpixel((x,h-3))]
    for y in range(0,h,8): px+= [im.getpixel((2,y)),im.getpixel((w-3,y))]
    return tuple(sorted(p[i] for p in px)[len(px)*3//4] for i in range(3))
def whiten(im):
    p=paper_of(im)
    lut=[]
    for i in range(3): g=255.0/max(1,p[i]); lut+= [min(255,int(v*g+0.5)) for v in range(256)]
    return im.point(lut)
def crop_aspect(im,aw,ah):
    w,h=im.size
    if w/h>aw/ah: nw=round(h*aw/ah); x=(w-nw)//2; return im.crop((x,0,x+nw,h))
    nh=round(w*ah/aw); y=(h-nh)//2; return im.crop((0,y,w,y+nh))
def save_like(img,out,ref):
    r=Image.open(ref); info=r.info
    kw={}
    if info.get('compression')=='tga_rle': kw['compression']='tga_rle'
    kw['orientation']=info.get('orientation',-1)
    if 'id_section' in info: kw['id_section']=info['id_section']
    os.makedirs(os.path.dirname(out),exist_ok=True)
    img.convert('RGBA').save(out,format='TGA',**kw)
    # header verify
    a=open(ref,'rb').read(18); b=open(out,'rb').read(18)
    ha=(a[2],a[12:18]); hb=(b[2],b[12:18])
    assert ha==hb,(out,ha,hb)
def constructed(card,tpl):
    t=Image.open(tpl).convert('RGBA')
    pic=card.convert('RGB').resize(WIN[2:],Image.LANCZOS).convert('RGBA')
    t.paste(pic,WIN[:2])
    return t
def meso_cut(card,size):
    W,H=size; S=4
    im=crop_aspect(card.convert('RGB'),W,H).resize((W*S,H*S),Image.LANCZOS)
    p=paper_of(im)
    g=im.convert('L'); pl=int(0.299*p[0]+0.587*p[1]+0.114*p[2])
    d=g.point(lambda v: max(0,min(255,(pl-v-10)*6)))
    m=d.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(3))
    core=d.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
    dark=Image.new('RGB',im.size,(55,40,28))
    out=Image.composite(whiten(im),dark,core).convert('RGBA'); out.putalpha(m)
    return out.resize((W,H),Image.LANCZOS)
rows=[]; backups=[]
stage_data=os.path.join(ST,'data')
for (lv,cult0),(b,p) in sorted(cards.items()):
    if cult0: continue
for lv in LEVELS:
    cultures=EURO+(['mesoamerican'] if lv in('monks_mound','el_castillo') else [])
    for c in cultures:
        s=src(cards,lv,c)
        if not s: continue
        b,cp=s; card=Image.open(cp).convert('RGB')
        bd=f'ui/{c}/buildings'
        targets={'constructed':f'{bd}/#{c}_{lv}_constructed.tga','icon':f'{bd}/#{c}_{lv}.tga','construction':f'{bd}/construction/#{c}_{lv}.tga'}
        for st,rel in targets.items():
            ref=os.path.join(LIVE,rel)
            if not os.path.exists(ref): print('NO LIVE',rel); continue
            rsz=Image.open(ref).size
            isrc=src(icons,lv,c)
            if st=='constructed':
                img=constructed(card,ref); used=cp
            elif c=='mesoamerican':
                img=meso_cut(card,rsz); used=cp
            else:
                base=Image.open(isrc[1]).convert('RGB') if isrc else card
                used=isrc[1] if isrc else cp
                img=whiten(crop_aspect(base,*rsz).resize(rsz,Image.LANCZOS)).convert('RGBA')
            out=os.path.join(stage_data,rel)
            save_like(img,out,ref)
            rows.append((('data/'+rel),os.path.relpath(used,U),sha(out),c,lv,st,sha(ref)))
            bk=os.path.join(ST,'backup-original','data',rel)
            os.makedirs(os.path.dirname(bk),exist_ok=True); shutil.copy2(ref,bk)
            assert sha(bk)==sha(ref)
            backups.append(('data/'+rel,sha(ref)))
with open(os.path.join(ST,'MANIFEST.csv'),'w',newline='') as f:
    w=csv.writer(f); w.writerow(['path','source_card','sha256','culture','level','state','live_sha256_before'])
    w.writerows(rows)
print(len(rows),'files staged;',len(set(r[4] for r in rows)),'levels')
json.dump({'cards':{f'{k[0]}|{k[1]}':v for k,v in cards.items()},'icons':{f'{k[0]}|{k[1]}':v for k,v in icons.items()}},open('built.json','w'),indent=1)
