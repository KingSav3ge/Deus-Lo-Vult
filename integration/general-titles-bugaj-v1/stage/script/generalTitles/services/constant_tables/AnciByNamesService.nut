
import "generalTitles/helper" as helper;
import "generalTitles/globals" as globals;

// table ref
let tableKey = globals.anciByNames;

//if key not found, returns null
local getItem = helper.getNullable;

//---------------------------------------------------------------------
// returns true if found
// of false if not
function isFound(anciKey: string, byNameKey: string): bool{
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];
    // get inner table
    local anciTable: table|null = getItem(table, anciKey);
    
    // if inner table null, return true (title (anciKey) always hides byName(lastName), regardless of general's actual one
    if(anciTable == null)
        return false;

    if(anciTable.len() == 0){
        return true
    }

    if(byNameKey in anciTable)
        return true;
    else
        return false;
}

//----------------------------------------------------------------------

return{
    isFound
}