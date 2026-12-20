

// check 'data/titles/descr_ancillaries_ignore.nut' file for use of this 
let IgnoreMode = {
    
    
    NoIgnore = 0, // Dont ignore, title is applied anyway 
                  // this is just for comparissions, you dont need to set every ancillary in table to make it 'title=albe', its made by ancillary type

    Default = 1,  // default ignore, title will not be display by script
    NoCount = 2   // count ignroe, title will be displayed, but without romaic count
}

// ==================================================================================

// This enum (table actually) is used as global setting for script if to hide generals byName (lastname) logic mode,
// when he gets displayed title)
// actual setting for script for this is in'scriptInit()' function, in 'script.nut' file
let LastNameHide = {
    None = 0, // self-explenatory
    Flipped = 1, // Flips logic of 'descr_anci_byNames.nut' table - on getting displayed title, all generals will have their lastName (byName) hidden,
                 // if title (ancillary) IS NOT FOUND in table, character will have his lastname hidden

}

return {
    IgnoreMode,
    LastNameHide
}