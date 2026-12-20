
// This table describes which ancillary type script should 'treat' as a title
// Value of each key (ancillary type) is irrelevent, so I used 'true' as value for each
// as script only checks if such key exists
// if not key not found, script would ignore ancillary with such type

local data = {
	//TEMPLATE:
	//["{ancillary_type}"] = true

	//EXAMPLES:
	//["Heraldry"] = true, // Dei Ag use this
	//["dearmad_her"] = true, // SS6.3 use this

	// DLVA (Deus Lo Vult: Ascendance): the regional heraldry titles from Tokus*Maximus's map,
	// given by export_descr_ancillaries triggers to a general who ends a turn in the town.
	["dearmad_her"] = true,
	["idearmad_her"] = true,

}

//============================================================

return data;
