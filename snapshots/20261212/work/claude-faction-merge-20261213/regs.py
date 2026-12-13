import sys,re
sys.path.insert(0,'../claude-faction-placement-20261203/tools')
from seats_live import seats
D="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
def regs(t=None):
    t=t or open(D+'/world/maps/base/descr_regions.txt',encoding='latin-1').read()
    L=t.replace('\r','').split('\n'); out={}
    for i,l in enumerate(L):
        m=re.match(r'\s+((?:\w+_Rebels)|brigands)\s*(;.*)?$',l)
        if m:
            j=i
            while L[j][:1].isspace() or not L[j] or L[j][0]==';': j-=1
            out[L[j].strip()]=dict(line=i,reb=m[1],town=L[i-2].strip())
    return out
def names():
    n={}
    for l in open(D+'/text/english/imperial_campaign_regions_and_settlement_names.txt',encoding='utf-16').read().split('\n'):
        m=re.match(r'\{([^}]+)\}\s*(.*)',l.strip())
        if m: n[m[1]]=m[2]
    return n
if __name__=='__main__':
    S=seats(D); R=regs(); N=names(); print(len(R))
    T=open(D+'/world/maps/campaign/imperial_campaign/descr_strat.txt',encoding='latin-1').read(); own={}
    for b in re.split(r'(?m)^faction\s+',T)[1:]:
        for r in re.findall(r'(?m)^\s*region\s+(\S+)',b.split('faction_relationships')[0]): own[r]=re.match(r'\w+',b)[0]
    for r,(x,y) in sorted(S.items(),key=lambda k:(k[1][0]//60,-k[1][1])):
        if r in R and (x>2560 or (x>2250 and y<900)): print(x,y,N.get(r,r),N.get(R[r]['town'],R[r]['town']),own.get(r),R[r]['reb'].replace('_Rebels',''),sep='|')
