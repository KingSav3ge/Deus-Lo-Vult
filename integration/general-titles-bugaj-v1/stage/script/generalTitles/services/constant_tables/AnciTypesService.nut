import "generalTitles/helper" as helper;
import "generalTitles/globals" as globals;

//if key not found in table, returns null (without throwing an error)
local getItem = helper.getNullable;

// table ref
let tableKey = globals.anciTypes;

local p = function(msg: string){
    helper.p($"[ANCI_TYPE_SERVICE]{msg}")
}

//---------------------------------------------------------------------
// returns true if anciType is found in table
// if not found, returns false
function isFound(anciType: string): bool{ 
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];;
    local item = getItem(table, anciType);
    // if not found, return false
    if(item == null){
        return false;
    }
    return true;
}

//---------------------------------------------------------------------
return{
    isFound
}
