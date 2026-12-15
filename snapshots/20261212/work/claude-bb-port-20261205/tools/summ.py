import re,sys
L=open(r"C:\Users\ian_c\Documents\DLVA\Sources\DLVBB4.36\DLVBB4.6\data\world\maps\campaign\imperial_campaign\campaign_script.txt",encoding='latin-1').read().split('\n')
a,b=int(sys.argv[1]),int(sys.argv[2]); lim=int(sys.argv[3]) if len(sys.argv)>3 else 400
seen=set(); out=[]
for i in range(a-1,b):
    s=L[i].strip()
    if not s or s.startswith(';;;'): continue
    # collapse numeric variants
    k=re.sub(r'-?\d+','N',s)
    if k in seen: continue
    seen.add(k); out.append('%d: %s'%(i+1,L[i].rstrip()))
print('\n'.join(out[:lim]))
