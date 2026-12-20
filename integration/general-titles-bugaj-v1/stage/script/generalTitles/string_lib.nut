function chopFromLeft(str: string, numOfChars : number): string {
	if (numOfChars <= 0) return str;
	if (numOfChars >= str.len()) return "";

	return str.slice(numOfChars);
}

function chopFromRight(str: string, numOfChars: number): string {
    if (numOfChars <= 0) return str;
    if (numOfChars >= str.len()) return "";

    return str.slice(0, -numOfChars); 
}

function getPosOfFirstFromRight(str: string, char: number): number|null{
    local returnPos: number|null = null;
    let len: number = str.len();
    
    for (local i = len - 1; i >= 0; i--){
        if(str[i] == char){
            returnPos = i;
            break;
        }
    }
    return returnPos;
}

function getPosOfFirstFromLeft(str: string, char: number): number|null{
    local returnPos: number|null = null;
    let len: number = str.len();
    
    for (local i = 0; i <= len - 1; i++){
        if(str[i] == char){
            returnPos = i;
            break;
        }
    }
    return returnPos;
}

function isNullOrEmpty(str: string|null): bool {
    if(str == null)
        return true;
    str = str.strip();
    if(str == "")
        return true;
    return false;
}

function getRomanicNumber(num: number): string {
    if(num <= 0)
        return "";

	local rules = [
		["M", 1000],
		["CM", 900],
		["D", 500],
		["CD", 400],
		["C", 100],
		["XC", 90],
		["L", 50],
		["XL", 40],
		["X", 10],
		["IX", 9],
		["V", 5],
		["IV", 4],
		["I", 1]
	];
	local result = "";
	foreach(rule in rules){
		local key = rule[0];
		local value = rule[1];

		while (num >= value)
		{
			result += key;
			num -= value;
		}
	}
	return result;
}

return{
    chopFromLeft,
    chopFromRight,
    getPosOfFirstFromLeft,
    getPosOfFirstFromRight,
    isNullOrEmpty,
    getRomanicNumber
}

