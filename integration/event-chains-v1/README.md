# Event chains, estates, ranks and vassal duties

Staged, not installed. **Never run in the game.** Checked on 22 December 2026 with the real Quirrel 4.41.0 compiler and a mock campaign ([module-tests-v1](../module-tests-v1/README.md)).

| Script | What it does |
|---|---|
| `dlva_chains` | Events whose answer can open a follow-up some seasons later |
| `dlva_chains_1180` | Chains for Norway, Georgia, the Rus, Iberia, the Sahel and Ethiopia, 1180 to 1250 |
| `dlva_estates` | Clergy, nobles and towns each stand with the crown, with yearly effects and demands |
| `dlva_ranks` | Lords rise from knight to duke by service, favour and the seats they govern |
| `dlva_vassal_duties` | Lords call their vassals to war |
| `dlva_02_options` | The installed options script (`0882995a`) plus four switches: chains, estates, ranks, duties |

Needs `dlva_01_incidents` (the event engine). The Estates, Ranks and Options pages need the panel kit. Ranks reads `dlva_favour` if it is there; without it nobody rises above baron.

## Fixed here

`dlva_vassal_duties` had two faults:

- It never compiled: `base` is a reserved word in Quirrel. The setting is now `start`.
- It found no vassals: `Faction` has no `protectorId`. It now asks `Campaign.diplomacyWith(vassal, lord).isProtectorate`.

## Before installing

- Check that the live `dlva_02_options.nut` is still `0882995a`. If not, add the four rows to the live file instead.
- Copy to the mod's own `script/modules`. The old installer in the work folder still points at the game's root `script` folder.
- To see in the game: whether `setStance` declares war for a vassal, and how long the vassal check takes with about 200 factions.
