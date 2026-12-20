import "generalTitles/helper" as helper;
import "generalTitles/globals" as globals;
import "generalTitles/enums" as enums;

let tableKey = globals.anciIgnore;

//if key not found, returns null
local getItem = helper.getNullable;




//---------------------------------------------------------------------
// returns anciIgnore number (check Ignore modes' values in 'globals.nut') for anci keys
// or null if not found
function get(anciKey: string): number|null{
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];
    local item = getItem(table, anciKey);
    if(item == null)
        item = enums.IgnoreMode.NoIgnore;
    return item;
}

//----------------------------------------------------------------------

return{
    get
}
