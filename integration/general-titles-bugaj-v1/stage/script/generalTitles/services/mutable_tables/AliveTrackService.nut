import "generalTitles/helper" as helper;
import "generalTitles/globals" as globals;

let tableKey = globals.aliveTitleHolderTrack;

//if key not found, returns null
local getItem = helper.getNullable;

local p = function(msg:string){
    if(helper.debugMode)
        helper.p($"[ALIVE_TRACK_SERVICE]{msg}");
}

//---------------------------------------------------------------------
// get count for general, for specfic anicllary
// if not found, returns null
function get(label: string, anciKey: string): number|null{
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];
    local item = null;
    
    local generalTable = getItem(table, label);
    
    // returns null
    if(generalTable == null){
        p($"Table for label '{label}' is null");
        return item;
    }
    
    item = getItem(generalTable, anciKey);
    p($"Returning item '{item}");
    return item
}

// add title count track to general, retunrs back add count(num)
// if anicKey already existed, returns valule of key
function add(label: string, anciKey: string, num: number): number{
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];
    // getItem table
    local generalTable = getItem(table, label);
    
    // if general table doesnt exist, init it
    if(generalTable == null){
        p($"General table is null for label: '{label}, initing it");
        table[label] <- {};
        generalTable = table[label];
    }
    
    local isAnciKeyAlreadyFound = getItem(generalTable, anciKey);
    
    // if anci already found, return its value
    if(isAnciKeyAlreadyFound != null){
        p($"Anci key found, acni: '{anciKey}', count: '{isAnciKeyAlreadyFound}'");
        return isAnciKeyAlreadyFound;
    }

    // else add new anci track
    generalTable[anciKey] <- num;
    return num;

    
}

// removes all tracked counts for label
// then label entry itself
// returns true on success, false on fail
function remove(label: string): bool{
    local table = ::persistent[globals.PERSISTENT_ROOT][tableKey];
    local generalTable = getItem(table, label);
    
    // if general table doesnt exist, return false
    if(generalTable == null)
        return false;
    
    //delete anci counts
    generalTable.clear();
    
    //delete label
    table.$rawdelete[label];
    return true;
}

return{
    add,
    get,
    remove
}