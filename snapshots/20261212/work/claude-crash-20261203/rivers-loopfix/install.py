"""python install.py apply | rollback   (game closed)"""
import hashlib,os,shutil,subprocess,sys
LIVE=r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\world\maps\base\map_features.tga'
HERE=os.path.dirname(os.path.abspath(__file__));NEW=os.path.join(HERE,'map_features.tga');BK=os.path.join(HERE,'backup','map_features.tga')
RWM=os.path.join(os.path.dirname(LIVE),'map.rwm')
sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()[:8]
if 'M2EX.exe' in subprocess.run(['tasklist','/FI','IMAGENAME eq M2EX.exe'],capture_output=True,text=True).stdout: sys.exit('Close the game first.')
if os.path.exists(RWM): os.makedirs(os.path.join(HERE,'backup'),exist_ok=True); shutil.move(RWM,os.path.join(HERE,'backup','map.rwm')); print('moved map.rwm to backup')
if sys.argv[1]=='apply':
    if sha(LIVE)!='fe0308ff': sys.exit('live file is %s, expected fe0308ff'%sha(LIVE))
    os.makedirs(os.path.dirname(BK),exist_ok=True);shutil.copy2(LIVE,BK);shutil.copyfile(NEW,LIVE)
elif sys.argv[1]=='rollback': shutil.copyfile(BK,LIVE)
print('live map_features.tga',sha(LIVE))
