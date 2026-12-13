"""Stage the four script fixes for the globe map (12-12). Patches the LIVE modules, so other installs survive."""
import sys,re,json,hashlib,collections,numpy as np
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).parent)); import build_reveal as B, lonlat
GAME=Path('C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War'); MODS=GAME/'script/modules'
ST=Path(__file__).resolve().parent.parent/'stage'; BASE={}
def rd(n): return (MODS/n).read_bytes().decode('utf-8')
def wr(n,t):
    p=ST/'script/modules'/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(t.encode('utf-8'))
    BASE['script\\modules\\'+n]=hashlib.sha256((MODS/n).read_bytes()).hexdigest()
def sub(t,a,b):
    if '\r\n' in t: a=a.replace('\n','\r\n'); b=b.replace('\n','\r\n')
    assert t.count(a)==1,(t.count(a),a[:80]); return t.replace(a,b)
def block(t,name,new):
    m=re.search(r'^local '+name+r' = \{\r?\n.*?^\}',t,re.M|re.S); assert m,name
    nl='\r\n' if '\r\n' in t else '\n'; return t[:m.start()]+nl.join(new)+t[m.end():]
v,k,H,W,new,pos,drop=lonlat.fit()
code=k[::-1]; sea=code==B.SEA                                   # row 0 = y 0
g=np.array(Image.open(B.MOD/'world/maps/base/map_ground_types.tga').convert('RGB')).astype(np.int64)[::-1][1::2,1::2][:H,:W]
gc=(g[:,:,0]<<16)|(g[:,:,1]<<8)|g[:,:,2]; deep=(gc==(128<<16))|(gc==(64<<16))
print('deep share of sea',round(float((deep&sea).sum()/sea.sum()),3))
near=np.zeros_like(sea)
for dy in range(-3,4):
    for dx in range(-3,4): near|=np.roll(np.roll(~sea,dy,0),dx,1)
yi=np.minimum(np.arange(H)//8,v.shape[0]-1); xi=np.arange(W)//8; lon=v[yi][:,xi,0]; lat=v[yi][:,xi,1]
m=deep&sea&~near&(lon>=-72)&(lon<=-12)&(lat>=5)&(lat<=62)&(np.arange(W)[None,:]<2100)
rows={}
for y in range(H):
    if m[y].any(): rows[y]=np.flatnonzero(np.diff(np.concatenate(([0],m[y].view(np.int8),[0])))).tolist()
xs=np.arange(1350,1850,8); ny=[int(np.argmin(abs(lat[:,x]-58))) for x in xs]; NORSE=int(np.median(ny)); print('lat 58 y range',min(ny),max(ny),NORSE,'ocean tiles',int(m.sum()))
am=[r for r in new if pos[r][0]<-30]; main=[new[r][0] for r in am if new[r][0]<2950]; ow=[new[r][0] for r in new if pos[r][0]>=-30 and new[r][0]<2950]
print('americas max x',max(main),'old world min x',min(ow)); assert max(main)<1349<=min(ow)
ry=int(np.median([new[r][1] for r in new if abs(pos[r][1]-47)<.8 and 0<pos[r][0]<20]))
by={r['rgb']:r['name'] for r in B.parse_regions(B.MOD/'world/maps/base/descr_regions.txt')}; adj=collections.defaultdict(set); coast=set()
for a,b in((code[:,:-1],code[:,1:]),(code[:-1,:],code[1:,:])):
    d=a!=b
    for p,q in set(zip(a[d].tolist(),b[d].tolist())):
        rp,rq=by.get(p),by.get(q)
        if rp and rq: adj[rp].add(rq); adj[rq].add(rp)
        elif rp and q==B.SEA: coast.add(rp)
        elif rq and p==B.SEA: coast.add(rq)
q=lambda s:'"'+s+'"'
t=rd('dlva_tech.nut')
t=sub(t,'local GEO = { contactX = 1956, norseY = 1239, reformY = 1046 }','local GEO = { contactX = 1400, norseY = %d, reformY = %d }'%(NORSE,ry))
t=block(t,'ADJ',['local ADJ = {']+['    [%s] = [%s],'%(q(r),', '.join(q(x) for x in sorted(adj[r]))) for r in sorted(new)]+['}'])
t=block(t,'RTILE',['local RTILE = {']+['    [%s] = [%d, %d],'%(q(r),*new[r]) for r in sorted(new)]+['}'])
t=block(t,'OCEAN',['local OCEAN = {']+['    [%d] = [%s],'%(y,', '.join(map(str,r))) for y,r in rows.items()]+['}'])
t,n=re.subn(r'^local COAST = \{.*\}',lambda _:'local COAST = {'+', '.join('[%s] = true'%q(r) for r in sorted(coast))+'}',t,flags=re.M); assert n==1
t=sub(t,'\nlocal RTILE = {','\n::dlvaIsAmericas <- function(regionName) { return regionName in AMERICAS }   // dlva_ventures reads this\nlocal RTILE = {')
wr('dlva_tech.nut',t)
t=rd('dlva_ventures.nut')
t=sub(t,'local AMERICAS_X = 1956                   // dlva_tech GEO.contactX: west of it is the New World\n','''// The New World is decided by the region itself, never by a map coordinate: the 12-10 globe map moved
// Europe west of the old x = 1956 line and every western realm chartered a "venture" at home.
local function inAmericas(r) { try { return ::dlvaIsAmericas(r.name) } catch (e) { return false } }
''')
t=sub(t,'''        local x = 9999
        try { x = r.settlementX } catch (e) {}
''','')
t=sub(t,'if (x < AMERICAS_X && oldWorld) {','if (oldWorld && inAmericas(r)) {')
t=sub(t,'if (!(fk in S.venture) && I().once("venture:" + fk))','''// a first holding is one taken during the campaign, not land held since the start
            if (!(fk in S.venture) && k in S.owners && S.owners[k] != own && I().once("venture2:" + fk))''')
t=sub(t,'''    // 29 + 30: ownership changes
    local holders = {}
''','''    // 29 + 30: ownership changes
    local holders = {}
    // saves from before 12-12 carry ventures chartered in Europe: forget them
    local stale = []
    foreach (fk, v in S.venture) { local vr = I().region(v.region); if (vr == null || !inAmericas(vr)) stale.append(fk) }
    foreach (fk in stale) S.venture.$rawdelete(fk)
''')
t=sub(t,'''        accept = function(d) {
            local s = I().settlementOf(I().region(d.region))
            if (s == null || I().ownerId(s) != d.fid) return
            try { s.taxLevel = 0 } catch (e) {}''','''        accept = function(d) {
            local s = I().settlementOf(I().region(d.region))
            if (s == null || I().ownerId(s) != d.fid || !inAmericas(I().region(d.region))) return
            try { s.taxLevel = 0 } catch (e) {}''')
t=sub(t,'''            local s = I().settlementOf(I().region(d.region))
            if (s != null) try { s.turmoil = s.turmoil + 1 } catch (e) {}
            st().venture''','''            local s = I().settlementOf(I().region(d.region))
            if (!inAmericas(I().region(d.region))) return
            if (s != null) try { s.turmoil = s.turmoil + 1 } catch (e) {}
            st().venture''')
wr('dlva_ventures.nut',t)
t=rd('dlva_culture_depth.nut')
t=sub(t,'id = "peoples", title = "Peoples of the Realm", order','id = "peoples", name = "Peoples", title = "Peoples of the Realm", subtitle = "Regional peoples, traditions, and mood", order')
wr('dlva_culture_depth.nut',t)
t=rd('dlva_00_ui_compat.nut')
t=sub(t,'''        local cx = bx + 8
        foreach (t in K.tabs) {
            local on''','''        local cx = bx + 8
        // The game's own scrolls open under this corner: give way while one is up, unless a DLVA screen is open.
        if (barOn) foreach (t in K.tabs) {
            local on''')
t=sub(t,'        U.box(bx, by, bw, bh, [20, 15, 11, 150]','        local barOn = !K.scrollUp() || K.open != null\n        if (barOn) U.box(bx, by, bw, bh, [20, 15, 11, 150]')
t=sub(t,'K.label(tab.subtitle, x + 118','K.label(("subtitle" in tab) ? tab.subtitle : "", x + 118')
t=sub(t,'''    K._draw <- function() {
''','''    // Is one of the game's large scrolls open? Checked every tenth frame.
    local SCROLLS = ["faction_summary_scroll", "combined_overview_scroll", "combined_listview_scroll", "diplomacy_overview_scroll",
        "diplomacy_scroll", "pope_overview_scroll", "college_of_cardinals_scroll", "finance_scroll", "trade_summary_scroll",
        "family_tree_scroll", "faction_ranking_scroll", "faction_events_scroll", "missions_scroll", "own_settlement_info_scroll",
        "enemy_settlement_info_scroll", "advanced_settlement_info_scroll", "building_browser_scroll", "building_info_scroll",
        "unit_info_scroll", "own_army_info_scroll", "enemy_army_info_scroll", "own_garrison_info_scroll", "own_navy_info_scroll",
        "own_named_character_info_scroll", "enemy_character_info_scroll", "own_agent_info_scroll", "agent_info_scroll",
        "fort_info_scroll", "landmark_info_scroll", "field_construction_scroll", "help_scroll"]
    local seen = { tick = 0, up = false, name = "" }
    K.scrollUp <- function() {
        seen.tick++
        if (seen.tick % 10 != 1) return seen.up
        local got = ""
        foreach (n in SCROLLS) {
            try { local e = ::ui.element(n); if (e != null && e.valid == true && e.width > 0) { got = n; break } } catch (e) {}
        }
        if (got != seen.name) log(got == "" ? "bar shown" : "bar hidden under " + got)
        seen.name = got; seen.up = got != ""
        return seen.up
    }
    K._draw <- function() {
''')
wr('dlva_00_ui_compat.nut',t)
import shutil
cs='mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/campaign/imperial_campaign/campaign_script.txt'
d=ST/cs; d.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(ST.parent/'out/stage-cs/campaign_script.txt',d)
BASE[cs.replace('/','\\')]=json.load(open(ST.parent/'out/stage-cs/BASE.json'))['base_sha256']
o=np.zeros((H,W,3),np.uint8); o[~sea]=(60,60,50); o[m]=(60,120,220); o[m&(np.arange(H)[:,None]>=NORSE)]=(120,220,220); Image.fromarray(o[::-1][::2,::2]).crop((0,0,1200,875)).save(ST.parent/'out/ocean.png')
json.dump(BASE,open(ST/'BASE.json','w'),indent=1); print('staged',len(BASE))
