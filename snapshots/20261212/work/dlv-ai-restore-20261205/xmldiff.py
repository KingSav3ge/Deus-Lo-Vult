import sys, re, xml.etree.ElementTree as ET
def load(p):
    t=open(p,encoding='utf-8',errors='replace').read(); t=re.sub(r'<!--.*?-->','',t,flags=re.S)
    t=re.sub(r'<?xml[^>]*?>','',t); r=ET.fromstring('<wrap>'+t+'</wrap>'); out={}
    def walk(e,path,cnt):
        for c in e:
            key=c.get('name') or c.get('type') or c.get('id')
            base=path+'/'+c.tag+('['+key+']' if key else '')
            cnt[base]=cnt.get(base,0)+1
            p2=base+('#%d'%cnt[base] if cnt[base]>1 else '')
            for k,v in c.attrib.items():
                if k in('name',):continue
                out[p2+'@'+k]=v
            if c.text and c.text.strip(): out[p2+'#text']=c.text.strip()
            walk(c,p2,{})
    walk(r,'',{}); return out
files=sys.argv[1:]; names=['vanilla','dlv6','bb']
ds=[load(f) for f in files]
keys=[]
for d in ds:
    for k in d:
        if k not in keys: keys.append(k)
n=0
for k in keys:
    vals=[d.get(k,'-') for d in ds]
    if len(set(vals))>1:
        n+=1; print(k,'|',' | '.join(vals))
print('diffs',n,'keys',len(keys))
