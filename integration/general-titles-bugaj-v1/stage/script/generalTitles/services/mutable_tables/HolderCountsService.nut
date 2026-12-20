import "generalTitles/helper" as helper;
import "generalTitles/globals" as globals;

//if key not found in table, returns null (without throwing an error)
local getItem = helper.getNullable;

// table ref
let tableKey = globals.titleHolderCounts;




//---------------------------------------------------------------------
// get count for name, for specfic anicllary
// if not found, returns null
function get(anciKey: string, name: string): number|null{
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];
    local item = null;
   
    // get inner table
    local anciTable = getItem(table, anciKey);
    
    if(anciTable == null)
        return item;
    
    // get count or null
    item = getItem(anciTable, name);
    return item
}

// add or increment title count for anci, for name, 
// returns number
function add(anciKey: string, name: string): number{
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];
    // get inner table
    local anciTable = getItem(table, anciKey);
    
    // if anci table doesnt exist, init it
    if(anciTable == null){
        table[anciKey] <- {};
        anciTable = table[anciKey];
    }

    local item = getItem(anciTable, name);

    // if anci table doesnt exist, init it
    if(item == null){
        anciTable[name] <- 1;
        return 1;
    }
    // else add new anci track
    anciTable[name] = item + 1;
    return item + 1;
}

// Remove operation is not needed
// function remove(anicKey: string, name: string): bool{
//
// }

return {
    get,
    add
}