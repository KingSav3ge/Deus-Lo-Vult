import "generalTitles/helper" as helper;
import "generalTitles/globals" as globals;

//if key not found in table, returns null (without throwing an error)
local getItem = helper.getNullable;

// table ref
let tableKey = globals.anciOverrides;



//---------------------------------------------------------------------
// returns override name if anciKey is found in table
// if not found, returns null
function get(anciKey: string): string|null{ 
     local table =::persistent[globals.PERSISTENT_ROOT][tableKey];;
    local item = getItem(table, anciKey);
    return item;
}

//---------------------------------------------------------------------
return{
    get
}