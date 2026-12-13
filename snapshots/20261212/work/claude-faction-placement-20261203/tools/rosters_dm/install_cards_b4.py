# Run on Ian's PC (Python 3) with the game closed:  python install_cards_b1.py "<mod folder>" CARD-PLAN-B1.json [--dry-run]
# <mod folder> = C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180
# For each plan entry, copies #<dictionary>.tga plus its _ug*/[b]/[c] variants from the first folder in "search"
# that has the base card into data\ui\units\<faction>\. Never overwrites. Writes CARDS-RECEIPT-DORM.json (list of new files = rollback).
import os,sys,json,re,shutil
mod,planp=sys.argv[1],sys.argv[2];dry='--dry-run' in sys.argv
U=os.path.join(mod,'data','ui','units');plan=json.load(open(planp))
cache={}
def files(folder):
    if folder not in cache:
        p=os.path.join(U,folder);cache[folder]=os.listdir(p) if os.path.isdir(p) else []
    return cache[folder]
new=[];missing=[];fallback=[]
for e in plan:
    d=e['dict'].lower();rx=re.compile(r'^#'+re.escape(d)+r'(_ug\d+)?( \[[a-z]\])?\.tga$',re.I)
    src=None
    for folder in e['search']:
        hits=[f for f in files(folder) if rx.match(f)]
        if any(f.lower()=='#'+d+'.tga' for f in hits): src=(folder,hits);break
    if not src:  # fallback: any folder that has the card (alphabetical), recorded as a stand-in source
        for folder in sorted(os.listdir(U)):
            hits=[f for f in files(folder) if rx.match(f)]
            if any(f.lower()=='#'+d+'.tga' for f in hits): src=(folder,hits);fallback.append((e['faction'],e['unit'],folder));break
    if not src: missing.append((e['faction'],e['unit']));continue
    dst=os.path.join(U,e['faction']);os.makedirs(dst,exist_ok=True) if not dry else None
    for f in src[1]:
        t=os.path.join(dst,f)
        if os.path.exists(t) or t in new: continue
        if not dry: shutil.copy2(os.path.join(U,src[0],f),t)
        new.append(t)
json.dump({'new_files':new,'no_card_found':missing,'found_in_other_folder':fallback},open('CARDS-RECEIPT-DORM.json','w'),indent=1)
print(('would copy ' if dry else 'copied ')+str(len(new))+' files; no card found for '+str(len(missing))+': '+str(missing[:10]))
