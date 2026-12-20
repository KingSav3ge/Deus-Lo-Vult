// DESCR TABLES:

// general titles
import "generalTitles/data/titles/descr_ancillary_types" as t_anciTypes; 
import "generalTitles/data/titles/descr_ancillaries_name_counts" as t_anciCounts;
import "generalTitles/data/titles/descr_ancillaries_displayName_overrides" as t_anciOverrides;
import "generalTitles/data/titles/descr_ancillaries_byNames" as t_byNames;
import "generalTitles/data/titles/descr_ancillaries_ignore" as t_anciIgnore; 

import "generalTitles/data/titles/descr_ancillaries_levels" as level_data; 

// leader counts
import "generalTitles/data/factionLeaders/descr_faction_leaders_count" as t_leaderCounts
import "generalTitles/data/factionLeaders/descr_faction_leaders_ignore" as t_leaderIgnore

// enums
import "generalTitles/enums" as enums;

// Persistent data keys
let PERSISTENT_ROOT = "generalTitles";
// label sequence perfix
let labelPerfix = "genTitles_seq_";

let persistentRef = {
    data = {}
};

//====================================================
// KEYNAMES OF PERSISTENT TABLE :



// variables keynames
let label_sequence = "label_sequence";
let DEFAULT_LEVEL = level_data.DEFAULT_TITLE_LEVEL;
let DEFAULT_LEVEL_KEY = "DEFAULT_LEVEL";
let BYNAME_HIDE_CHAR_KEY = "BYNAME_LIMIT"; // <- check 'script.nut' file - 'scriptInit()' func
let BYNAME_MODE_KEY = "BYNAME_HIDE_MODE";

// keynames of mutable (runtime) tables
// (generalTitles) 
let currentTitleHolders = "currentTitleHolders";
let displayedTitleOfGeneral = "displayedTitleOfGeneral";
let savedGeneralLastNames = "generalLastname"
let aliveTitleHolderTrack = "aliveTitleHolderTrack";
let titleHolderCounts = "titleHolderCounts";
// (leaderCounts)
let factionLeaderCounts = "factionLeaderCounts";
let leaderCountHolderTrack = "factionLeaderCountsTrack";

// keynames of immutable (constant) tables 
// (generalTitles)
let anciIgnore = "anciIgnore";
let anciTypes = "anciTypes"; 
let anciOverrides = "anciOverrides";
let anciByNames = "anciByNames"; 
let anciLevels = "anciLevels";
let anciCounts = "anciCounts";
// (leaderCounts)
let leaderCounts = "leaderCounts";
let leaderIgnore = "leaderIgnore";


return{
    PERSISTENT_ROOT,
    DEFAULT_LEVEL_KEY,
    BYNAME_HIDE_CHAR_KEY,
    BYNAME_MODE_KEY,
    persistentRef,
    labelPerfix,
    label_sequence,
    DEFAULT_LEVEL,
    currentTitleHolders,
    displayedTitleOfGeneral,
    savedGeneralLastNames,
    aliveTitleHolderTrack,
    titleHolderCounts,
    factionLeaderCounts,
    leaderCountHolderTrack,
    leaderIgnore,
    leaderCounts,
    anciIgnore,
    anciTypes,
    anciOverrides,
    anciByNames,
    anciLevels,
    anciCounts,
    descr_tables = {
        [anciTypes] = t_anciTypes,
        [anciOverrides] = t_anciOverrides,
        [anciByNames] = t_byNames,
        [anciIgnore] = t_anciIgnore,
        [anciLevels] = level_data.table,
        [anciCounts] = t_anciCounts,
        [leaderCounts] = t_leaderCounts,
        [leaderIgnore] = t_leaderIgnore,
    }
}