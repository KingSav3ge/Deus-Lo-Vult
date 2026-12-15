import os, hashlib, json, sys, glob
W=r"C:\Users\ian_c\Documents\DLVA\work"
G=r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
M=G+r"\mods\Deus_Lo_Vult_Ascendance_Beta_1180"
def sha(p):
    try: return hashlib.sha256(open(p,'rb').read()).hexdigest()[:8]
    except FileNotFoundError: return None
def live_of(rel):
    r=rel.replace('/','\\')
    for pre,root in (('data\\',M+'\\data\\'),('script\\',G+'\\script\\'),('game\\',G+'\\'),('mod\\',M+'\\')):
        if r.lower().startswith(pre): return root+r[len(pre):]
    for root in (M+'\\data\\', M+'\\', G+'\\script\\modules\\'):
        if os.path.exists(root+r): return root+r
    return M+'\\data\\'+r
since = 1765238400  # 2026-12-09 00:00Z
out=[]
for d in sorted(os.listdir(W)):
    for st in glob.glob(os.path.join(W,d,'stage*')):
        if not os.path.isdir(st) or 'WITHDRAWN' in st: continue
        if os.path.getmtime(st) < 1764892800: continue   # older than 12-05
        files=[]
        for root,_,fs in os.walk(st):
            for f in fs:
                if f.endswith(('.json','.md','.npz','.npy','.txt.bak')) and 'data' not in root and 'script' not in root: continue
                files.append(os.path.relpath(os.path.join(root,f),st))
        if not files or len(files)>3000: out.append((d,os.path.basename(st),len(files),'-','-','-')); continue
        eq=diff=miss=0; dl=[]
        for rel in files:
            a=sha(os.path.join(st,rel)); b=sha(live_of(rel))
            if b is None: miss+=1; dl.append('NEW '+rel)
            elif a==b: eq+=1
            else: diff+=1; dl.append(rel)
        out.append((d,os.path.basename(st),len(files),eq,diff,miss,dl[:6]))
for o in out: print(*o, sep=' | ')
