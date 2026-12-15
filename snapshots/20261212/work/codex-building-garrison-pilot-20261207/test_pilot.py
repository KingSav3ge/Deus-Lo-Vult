import sys
from pathlib import Path
import squirrel
w=Path(__file__).resolve().parent
module=(w/'dlva_building_reserve_pilot.nut').read_text()
realm=(w/'dlva_realm.nut.candidate').read_text(encoding='utf-8-sig')
squirrel.compile(realm,'realm-candidate.nut')
assert module.count('local LIVE = false')==1
pre=r'''
handlers <- {}
events <- {on=function(k,cb) {::handlers[k] <- cb}}
function println(v) {}
persistent <- {}
fakeCampaign <- {turnNumber=1,isOpen=true}
fakeBattle <- null
Campaign <- {current=function() {return ::fakeCampaign}}
Battle <- {current=function() {return ::fakeBattle}}
function makeFaction(n,i) {
    return {name=n,id=i,armyCount=0,armies=[],army=function(i){return armies[i]}}
}
eng <- makeFaction("england",1)
jer <- makeFaction("jerusalem",2)
other <- makeFaction("france",3)
mod <- "Deus_Lo_Vult_Ascendance_Beta_1180"
game <- {modName=function(){return ::mod}, factionCount=function(){return 3},
    faction=function(i){return [::eng,::jer,::other][i]}}
function makeBuilding(level,health=100){return {levelName=level,health=health}}
nextId <- 0
function makeArmy(f,x,y,n) {
    local a = {faction=f,tileX=x,tileY=y,unitCount=n,units=[],unit=function(i){return units[i]}}
    f.armies.append(a); ++f.armyCount
    a.createUnit <- function(n,exp,arm,wep,soldiers){
        local u={name="",id=++::nextId,type={name=n},valid=true,general=null,movePoints=100,
            parent=this,kill=function(){
                if(!valid)return false
                valid=false
                for(local qi=0; qi<parent.units.len(); ++qi)
                    if(parent.units[qi].id==id){parent.units.remove(qi); --parent.unitCount;return true}
                return false
            }}
        units.append(u); ++unitCount; return u
    }
    for(local i=0;i<n;++i)a.createUnit("Standing",0,0,0,-1)
    a.unitCount=n
    return a
}
function makeSite(f,x,y,castle,n){
    return {owner=f,tileX=x,tileY=y,isCastle=castle,army=makeArmy(f,x,y,n),siegeCount=1,
        b={}, buildingOfChain=function(k){return k in b ? b[k] : null},
        createGarrisonArmy=function(){army=::makeArmy(owner,tileX,tileY,0);return army}}
}
city <- makeSite(eng,2347,1123,false,3)
city.b.barracks <- makeBuilding("town_watch")
cast <- makeSite(jer,2958,775,true,4)
cast.b.castle_barracks <- makeBuilding("garrison_quarters")
cast.b.missiles <- makeBuilding("bowyer")
exactRegion <- true
stratMap <- {region=function(i){return {name=(i==1 && ::exactRegion?"Kent_Province":"Karak_Province")}},
    tile=function(x,y){
        if(x==2347 && y==1123)return {regionId=1,settlement=::city}
        if(x==2958 && y==775)return {regionId=2,settlement=::cast}
        return null
    }}
function startCity(){::handlers.startSiege(2347,1123)}
function startCast(){::handlers.startSiege(2958,775)}
function tick(){for(local i=0;i<30;++i)::handlers.campaignTick()}
function liftCity(){city.siegeCount=0;::handlers.endSiege(2347,1123);tick()}
'''
cases={
'dry run does not mutate':(False,'startCity();startCast();assert(city.army.unitCount==3 && cast.army.unitCount==4 && !dlvaBuildingReservePilotOwns(city));'),
'urban base and duplicate start':(True,'startCity();startCity();assert(city.army.unitCount==4 && city.army.unit(3).type.name=="Town Militia" && city.army.unit(3).movePoints==0 && dlvaBuildingReservePilotOwns(city));'),
'urban upgrade replaces the previous tier':(True,'city.b.barracks=makeBuilding("city_watch");startCity();assert(city.army.unitCount==5 && city.army.unit(3).type.name=="Town Militia" && city.army.unit(4).type.name=="Archer Militia");'),
'castle quarters produce trained spear, bowyer excludes peasants':(True,'startCast();assert(cast.army.unitCount==5 && cast.army.unit(4).type.name=="Sergeant Spearmen");'),
'castle chains stack with non-peasant range upgrade':(True,'cast.b.missiles=makeBuilding("practice_range");startCast();assert(cast.army.unitCount==6 && cast.army.unit(5).type.name=="Crossbowmen");'),
'damaged chain is excluded':(True,'city.b.barracks.health=99;startCity();assert(city.army.unitCount==3);'),
'wrong mod owner and region are excluded':(True,'mod="Vanilla";startCity();assert(city.army.unitCount==3);mod="Deus_Lo_Vult_Ascendance_Beta_1180";city.owner=other;startCity();assert(city.army.unitCount==3);city.owner=eng;exactRegion=false;startCity();assert(city.army.unitCount==3);'),
'full stack cap':(True,'city.army=makeArmy(eng,2347,1123,19);city.b.barracks=makeBuilding("city_watch");startCity();assert(city.army.unitCount==20);'),
'empty stack and no duplicates':(True,'city.army=null;startCity();startCity();assert(city.army.unitCount==1);'),
'lift and same-turn re-siege do not refill, next turn can':(True,'startCity();liftCity();assert(city.army.unitCount==3 && city.army.unit(2).type.name=="Standing");city.siegeCount=1;startCity();assert(city.army.unitCount==3);city.siegeCount=0;++fakeCampaign.turnNumber;tick();city.siegeCount=1;startCity();assert(city.army.unitCount==4);'),
'cleanup pauses in battle and handles capture':(True,'startCity();fakeBattle={};city.owner=other;tick();assert(city.army.unitCount==4);fakeBattle=null;tick();assert(city.army.unitCount==3);'),
'escaped tagged reserve cleaned but ordinary unit spared':(True,'startCity();city.army.tileX=0;tick();assert(city.army.unitCount==3);')
}
for name,(live,scenario) in cases.items():
    vm=squirrel.SQVM()
    script=pre+module.replace('local LIVE = false','local LIVE = true' if live else 'local LIVE = false')+scenario
    vm.execute(script)
    print('PASS:',name)
# A new VM with serialized scalar identity data must not raise a second company.
vm=squirrel.SQVM()
resume=r'''
local u=city.army.createUnit("Town Militia",0,0,0,-1)
u.name="DLVA Reserve Canterbury "+u.id
persistent.dlvaBuildingReservePilot <- {Canterbury={ownerId=1,turn=1,ended=false,units=[{id=u.id,name=u.name,type=u.type.name}]}}
startCity();assert(city.army.unitCount==4);liftCity();assert(city.army.unitCount==3);
'''
vm.execute(pre+module.replace('local LIVE = false','local LIVE = true')+resume)
print('PASS: emulated reload suppresses duplicate and cleans up tracked unit')
print(f'{len(cases)+1} passed (Squirrel VM with mocked M2EX bindings; no engine or save verification).')
