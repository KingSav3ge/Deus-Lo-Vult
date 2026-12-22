# Vassals, formable nations and one log call

Five fixed copies of installed DLVA scripts. **Installed 22 December 2026. Not yet run in the game.**

| Script | Replaced | Fixed | What was wrong |
|---|---|---|---|
| `dlva_annex` | `5bd56bf7` | `239c6fc6` | It asked a faction for `protectorId`, which factions do not have, so it never found a vassal. |
| `dlva_ambitions` | `9c304c62` | `73d9f84f` | The same, in the goal "A friend abroad", which could never be met. |
| `dlva_clients` | `d3a26fa1` | `71cd3418` | The same. It never did anything, and it was written for a fault that works differently (see below). |
| `dlva_formables` | `36d3266a` | `952d209e` | Its console and helper functions were private to the file. Unions never formed a nation or paid its grant, and breakaways never saw a formed realm's new name. |
| `dlva_community_homelands` | `4ea5c68d` | `ba2b26ec` | It called `::println`. M2EX gives `println` to each file, not to the root table, so the script's own error report caused an error. |

## What changed

- A vassal is now read with `Campaign.diplomacyWith(vassal, lord).isProtectorate`.
- **Annexing** now uses the engine's own `Faction.annexVassal`. The old script moved every lord, ruler included, to the new realm one by one. That had never run, and moving a reigning ruler is a known cause of engine errors. If the engine refuses, nothing changes and no gold is taken. The vassal's treasury is not carried over.
- **A friend abroad** also ignores the vassals a realm starts with as "clients", listed in the script from `descr_strat.txt`. One that breaks away and later becomes an ally again still does not count.
- **Formables**: the four functions can be reached from other scripts and the console. A nation can be formed only once, also when a union forms it. Load order does not matter, since the callers look the functions up when they need them.
- **`dlva_clients`** now only watches and writes to the log. `sq ::dlva_clients_free()` is a manual attempt that reports whether it worked.

## Two kinds of vassal

| | Protectorate (`protectorate_of`) | Client (`client_of`) |
|---|---|---|
| Starting bonds in the 1180 campaign | 16 lines | 30 lines |
| Shares its lord's map view | no | yes |
| Scripts can see it | yes | no |
| Scripts can end it | yes, while both realms live | no |

So clients such as Bohemia and Scotland cannot be annexed by script.

## The crash of 17 December is not fixed here

It was put down to vassals left behind by a dead lord. The log and the engine's code say otherwise:

- When a realm dies, the engine ends its vassal bonds itself. It did so for Byzantium in that game, minutes before the crash, without trouble.
- The crash came in the Ayyubids' turn, when they went to war with a living client of their own.
- Leaving the campaign map for a battle clears the engine's blank fog map, and only starting or loading a campaign reads it again. A client that parts from its lord after that needs the blank map, and the game crashes. A battle had been fought a few minutes earlier.

This is from reading the code and one log; it has not been reproduced. Scripts cannot prevent it, because they cannot see or end a client bond. The proper mend is in the engine: keep the blank fog map when the campaign display closes.

A script also cannot end a bond to a dead lord: the engine ignores a change of stance when one side is gone. No such bond should be left behind.

## Tests

They need `world.nut`, `api_members.nut` and the host described in [module-tests-v1](../module-tests-v1/README.md). Put the live modules and these five in one folder, called MODULES here, then run `h.exe MODULES tests test_vassals`, `test_formables` and `test_println`.

All pass on the fixed scripts and fail on the ones they replaced. `test_vassals` includes a dead lord with a living vassal and an AI turn next. The mock's `annexVassal` only imitates the engine's, so the first real annexation should be tried on a saved game.

Also passed: compile, `quirrel_pitfalls`, `freevars --strict`, and TWEX's script check on a copy (the same 14 warnings before and after, none about these changes).
