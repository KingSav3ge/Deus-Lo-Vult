import "generalTitles/string_lib" as strlib;
import "generalTitles/helper" as helper;

local p = function(msg:string){
    if(helper.debugMode)
        helper.p($"[GENERAL_NAMER]{msg}");
}

function removeTitle(name: string, title: string): string {
    if (strlib.isNullOrEmpty(title)) return name;
    
    let prefix = title + " ";
    if (name.startswith(prefix)) {
        return strlib.chopFromLeft(name, prefix.len());
    }
    return name;
}

function applyTitle(name : string, title: string): string{
    local newName = title + " " + name;
    return newName;
}

function applyCount(name: string, count: number|null): string {
    if (count == null || count <= 0)
        return name;
    let romanNumber: string = strlib.getRomanicNumber(count);
    return name + " " + romanNumber;
}

function removeCount(name: string): string {
    let lastSpacePos = strlib.getPosOfFirstFromRight(name, ' ');
    if (lastSpacePos == null) return name;

    let charsToChop = name.len() - lastSpacePos;
    return strlib.chopFromRight(name, charsToChop);
}

return {
    removeCount,
    removeTitle,
    applyCount,
    applyTitle
}


