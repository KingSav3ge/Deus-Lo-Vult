import sys,re,glob,collections
sys.path.insert(0,'tools'); import metropolis_survey as m
sp=glob.glob(m.M+r'\world\maps\campaign\imperial_campaign\descr_strat.txt')[0]; st=m.strat(sp); nm=m.names()
rs=m.regions(m.M+r'\world\maps\base\descr_regions.txt')
t=open(sp,encoding='latin-1').read()
for w in ('huge_stone_wall','citadel','dungeon','execution','torture','university'): print(w,len(re.findall(r'type\s+\w+\s+'+w+r'\b',t)))
print('castle levels',collections.Counter(s.get('level') for s in st.values() if s['castle']),'city',collections.Counter(s.get('level') for s in st.values() if not s['castle']))
print('CASTLES'); print('; '.join('%s=%s %s %s %s'%(r,nm.get(c),st[r].get('level'),st[r].get('pop'),st[r]['fac']) for r,c,tg in rs if r in st and st[r]['castle'] and st[r].get('pop',0)>=3500))
want='Kaifeng Hangzhou Delhi Kyoto Angkor Kilwa Gao Ghana Kumbi Timbuktu Ife Benin Lalibela Adafa Axum Aksum Dongola Cahokia Tula Cholula Chichen Mayapan Tenochtitlan Azcapotzalco Chan Cuzco Cusco Vladimir Smolensk Chernigov Polotsk Krakow Cracow Buda Esztergom Gniezno Lund Roskilde Bergen Trondheim Nidaros Dublin Edinburgh York Winchester Ghazni Lahore Multan Kashgar Balasagun Bulgar Bolghar Ani Tarnovo Hamburg Lubeck Augsburg Nuremberg Aachen Santiago Burgos Leon Saragossa Zaragoza Mogadishu Zeila Kano Njimi Tortosa Tyre Ascalon Karak'.split()
print('WANT')
for r,c,tg in rs:
    n=nm.get(c) or c
    if any(re.search(r'\b'+w,n) for w in want): s=st.get(r,{}); print(r,'|',n,'|','castle' if s.get('castle') else 'city',s.get('level'),s.get('pop'),s.get('fac'))
