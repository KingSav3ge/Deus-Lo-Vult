import re, os, sys
D = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
def rd(p):
    b=open(p,'rb').read()
    if b[:2] in (b'\xff\xfe',b'\xfe\xff'): return b.decode('utf-16')
    try: return b.decode('utf-8-sig')
    except: return b.decode('latin-1')
def nc(t): return "\n".join(l.split(';')[0] for l in t.splitlines())
sm = nc(rd(D+r"\descr_sm_factions.txt"))
blocks = re.split(r'^faction\s+', sm, flags=re.M)[1:]
fac = [b.split()[0].rstrip(',') for b in blocks]
missing = []
for b in blocks:
    f = b.split()[0].rstrip(',')
    for key in ('logo_index','small_logo_index','loading_logo','standard_index','rebel_standard_index'):
        m = re.search(r'^\s*'+key+r'\s+(\S+)', b, re.M)
        if m and ('/' in m[1] or '\\' in m[1] or m[1].lower().endswith('.tga')):
            p = os.path.join(D, m[1].replace('/', '\\'))
            if not os.path.exists(p) and not os.path.exists(os.path.join(D, '..', m[1])): missing.append((f, key, m[1]))
print('sm factions', len(fac)); print('missing logo files', len(missing)); [print('  ', *x) for x in missing[:20]]
win = nc(rd(D+r"\world\maps\campaign\imperial_campaign\descr_win_conditions.txt"))
wf = re.findall(r'^\s*(\w+)\s*$\s*^\s*(?:hold_regions|take_regions|short_campaign|outlive)', win, re.M)
wf2 = set(re.findall(r'^(\w+)\s*$', win, re.M)) - {'hold_regions','take_regions','short_campaign','outlive'}
strat = nc(rd(D+r"\world\maps\campaign\imperial_campaign\descr_strat.txt"))
def lst(k):
    m = re.search(r'^'+k+r'\s*$(.*?)^end', strat, re.M|re.S); return m[1].split() if m else []
play = lst('playable'); unl = lst('unlockable'); nonp = lst('nonplayable')
print('playable', len(play), 'unlockable', len(unl), 'nonplayable', len(nonp))
nowin = [f for f in play+unl if f not in wf2]
print('playable/unlockable without win conditions', len(nowin), nowin[:30])
txt = rd(D+r"\text\english\expanded.txt") if os.path.exists(D+r"\text\english\expanded.txt") else ''
keys = set(k.upper() for k in re.findall(r'\{(\w+)\}', txt))
cd = ''
for fn in ('campaign_descriptions.txt',):
    p = D+r"\text\english\\"+fn
    if os.path.exists(p): cd = rd(p)
cdk = set(k.upper() for k in re.findall(r'\{(\w+)\}', cd))
nopick = [f for f in play if not any(k.startswith('IMPERIAL_CAMPAIGN_'+f.upper()) for k in cdk)]
print('playable without imperial_campaign picker text', len(nopick), nopick[:30])
noname = [f for f in fac if f.upper() not in keys]
print('factions without expanded name key', len(noname), noname[:20])
