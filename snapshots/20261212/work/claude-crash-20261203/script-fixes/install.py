"""python install.py apply | rollback  (game closed). Fixes compile errors in dlva_faiths.nut and dlva_local_names.nut."""
import os,shutil,subprocess,sys
G=r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\script\modules'
H=os.path.dirname(os.path.abspath(__file__));BK=os.path.join(H,'backup');F=['dlva_faiths.nut','dlva_local_names.nut']
if 'M2EX.exe' in subprocess.run(['tasklist','/FI','IMAGENAME eq M2EX.exe'],capture_output=True,text=True).stdout: sys.exit('Close the game first.')
if sys.argv[1]=='apply':
    os.makedirs(BK,exist_ok=True)
    for f in F: shutil.copy2(os.path.join(G,f),os.path.join(BK,f)); shutil.copyfile(os.path.join(H,f),os.path.join(G,f)); print('installed',f)
else:
    for f in F: shutil.copyfile(os.path.join(BK,f),os.path.join(G,f)); print('restored',f)
