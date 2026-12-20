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

// enums
import "generalTitles/enums" as enums;

//others
import "generalTitles/managers/GeneralNameManager" as m_namer;

//if key not found, returns null
local getItem = helper.getNullable;

// persistent
local pers = ::persistent;

// print
local p = helper.p;

//forward func declarations
local handleTitleTransferFromPerviousOwner;
local getCharacterTitles;
local getCharacterHighestLevelTitle;
local applyTitleToGeneral;
local refreshTitle;
local removeTitleFromGeneral;
local isCountableOrNullIfIgnore;
local getSanatizedName;
local getIfInAliveTrack;
local increaseCountForName;
local handleDeath;
local getCharacterTitlesByGeneral;

/*
    Because theres no 'AncillaryLost' event in M2EX rn,
    script keeps track of current title (ancillaries) in its own table 'currentTitleHolders', in '::persistent' ( [anciKey] = general.label),
    so when player transfers title from one general to another, script knows from whom.
    Also, if that title (ancillary) was 'displayed' (check 'displayedTitleOfGeneral' table : [general.label] = anciKey),
    script knows if to remove 'title' from previous general's firstName 
*/

// when general got anci, 
// and update name count if needed 
function generalRecivedAnci(general: any, anciKey: string){
    

    //check if its title ancillary
    local ancillary = ::vnv.ancillary(anciKey);
    local isTitle = s_anciTypes.isFound(ancillary.type);
    if(isTitle == false){
        p("Ancillary is not a title.")
        return;
    }

    local ignoreMode = s_anciIgnore.get(anciKey) ?? enums.IgnoreMode.NoIgnore;

    if(ignoreMode == enums.IgnoreMode.Default){
        p("Ancillary is ignore mode default")
        return;
    }

    if(general.label == null || general.label == ""){
        helper.setCharacterLabel(general);
    }
        
    //check if character has label
    local isCountable = ignoreMode == enums.IgnoreMode.NoCount ? false : true;
    isCountable == true ? p("Title is countable.") : p("Title is not coutnable");
    // check if ancillary is was held ealier, and update that
    local previousHolderLabel = s_holderTrack.get(anciKey);
    
    if(previousHolderLabel != null){
        p($"Pervious holder label: '{previousHolderLabel}'")
        handleTitleTransferFromPerviousOwner(previousHolderLabel, anciKey)
    } 

    if(strlib.isNullOrEmpty(general.label))
        helper.setCharacterLabel(general);
    
    let label = general.label;



    let currName: string = getSanatizedName(general);
    //update current holder track
    s_holderTrack.add(anciKey, label);
    
    if(isCountable){
        local track: number|null = getIfInAliveTrack(label, anciKey);
        p($"Track: '{track}'")
        if(track == null){
            p("Track is null");
            local count = increaseCountForName(anciKey, currName);
            p($"Count: '{count}'")
            s_aliveTrack.add(label, anciKey, count);   
        }
    }
    refreshTitle(general);

}

// handle when recived title was actualy took from another one
handleTitleTransferFromPerviousOwner = function (label: string, anciKey: string): bool{
    local c = ::game.campaign();
    local general = c.findCharacterByLabel(label);
    
    if(general == null)
        return false;
    
    refreshTitle(general);

    return true;
}

refreshTitle = function(general: any){
    local label = general.label;
   



    removeTitleFromGeneral(general);
    
    if(general.isHeir() || general.isLeader()){
        p("General is heir or leader");
        return;
    }
    
    
    // get reamainng titles
    local remaing_titles: array|null = getCharacterTitles(label);

    if(remaing_titles == null || remaing_titles.len() == 0){
        p($"Remaining titles is null or empty.  ");
        return;
        
    }
    local newTitleToApply: string = getCharacterHighestLevelTitle(remaing_titles);
    p($"New title to apply: '{newTitleToApply}'");

    //check if we need to apply new title to pervous holder
    local newTitleIgnoreMode = s_anciIgnore.get(newTitleToApply) ?? enums.IgnoreMode.NoIgnore;
    p($"New title ignore mode: {newTitleIgnoreMode}");
    if(newTitleIgnoreMode == enums.IgnoreMode.Default){
        return;
    }

    local countForNewTitle: number|null = null;
    //p($"New title ignore mode: {newTitleIgnoreMode}, globals.NoCount: '{globals.NoCount}'");
    if(newTitleIgnoreMode != enums.IgnoreMode.NoCount){
        p("Getting track count");
        countForNewTitle = getIfInAliveTrack(label, newTitleToApply)
    }
    p($"countForNewTitle: '{countForNewTitle}'");
    applyTitleToGeneral(general, newTitleToApply, countForNewTitle);
}

// returns array of character(label)'s current titles (anciKeys)
// or null if general by label not found
getCharacterTitles = function(label: string): array|null{
    local c = ::game.campaign();

    local general = c.findCharacterByLabel(label)

    //if general not found, return null
    if(general == null){
        return null;
    }
    return getCharacterTitlesByGeneral(general);
   
}

getCharacterTitlesByGeneral = function(general: instance): array|null{
     local result: array = [];
   

    for (local i = 0; i < general.ancillaryCount; i += 1) {
		local ancillary = general.getAncillary(i);
        local isType = s_anciTypes.isFound(ancillary.type);
		if (isType) {
            local ignoreMode: number|null = s_anciIgnore.get(ancillary.name);
            if(ignoreMode == null || ignoreMode != enums.IgnoreMode.Default)
			    result.append(ancillary.name);
		}
	}

	return result;
}
// returns title(ancillary key) of highest level from passed array of ancillaries
// or null if array was empty in first place
getCharacterHighestLevelTitle = function(titles: array): string|null{
    let default_level: number = globals.DEFAULT_LEVEL;

    local highest_acni: string|null = null;
    local curr_anci_level: number = default_level;

    for (local i = 0; i < titles.len(); i++){
        local anciKey: string = titles[i];
        local anci_lvl = s_anciLevels.get(anciKey);
        
        if(highest_acni == null || anci_lvl > curr_anci_level){
            highest_acni = anciKey;
            curr_anci_level = anci_lvl; // DLVA fix: remember the level, so the highest title wins (not the last one above default)
        }
        
    }

    return highest_acni;
}

applyTitleToGeneral = function(general: any, anciKey: string, count: number|null){
    p("Applytitle to general hit")
    local anicName: any = s_anciOverrieds.get(anciKey);
    if(anicName == null){
        local ancillary = ::vnv.ancillary(anciKey);
        anicName = ancillary.displayName;
    }
    p($"AnciName: '{anicName}'");
    local currName: string = general.displayFirstName;
    local newName = m_namer.applyTitle(currName, anicName);
    newName = m_namer.applyCount(newName, count);
    p($"New general name: '{newName}'");
    general.shortName = newName;

    //update displate title
    s_displayedTitleTrack.add(general.label, anciKey);

    // lastName as key, not displayed name
    local lastName: string|null = general.lastName;

    if(lastName == "")
        return;

    local isLastNameRemoved: bool = false;
    local fullName: string = general.displayName;
    local isBynameLogicFlipped: bool = false;
    // first check global byName mode
    local byNameMode: number = pers[globals.PERSISTENT_ROOT][globals.BYNAME_MODE_KEY];
  
    if(byNameMode == enums.LastNameHide.Flipped){
        p($"Global byName hide mode logic is filpped");
        isBynameLogicFlipped = true;
    }

    local indv_isFound: bool = s_anciByNames.isFound(anciKey, lastName);
    if(indv_isFound){
        p($"AnciByNames is found.");
    }
    local removeByName = (indv_isFound == isBynameLogicFlipped) ? false : true;
    if(!removeByName)
        return;
    
    local len: number = fullName.len();
    local limit: number =  pers[globals.PERSISTENT_ROOT][globals.BYNAME_HIDE_CHAR_KEY];
    p($"Global byName hide mode is CharLimit, fullname: '{fullName}', len(): '{len}', global char limit: '{limit}'");
    
    if(len > limit && !removeByName)
        return;
    
    // if indv_isfound when logic is not filped 
    // or not indv_isFound when logic is flpped

    local label: string = general.label;
    //save general current lastName(byName)
    s_byNameTrack.add(label, lastName);

    //set general lastname to empty string
    general.lastName = "";
}

removeTitleFromGeneral =function(general: any){
    local anciKey: string|null = s_displayedTitleTrack.get(general.label); 

    if(anciKey == null)
        return;

    local decsion = isCountableOrNullIfIgnore(anciKey)
    
    if(decsion == null)
        return;

    local name: any = s_anciOverrieds.get(anciKey);
    if(name == null)
        name = ::vnv.ancillary(anciKey).displayName;
    
    local firstName: string = general.displayFirstName;
    local newName: string = m_namer.removeTitle(firstName, name);
    if(decsion){
        newName = m_namer.removeCount(newName);
    }

    general.shortName = newName;
    local label: string = general.label;
    
    //remove displayed titles
    s_displayedTitleTrack.remove(label);

    if(general.lastName != ""){
        return;
    }

    //check if byName needs to be restored
    local oldByName: string|null = s_byNameTrack.get(label);
    if(oldByName == null)
        return;

    general.lastName = oldByName;
}

isCountableOrNullIfIgnore = function(anciKey: string) :bool|null{
    local ignoreMode = s_anciIgnore.get(anciKey) ?? enums.IgnoreMode.NoIgnore;

    if(ignoreMode == enums.IgnoreMode.Default)
        return null;
        
    //check if character has label
    local isCountable = ignoreMode == enums.IgnoreMode.NoCount ? false : true;
    return isCountable;
}

getSanatizedName = function(general: any): string{
    local name: string = general.displayFirstName;
    p($"Pre-santatized name: '{name}'");
    local anciKey: string|null = s_displayedTitleTrack.get(general.label); 
    if(anciKey == null){
        p($"General {general.displayFirstName} has no displated title");
        return name;
    }
    
    local modeOrCounted: bool|null = isCountableOrNullIfIgnore(anciKey);         

    local titleDisplay: string|null = s_anciOverrieds.get(anciKey);
    if(titleDisplay == null){
        titleDisplay = ::vnv.ancillary(anciKey).displayName;
    }
    p($"Title to display: '{titleDisplay}'")
    name = m_namer.removeTitle(name, titleDisplay);

    if(modeOrCounted)
        name = m_namer.removeCount(name);
    
    p($"Santatized name: '{name}'")
    return name;
}

getIfInAliveTrack = function(label: string, anciKey: string): number|null {
         return s_aliveTrack.get(label, anciKey);
}

increaseCountForName = function(anciKey: string, name: string): number{
    p($"Incerising count for {anciKey}, name: '{anciKey}'");
    local newCount: number = s_countTrack.add(anciKey, name);
    p($"New count: {newCount}")
    return newCount;
}

handleDeath = function(general: instance){
    local label: string|null = general.label;
    if(strlib.isNullOrEmpty(label)){
        p($"Label not found. Returning")
        return;
    }

    local titles: array|null = getCharacterTitlesByGeneral(general);
    
    if(titles != null){
        foreach(val in titles){
            p($"Reseting current holder '{general.displayName}', label '{label}' for anci: '{val}'");
            s_holderTrack.removeSafe(val, label);
        }
    }

    s_aliveTrack.remove(label);
    s_displayedTitleTrack.remove(label);
    s_byNameTrack.remove(label);
}

return{
    generalRecivedAnci = generalRecivedAnci,
    refreshTitle,
    handleDeath
}

