"""Read-only inventory of donor music: every track's path, size, md5, artist/title/album tags. -> music-merge/inventory.csv"""
import re,struct,csv,hashlib,glob,os
S=r'C:\Users\ian_c\Documents\DLVA\Sources'; L=r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\sounds\music'
def tags(h):
    d={}
    if h[-128:-125]==b'TAG':
        for k,a,b in(('TIT2',3,33),('TPE1',33,63),('TALB',63,93)): d[k]=h[-128+a:-128+b].split(b'\0')[0].decode('latin-1').strip()
    if h[:3]==b'ID3':
        for k in('TPE1','TIT2','TALB','TCOP','TCOM','COMM','TENC','WCOP','WOAS','WXXX'):
            i=h.find(k.encode(),0,20000)
            if i>0:
                n=struct.unpack('>I',h[i+4:i+8])[0]; v=h[i+10:i+10+min(n,400)]; e=v[:1]; v=v[1:]
                d[k]=(v.decode('utf-16','ignore') if e==b'\1' else v.decode('utf-8' if e==b'\3' else 'latin-1','replace')).replace('\0',' ').strip() or d.get(k,'')
    return d
R=[]
def add(src,p,h): d=tags(h); R.append([src,p,len(h)//1024,hashlib.md5(h).hexdigest()]+[d.get(k,'').replace('\n',' ')[:150] for k in('TPE1','TIT2','TALB','TCOM','TCOP','COMM')])
for s,i in(('BCBuff',r'\BCBuff\data\sounds\Music.idx'),('Tsardoms',r'\Tsardoms-3.0.15\Tsardoms-3.0\data\sounds\Music.idx')):
    b=open(S+i,'rb').read(); f=open(S+i[:-3]+'dat','rb')
    for m in re.finditer(rb'data/sounds/[\x20-\x7e]+?\.(mp3|wav|ogg)',b,re.I):
        o,n=struct.unpack('<2I',b[m.start()-24:m.start()-16]); f.seek(o); add(s,m.group().decode('latin-1')[len('data/sounds/music/'):],f.read(n))
for s,d in(('VKU',S+r'\vanilla_kingdoms_uncompromised\data\sounds\music'),('LIVE',L)):
    for p in sorted(glob.glob(glob.escape(d)+r'\*.mp3')): add(s,os.path.basename(p),open(p,'rb').read())
w=csv.writer(open('music-merge/inventory.csv','w',newline='',encoding='utf-8')); w.writerow('src path kb md5 artist title album composer copyright comment'.split()); w.writerows(R)
