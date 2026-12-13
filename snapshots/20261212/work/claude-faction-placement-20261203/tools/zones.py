import csv, collections, sys
rows=list(csv.DictReader(open('settlements-live.csv',encoding='utf-8')))
def zone(r):
    lo,la=float(r['lon']),float(r['lat'])
    if lo<-30: return 'Americas N' if la>=12 else 'Americas S/C'
    if la<18 and lo<60: return 'Africa sub-Sahara'
    if lo<12 and la<37: return 'Maghreb/Sahara W'
    if lo<25 and la<34 and lo>=12: return 'Libya/Sahara E'
    if lo<-5 and la>=37: return 'Atlantic/Iberia'
    if la>=58 and lo<60: return 'Scandinavia/far north'
    if lo<25 and la>=37: return 'W/C Europe'
    if lo>=20 and lo<45 and la>=46: return 'Rus/steppe'
    if lo>=20 and lo<30 and la>=37: return 'Balkans E'
    if lo>=25 and lo<45 and la>=36: return 'Anatolia/Caucasus'
    if lo>=25 and lo<37 and la>=18: return 'Egypt/Levant/Hejaz'
    if lo>=37 and lo<60 and la>=29 and la<38: return 'Jazira/Iraq/W Iran'
    if lo>=37 and lo<60 and la<29: return 'Arabia/Gulf'
    if lo>=45 and la>=38: return 'Caspian/C Asia/Siberia W'
    if lo>=60: return 'C Asia/Khurasan/East'
    return 'other'
z=collections.defaultdict(list)
for r in rows: z[zone(r)].append(r)
for k,v in sorted(z.items(),key=lambda kv:-len(kv[1])):
    reb=[r for r in v if r['owner']=='slave']; own=collections.Counter(r['owner'] for r in v if r['owner']!='slave')
    print(f"\n== {k}: {len(v)} settlements, {len(reb)} rebel; owners: {dict(own)}")
    if '-v' in sys.argv: print('   ', '; '.join(f"{r['settlement']}({r['rebels'][:-7]},{r['religion']})" for r in reb))
