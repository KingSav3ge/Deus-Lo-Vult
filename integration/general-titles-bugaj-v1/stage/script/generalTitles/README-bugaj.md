GENERAL TITLES AND FACTION LEADERS NAME COINERS QUIRREL SCRIPT by bugaj, 13.12.2026
	version: 0.1.0 (idk about versioning semantics)

	Tested on M2EX Pontus Edition #1 (test release) (07.12.2026) version
	M2EX's Quirrel VM version: 4.41.0

	This is simple SQR script will make your generals have titles and romanic number in the displayed name.

	'Titles' are those ancillaries, that are specific type found in table, inside 'data/titles/descr_ancillary_types.nut' file (look it up for more info)
	Many mods (such as SS6.3/6.4, ROC-LMA, Dei Ag, SSHIP) have titular ancillaries for specific regions, that generals get if they stay is such regions' settlement
	Script logic was made specifically for those ones in mind.
	
	On general acquiring such ancillary, script will take ancillary display name, get proper romanic count and add them to general shortname.
	
	KEY CONVENTIONS YOUR MOD NEED COMPLY TO IF YOU WANT THIS SCRIPT WORK PROPERLY:
		- Only one general can have such ancillary (title)
		- Generals can only 'loose' those ancillaries if they die or if ancillary is transferred to another character, by script or manually, by player
		- No any general renaming during campaign , both first name and last name
		- No any editing ancillary display name during campaign 
		- No any editing generals label during campaign 

	BASIC (MINIMAL) SET-UP YOU NEED TO DO TO MAKE IT WORK:
		1) Put whole 'generalTitles' directory inside 'script' folder of your mod (dont put it inside script/modules)
		2) Add this line: "require("generalTitles/script");" into 'main.nut'
		3) Add proper ancillary type(s) to table inside 'data/titles/descr_ancillary_types.nut' file, that 'title-able' ancillaries are in your mod

	OPTIONAL STUFF YOU CAN SETUP:
		1) rest of 'data/titles/descr...' tables:
			a) 'descr_ancillaries_byNames' - on acquiring specified ancillaries, general will get his last name hidden (this logic can be also inverted - look for 'byNameHideMode' option explanation below)
			b) 'descr_ancillaries_displayName_overrides' - specifies titles (general's) displayed names, that will be different from ancillary ones (doesn't edit anci one though)
			c) 'descr_ancillaries_ignore' - makes script ignore specific ancillaries (don't count them as 'titles'), that have type you set up in 'descr_ancillary_types' table
			d) 'descr_ancillaries_levels' - defines 'level' system for titles - titles with 'highest' level will be choose by script to add to general's name
			e) 'descr_ancillaries_name_counts' - defines starting counts for names, for specified ancillaries, works same way the 'factionLeaderCounts' do

			You can find more detailed information about role of those tables in the files itself
		
		2) global options (setting) for this mod (you can find them in this file, inside 'scriptInit' function):
			a) 'byNameHideMode' - (enum) sets logic of hiding byNames (lastNames): 'None' (default) -> all generals with titles have their lastNames displayed, unless its specified in byName 'descr' table
								'Flipped' -> all generals w. titles will have their lastNames hidden unless its specified in byName 'descr' table
			b) 'byNameCharLimit' - sets limit of chars that generals full displayed name need to break, to have its lastName hidden, regardless of 'byNameHideMode' setting

	FACTION LEADER COUNTS INFO:
		This script also contains my previous one for faction leaders, because using that and 'generalTitles' one separately would cause bugs. Works same way it was.
		Information how to works and how to set it up is in 'data/factionLeaders/descr...' files itself.

		Note: Script prioritize 'leaders' one over generalTiles - faction leader (and also faction heirs) wont have their tiles displayed (by they stil will have saved count track ) 

	
	Feel free use, edit and share back again this script anywhere you want :)
