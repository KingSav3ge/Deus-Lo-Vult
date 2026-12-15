# Name-restore fix (launch of 3 Dec 2026, 13:12Z)

| File | Goes to | Replaces |
|---|---|---|
| `stage/script/modules/dlva_family_names.nut` `ae4eec18` | `<game>/script/modules/` | live `2391aff6` (copy in `rollback/`) |

**What the launch showed.** The log had only "[FAMNAMES] restored 0 historical surnames; 95 not found", with no
"first record" or "not found" lines. Those lines print once a faction is found, so `::campaign.factionByName`
returned nothing for every faction.

**The fix.**
- Factions are now found the way `raze_settlement.nut` (which works in game) does: `::game.faction(i)`, then
  `Campaign.current().factionByOrder(i)`, matched on `faction.name`.
- Character records are collected every way the engine may expose them: record lists on the faction, the
  characters on the map through their `.record`, and the family tree walked from the leader and heir
  (father, spouse, children).
- The same 95 restore rows as live. Only the lookup code changed.

**What to look for in system.log** (lines start `[FAMNAMES]`):
- `factions found: N (...)`: should be about 157.
- `faction fields:` / `record fields:` / `<faction>: N records via ...`: what the engine exposes, for the next fix if needed.
- `restored N historical surnames`.

Only this one file changes. Nothing else in the mod is touched. Rollback: copy `rollback/script/modules/dlva_family_names.nut` back.
