// This table defines whether title (ancillary) is of same place as any by names (lastNames that are 'of' regions)
// Adding ancillary here, and specfic lastName key(s) into sub-table, will make general, on acquring such ancillary
// 'lose' its lastName (it sets it to empty/null), example:
//
//  	Character without title (ancillary) "Raymond of Tripoli" ->
// 	->	after acquiring "Count of Tripoli" title ->
// 	->  Character new display name:"Count of Tripoli Raymond IV" (example romanic count)
//
//  However, script 'saves' info about general lastname, and after loosing such ancillary,
//  character will gain back its original lastname
//
//	IMPORTANT:
//	Unlike firstNames in 'descr_ancillaries_name_counts.nut',
//  here, by 'lastName' script expects as lastname key entries(inside 'data/descr_names.txt' file), not the displayable ones (inside 'data/text/names.txt' file)
//
// 	Value of each inner key (lastName) is irrelevent, so I used 'true' as value for each one,
// 	as script only checks if such key exists
//
//	IMPORTANT:
//  Setting inner-table (with byNames) for title (ancillary) empty, will always make general 'hide' thier byName(lastName), regardless what actual lastname he has (look at second example)
//
local data = {
		// TEMPLATE:
		// ["{ancillaryKey1}"] = {
		// 		["{lastName1}"] = true,
		// 		["{lastName2}"] = true,
		// 		["{lastName3}"] = true
		// },

		// EXAMPLES:
		// ["dearmad_tripoli"] = {
		// 		["de_Tripoli"] = true
		// },
		// ["dearmad_hre"] = {} <- getting this title (ancillary) will make generals always hide its byName(lastName)

}

//=====================================================================================

return data;
