# formables/dormant-win-src.txt (settlement names) -> formables/dormant-wincond-rows.txt (region ids) for build_wincond's table
import csv
by={}
for r in csv.DictReader(open('settlements-live-named.csv',encoding='utf-8')): by.setdefault(r['sname'],[]).append(r['region'])
def cv(x):
    out=[]
    for n in x.split(','):
        m=by.get(n.strip(),[]); assert len(m)==1,(n,m); out.append(m[0])
    return ','.join(out)
rows=[]
for l in open('formables/dormant-win-src.txt',encoding='utf-8'):
    f,t,s,lh=l.rstrip('\n').split('|'); rows.append('|'.join([f,t,cv(s),cv(lh)]))
open('formables/dormant-wincond-rows.txt','w',encoding='utf-8').write('# dormant breakaway/colony slots (2026-12-05)\n'+'\n'.join(rows)+'\n'); print(len(rows),'win rows')
