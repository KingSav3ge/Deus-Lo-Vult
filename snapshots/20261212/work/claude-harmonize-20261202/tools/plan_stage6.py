"""Build stage6 merge PLAN: hand merges + low-detail open-land slave village pairs until TARGET settlements.
usage: plan_stage6.py ADJ.json HAND.txt N_SETTLED_AFTER_RESTORE TARGET OUT.json"""
import sys,csv,json
A,HAND,N,TGT,OUT=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
L=json.load(open(A));T=json.load(open('terrain.json'))
R={r['region']:r for r in csv.DictReader(open('../eu5-reference/dlva_regions_vs_eu5.csv',encoding='utf-8'))}
def ratio(r):
    x=R.get(r,{}).get('ratio_to_median','');return float(x) if x else 0.0
merges=[];used=set()
for l in open(HAND):
    a,k=l.split()
    assert L['owner'].get(a)==L['owner'].get(k) and a in L['adj'] and k in L['adj'][a], (a,k)
    merges.append({'sector':'eu5','keeper':k,'absorbed':a});used|={a,k}
cand=[]
for a,nbs in L['adj'].items():
    if L['owner'].get(a)!='slave' or L['level'].get(a)!='village': continue
    for b,cnt in nbs.items():
        if b<=a or L['owner'].get(b)!='slave' or L['level'].get(b)!='village' or cnt<8: continue
        ta,tb=T.get(a,{}),T.get(b,{})
        lat=(ta.get('lat',0)+tb.get('lat',0))/2;lon=(ta.get('lon',0)+tb.get('lon',0))/2;op=(ta.get('open',0)+tb.get('open',0))/2
        if (op>=0.5 or abs(lat)>=58) and not (-80<lon<-34 and -20<lat<12) and not (5<lon<35 and -12<lat<8) and not (-20<lon<52 and -35<lat<15):
            cand.append((ratio(a)+ratio(b),a,b))
cand.sort()
need=N-TGT-len(merges)
for s,a,b in cand:
    if need<=0: break
    if a in used or b in used: continue
    k,x=(a,b) if L['tiles'].get(a,0)>=L['tiles'].get(b,0) else (b,a)
    merges.append({'sector':'eu5-fill','keeper':k,'absorbed':x,'eu5_ratio_sum':round(s,2)});used|={a,b};need-=1
json.dump({'target':TGT,'merges':merges},open(OUT,'w'),indent=1)
print('merges',len(merges),'-> settlements',N-len(merges),'| fill', sum(1 for m in merges if m['sector']=='eu5-fill'))
for m in merges: print(' ',m['absorbed'],'->',m['keeper'],m.get('eu5_ratio_sum',''))
