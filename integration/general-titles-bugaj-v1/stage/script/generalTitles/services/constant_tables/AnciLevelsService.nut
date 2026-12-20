import "generalTitles/helper" as helper;
import "generalTitles/globals" as globals;

//if key not found in table, returns null (without throwing an error)
local getItem = helper.getNullable;

// table ref
let tableKey = globals.anciLevels;

// const values



//---------------------------------------------------------------------
// returns anci level by anciKey or 'DEFAULT_TITLE LEVEL'
function get(anciKey: string): number|null{  
    let default_level = ::persistent[globals.PERSISTENT_ROOT][globals.DEFAULT_LEVEL_KEY];
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];
    local item = getItem(table, anciKey);
    if(item == null)
        item = default_level
    
    return item;
}

//---------------------------------------------------------------------
return{
    get
}