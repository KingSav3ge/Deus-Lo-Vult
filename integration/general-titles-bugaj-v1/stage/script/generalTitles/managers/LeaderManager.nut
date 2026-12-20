import "generalTitles/helper" as helper;
import "generalTitles/globals" as globals;
import "generalTitles/string_lib" as strlib;

//SERVICES

//const tables services
import "generalTitles/services/constant_tables/LeaderIgnore" as s_leaderIgnore;

//mutable tables services
import "generalTitles/services/mutable_tables/LeaderCountsService" as s_leaderCounts;
import "generalTitles/services/mutable_tables/LeaderTrackService" as s_leaderTrack;

//MANAGERS

import "generalTitles/managers/GeneralNameManager" as m_namer;


//local impl of print 
local p = function(msg: string){
    helper.p($"[LEADER_MANAGER]{msg}");
}

local addCountToLeader;
local appendAndGetCount;
local removeCountFromLeader;
local handleDeath;

addCountToLeader = function(general: instance, faction: instance){
    local factionKey: string = faction.name;
    local isIgnored: bool = s_leaderIgnore.isFound(factionKey)

    if(isIgnored){
        p($"Counts for '{factionKey}' are ignored.");
        return;
    }

    

    if(strlib.isNullOrEmpty(general.label))
        helper.setCharacterLabel(general);

    local label: string|null = general.label;
    //asserting that general has not displayed title in this moment(check event callback in 'script.nut' file)
    local name: string = general.displayFirstName;
    p($"General d. firstname: '{name}'");
    local previousCount: number|null = s_leaderTrack.get(label, factionKey);
    if(previousCount != null){
        p("Pervious count found")
        local newName: string = m_namer.applyCount(name, previousCount);
        general.shortName = newName;
        return;
    }
    local newCount: number = appendAndGetCount(factionKey, name);
    local newName: string = m_namer.applyCount(name, newCount);
    general.shortName = newName;
}

removeCountFromLeader = function(general: instance, faction: instance){
    local factionKey: string = faction.name;       
    local isIgnored: bool = s_leaderIgnore.isFound(factionKey)

    if(isIgnored){
        p($"Counts for '{factionKey}' are ignored.");
        return;
    }

    local name: string = general.displayFirstName;
    local newName: string = m_namer.removeCount(name);
    general.shortName = newName;
}


appendAndGetCount = function(factionKey: string, name: string): number{
    local count: number = s_leaderCounts.add(factionKey, name);
    return count;
}

handleDeath = function(general: instance) {
    
    local label: string|null = general.label;
    if(strlib.isNullOrEmpty(label))
        return;

    s_leaderTrack.remove(label);
}

return {
    addCountToLeader,
    removeCountFromLeader,
    handleDeath
}