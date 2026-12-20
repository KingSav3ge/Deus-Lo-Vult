// This table stores custom names for titles - in other words:
// after acquiring title ancillary, charcter title will be as is defined here, for specfic ancillary.
// By default (as if ancillary key not found in this table)
// all titles prefixes are gonna be like displayed ancillary's name.
// This table does not modfiy actual d. ancillary name (like it is at ancillaries list, in opened character info scroll)

local data = {

	//TEMPLATE:
	//["{ancillary_key}"] = "{custom_displayed_title}",

	//EXAMPLES:
	//(in this example: ancillary d. name: "Hospitaller Grandmaster", character d. name "Grandmaster Roger II ...")
	//["dearmad_hospitaller_grandmaster"] = "Grandmaster",
}

//=====================================================================================
return data;