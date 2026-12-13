"""settlements-live.csv + display names -> settlements-live-named.csv. usage: named_csv.py LIVE_DATA"""
import sys,csv,re,os
M=sys.argv[1]; p=M+'/text/imperial_campaign_regions_and_settlement_names.txt'
t=open(p,'rb').read().decode('utf-16'); N=dict(re.findall(r'^\{(\w+)\}([^\r\n]*)',t,re.M))
R=list(csv.DictReader(open('settlements-live.csv',encoding='utf-8')))
w=csv.DictWriter(open('settlements-live-named.csv','w',newline='',encoding='utf-8'),fieldnames=list(R[0].keys())+['sname','rname'])
w.writeheader(); seen={}
for r in R:
  r['sname']=N.get(r['settlement'],r['settlement']).strip() or r['settlement']; r['rname']=N.get(r['region'],r['region']).strip()
  if r['sname'] in seen: r['sname']=r['settlement']   # duplicate display names fall back to the id
  seen[r['sname']]=1; w.writerow(r)
print(len(R))
