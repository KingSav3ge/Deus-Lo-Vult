import "generalTitles/helper" as helper;
import "generalTitles/globals" as globals;
import "generalTitles/string_lib" as strlib;
//SERVICES

//const tables services
import "generalTitles/services/constant_tables/AnciByNamesService" as s_anciByNames;
import "generalTitles/services/constant_tables/AnciIgnoreService" as s_anciIgnore;
import "generalTitles/services/constant_tables/AnciLevelsService" as s_anciLevels;
import "generalTitles/services/constant_tables/AnciOverridesService" as s_anciOverrieds;
import "generalTitles/services/constant_tables/AnciTypesService" as s_anciTypes;

//runtime tables services
import "generalTitles/services/mutable_tables/AliveTrackService" as s_aliveTrack;
import "generalTitles/services/mutable_tables/ByNameTrackService" as s_byNameTrack;
import "generalTitles/services/mutable_tables/CurrentHolderService" as s_holderTrack;
import "generalTitles/services/mutable_tables/DisplayedTitleService" as s_displayedTitleTrack;
import "generalTitles/services/mutable_tables/HolderCountsService" as s_countTrack;

local p = helper.p;

function handle(general: instance, member: instance){
    //if no label - general never actually gained a title, thus he could not have hidden lastname
    local label: string|null = general.label;
    if(strlib.isNullOrEmpty(label)){
        p($"General '{general.displayName}' label is empty. Returning")
    }

    //get hidden byName(lastname) by label (if exist in first place) 
    local result: string|null = s_byNameTrack.get(label);
    if(result == null){
        p($"Label not found in byName track. Returning");
        return;
    }

    //if found, attach said lastname to family member
    member.lastName = result;
    p($"Attaching '{result} to member: '{member.displayName}''");
}

return{
    handle
}