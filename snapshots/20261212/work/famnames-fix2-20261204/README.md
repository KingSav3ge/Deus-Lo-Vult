# Name-restore fix 2 (launch of 4 Dec 2026, 12:52Z local 08:52)

| File | Goes to | Replaces |
|---|---|---|
| `stage/script/modules/dlva_family_names.nut` `988ba59c` | `<game>/script/modules/` | live `ae4eec18` (copy in `rollback/`) |

**What the launch showed.** Fix 1 worked as far as it went: `[FAMNAMES] factions found: 157 (game.faction x157)`.
Then `MOD FAILED [modules.dlva_family_names]`: a runtime error outside any try block stopped the script before
it logged the faction fields or restored any name.

**The fix.** Every step that touches engine objects is now guarded, and errors are logged instead of stopping
the script: the faction-field listing, each faction's record search ("error in <faction>: ..."), the age check
(no longer calls tointeger on whatever the engine returns) and the top-level call ("stopped on an error: ...").
Native engine methods are now called too (they report typeof "native function", which fix 1 skipped).
Same 95 restore rows.

Next log should show: factions found, faction fields, `<faction>: N records via ...`, record fields, and restored N.
