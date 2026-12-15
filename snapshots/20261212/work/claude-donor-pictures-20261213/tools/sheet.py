import csv,sys
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1]/'stage'
by={}
for r in csv.DictReader(open(R/'CHANGES.csv',encoding='utf-8')): by.setdefault(r['new_picture'],[]).append(r['ancillary'].replace('dlva_',''))
fs=sorted((R/'ui/ancillaries').glob('*.tga')); C=19; W,H=100,118
im=Image.new('RGB',(C*W,-(-len(fs)//C)*H),(45,45,45)); d=ImageDraw.Draw(im)
for i,f in enumerate(fs):
    x,y=i%C*W,i//C*H; im.paste(Image.open(f).convert('RGB').resize((66,82),Image.LANCZOS),(x+16,y+2))
    u=by.get(f.name,['(by owner)']); d.text((x+2,y+85),u[0][:16],fill='white'); d.text((x+2,y+97),('+%d more'%(len(u)-1)) if len(u)>1 else '',fill='silver')
im.save(R/'PICTURES.png')
