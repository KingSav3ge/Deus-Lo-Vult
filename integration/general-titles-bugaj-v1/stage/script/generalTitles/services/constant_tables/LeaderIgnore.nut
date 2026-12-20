import "generalTitles/helper" as helper;
import "generalTitles/globals" as globals;

//if key not found in table, returns null (without throwing an error)
local getItem = helper.getNullable;

// table ref
let tableKey = globals.leaderIgnore;

//---------------------------------------------------------------------
// returns true if factionKey is found in table
// or false if not found,
function isFound(factionKey: string): bool{ 
    local table =::persistent[globals.PERSISTENT_ROOT][tableKey];;
    local item = getItem(table, factionKey);
    
    if(item != null)
        return true;
    else
        return false;
}

//---------------------------------------------------------------------
return{
    isFound
}