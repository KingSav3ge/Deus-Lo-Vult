// This is two-dimensional table initalizes title (ancillary)
// counts on new game (campaign) start, for each character firstName

// GENERAL FIRSTNAMES IN TABLE MUST BE AS THEY ARE DISPLAYED IN GAME,
// LIKE IN 'data/text/names.txt' FILE (not as in keys from in data/descr_names.txt)

// Note - this is a record/ history of title, so setting initial value to specifc name, e.g.: ["Henry"] = 4,
// will result (in-game) that characher ' Henry', on getting such title, would become, for example 'Duke of Something Henry V'

local data = {
		//TEMPLATE:
		// ["{ancillary_key}"] = {
		//   ["{firstName1}"] = {number},
		//   ["{firstName2}"] = {number}
		// },

		// EXAMPLES:
		// ["dearmad_tripoli"] = {
		//    ["Raymond"] = 1,
		//    ["Rufus"] = 3,
		// },
		// ["dearmad_antioch"] = {
		//    ["Bohemund"] = 18,
		// 	  ["Reynald"] = 1,
		// },
	}


//==================================================

return data;