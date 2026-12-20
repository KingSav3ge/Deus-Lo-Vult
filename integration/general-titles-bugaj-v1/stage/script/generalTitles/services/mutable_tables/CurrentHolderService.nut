import "generalTitles/helper" as helper;
import "generalTitles/globals" as globals;

//if key not found in table, returns null (without throwing an error)
local getItem = helper.getNullable;

// table ref
let tableKey = globals.currentTitleHolders;


//---------------------------------------------------------------------
// get label for specfic ancillary
// if not found, returns null
function get(anciKey: string): string|null{ 
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];
    local item: string|null = getItem(table, anciKey);
    return item
}

// add holder label to anci, retunrs true on success,
// false on failure
function add(anciKey: string, label: string): bool{    
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];
    // if anci key not found, init it
    if(!(anciKey in table)){
        table[anciKey] <- label;
        return true;
    }
    
    table[anciKey] = label;
    return true;
}

// removes anciKey from current holder
// UNSAFE
// returns true on success, false on fail
function remove(anciKey: string): bool{
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];
    local item = getItem(table, anciKey)
    // if general table doesnt exist, return false
    if(item == null)
        return false;

    table.$rawdelete[anciKey];
    return true;
}

// removes anciKey from current holder if it has same value (label) provided in args
// SAFE
// returns true on success, false on fail
function removeSafe(anciKey: string, label: string): bool{
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];
    local item = getItem(table, anciKey)
    // if general table doesnt exist, return false
    if(item == null)
        return false;

    if(item != label)
        return false;
    table.$rawdelete[anciKey];
    return true;
}

return {
    add,
    get,
    remove,
    removeSafe
}