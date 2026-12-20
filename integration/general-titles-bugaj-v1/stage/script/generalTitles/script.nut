/*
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
*/


import "generalTitles/globals" as globals;
import "generalTitles/helper" as helper;
import "generalTitles/enums" as enums;

//managers
import "generalTitles/managers/TitleManager" as TitleManager;
import "generalTitles/managers/FamilyMemberManager" as FamilyManager;
import "generalTitles/managers/LeaderManager" as LeaderManager;

local p = helper.p;

// for skipping 'BecomesFactionLeader' event trigger at start of new campaign
local dataBuildAviable = true;

// Forward declarations
local scriptInit;
local handlePromotion;
local handleDegradation;
local campLoaded = false;
local handleChildBirth;
local handleMarriage;
local handleDeath;
local leaderCountsInit;

// --------------------------------------------------------
// EVENTS


::events.on("newGameLoaded", function() {
	scriptInit();
});

::events.on("newGameStart", function(){
	// on new game start, set this to false
	dataBuildAviable = false;
});


::events.on("AcquiredAncillary", function(event) {
	p("AcquiredAncillary event hit.");

	local general = event.characterRecord;


	if (general == null) {
		p("AcquiredAncillary event has no character record.");
		return;
	}

	if (!(::game.evaluateCondition("IsGeneral"))) {
		p("Character is not a general.");
		return;
	}

	local anciKey: string = event.acquiredAncillary;
	p($"Anclilary key: '{anciKey}'")
	TitleManager.generalRecivedAnci(general, anciKey);

});

::events.on(("characterDied") function(event) {
	p("characterDied event hit.");
	handleDeath(event);
});

::events.on("CharacterMarries", function(event) {
	p("CharacterMarries event hit.");
	handleMarriage(event);
});

::events.on("CharacterMarriesPrincess", function(event) {
	p("CharacterMarriesPrincess event hit.");
	handleMarriage(event);
});

::events.on("Birth", function(event) {
	p("Birth event hit.");
	handleChildBirth(event);
});

::events.on("BecomesFactionLeader", function(event) {
	p("BecomesFactionLeader event hit.");
	handlePromotion(event, true);
});

::events.on("BecomesFactionHeir", function(event) {
	p("BecomesFactionHeir event hit.");
	handlePromotion(event);
});

::events.on("CeasedFactionHeir", function(event) {
	p("CeasedFactionHeir event hit.");
	handleDegradation(event);
});

::events.on("CeasedFactionLeader", function(event) {
	p("CeasedFactionLeader event hit.");
	handleDegradation(event, true);
});

// --------------------------------------------------------
// FUNCTIONS

scriptInit = function() {
	p("Initializing persistent data.");

	//setup consts
	let byNameHideMode: number = enums.LastNameHide.None;
	let byNameCharLimit: number = 38;	

	//clone tables
	local anciIgnoreClone = helper.deepClone(globals.descr_tables[globals.anciIgnore]);
	local anciTypesClone = helper.deepClone(globals.descr_tables[globals.anciTypes]);
	local anciByNamesClone = helper.deepClone(globals.descr_tables[globals.anciByNames]);
	local anciOverridesClone = helper.deepClone(globals.descr_tables[globals.anciOverrides]);
	local anciLevelsClone = helper.deepClone(globals.descr_tables[globals.anciLevels]);
	local anciCountsClone = helper.deepClone(globals.descr_tables[globals.anciCounts]);
	local leaderCountsClone = helper.deepClone(globals.descr_tables[globals.leaderCounts]);
	local leaderIgnoreClone = helper.deepClone(globals.descr_tables[globals.leaderIgnore]);

	if (!(globals.PERSISTENT_ROOT in ::persistent)) {
		::persistent[globals.PERSISTENT_ROOT] <- {
			//consts
			[globals.DEFAULT_LEVEL_KEY] = globals.DEFAULT_LEVEL,
			[globals.BYNAME_HIDE_CHAR_KEY] = byNameCharLimit,
			[globals.BYNAME_MODE_KEY] = byNameHideMode,

			// variables
			["label_sequence"] = 0,

			// const tables
			[globals.anciIgnore] = anciIgnoreClone,
			[globals.anciTypes] = anciTypesClone,
			[globals.anciByNames] = anciByNamesClone,
			[globals.anciOverrides] = anciOverridesClone,
			[globals.anciLevels] = anciLevelsClone,
			[globals.leaderIgnore] = leaderIgnoreClone,
			
			// mutable tables
			[globals.currentTitleHolders] = {},
			[globals.displayedTitleOfGeneral] = {},
			[globals.savedGeneralLastNames] = {},
			[globals.aliveTitleHolderTrack] = {},
			[globals.titleHolderCounts] = anciCountsClone,
			[globals.factionLeaderCounts] = leaderCountsClone,
			[globals.leaderCountHolderTrack] = {},


		};
		globals.persistentRef.data = ::persistent[globals.PERSISTENT_ROOT];
	}
	dataBuildAviable = true;
	leaderCountsInit();

	p("Persistent data initialized.");
};

handlePromotion = function(event, isLeader: bool = false) {
	if(dataBuildAviable == false)
		return;

	local general = event.characterRecord;
	if(general == null){
		p("General is null. Skipping");
	}
	

	TitleManager.refreshTitle(general)
	if(!isLeader)
		return;
	local faction: instance = event.faction;
	LeaderManager.addCountToLeader(general, faction);
};

handleDegradation = function(event, isLeader: bool = false) {
	local general = event.characterRecord;
	if(!(general.isAlive)){
		p($"Character {general.displayName} is not alive.")
		return;
	}
	if(isLeader){
		LeaderManager.removeCountFromLeader(general, event.faction); // DLVA fix: the faction argument was missing
	}

	TitleManager.refreshTitle(general)
}

handleChildBirth = function(event){
	local child: instance = event.characterRecord;
	local parent: instance = child.parent;
	FamilyManager.handle(parent, child);
}

handleMarriage = function(event){
	local general: instance = event.characterRecord;
	local spouse: instance = general.spouse;
	FamilyManager.handle(general, spouse);
}

handleDeath = function(event){
	if(dataBuildAviable == false)
		return;

	if (!(::game.evaluateCondition("IsGeneral"))) {
		p("Character is not a general.");
		return;
	}

	if(!"characterRecored" in event)
		return;

	local general = event.characterRecord;

	//TitleManager.refreshTitle();
	TitleManager.handleDeath(general);
	LeaderManager.handleDeath(general);
}

leaderCountsInit = function(){
	p("Leader counts start initing");
	local factionCount = ::game.factionCount();
	p("FactionCount: " + factionCount);

	for(local i = 0; i < factionCount; i++) {
		local faction = ::game.faction(i);
		p("Faction name: " + faction.name);
		
		if(faction.name == "slave")
			return;

		if(faction.status != 0){
			p("Faction status is not alive")
			continue;
		}
		local factionLeader = faction.leader;
		p("Faction leader displayFirstName: " + factionLeader.displayFirstName);
		LeaderManager.addCountToLeader(factionLeader, faction);
	}
}
