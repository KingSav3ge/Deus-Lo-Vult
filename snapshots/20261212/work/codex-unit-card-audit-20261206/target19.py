from pathlib import Path
import csv,json,hashlib,subprocess,zlib,struct
W=Path(__file__).parent
M=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
j=json.loads((W.parent/'codex-art-text-install-20261206'/'UNIT-ART-TARGETS.json').read_text(encoding='utf-8-sig'))
receipt=json.loads((W.parent/'claude-unit-art-gaps-20261205'/'INSTALL-RECEIPT.json').read_text(encoding='utf-8-sig'))
rece=[]
for r in receipt['added']:
 p=M/r['path']
 status='same' if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'] else ('different hash' if p.exists() else 'missing')
 rece.append(dict(**r,status=status))
with (W/'PRIOR-ART-RECEIPT-READBACK.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,list(rece[0]));w.writeheader();w.writerows(rece)
print('receipt',len(rece),sum(r['status']=='same' for r in rece),flush=True)
rows=[]
width,height=130,155
sheet=bytearray([217]*(width*8*height*5*3))
black=bytes((36,36,36))
for idx,(key,v) in enumerate(j.items()):
 exact={}
 for kind, owners in [('units','#'),('unit_info','')]:
  paths=[]
  for p in v['paths'][kind]:
   a=M/p
   if a.exists():paths.append(a)
  exact[kind]=paths
  if not paths:continue
  p=paths[0]
  typnum=int(kind=='unit_info')
  it=2*idx+typnum
  x0=it%8*width;y0=it//8*height
  cmd=['ffmpeg','-v','error','-i',str(p),'-vf',f'scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=#242424','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-']
  try: img=subprocess.check_output(cmd,stderr=subprocess.STDOUT)
  except subprocess.CalledProcessError as e: print(p,e.output);continue
  if len(img)!=width*height*3:print(p,len(img));continue
  for i in range(height):
   dst=((y0+i)*width*8+x0)*3
   sheet[dst:dst+width*3]=img[i*width*3:(i+1)*width*3]
 def joined(kind):return ' | '.join(str(p.relative_to(M)) for p in exact[kind])
 rows.append(dict(sheet_sample=str(idx+1),dictionary=key,type=v['type'],category=v['category'],game_class=v['class'],soldier=v['soldier'],mount=v['mount'],stat_pri=v['stat_pri'],stat_sec=v['stat_sec'],owners=v['ownership'],existing_cards=len(exact['units']),card_paths=joined('units'),existing_infos=len(exact['unit_info']),info_paths=joined('unit_info')))
with (W/'TARGET-19-LIVE-READBACK.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def chunk(n,d):return struct.pack('>I',len(d))+n+d+struct.pack('>I',zlib.crc32(n+d))
png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width*8,height*5,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+sheet[i:i+width*8*3] for i in range(0,len(sheet),width*8*3))))+chunk(b'IEND',b'')
(W/'TARGET-19-VISUAL-SHEET.png').write_bytes(png)
for r in rows: print(r['sheet_sample'],r['dictionary'],r['existing_cards'],r['existing_infos'],r['soldier'],r['mount'])

