# DLVA launcher presets from the TWEX pass (2026-12-20)

For the thread that builds the DLVA launcher. Same layout as the launcher's `presets.dat`, plus options.

- `cai/<id>.xml`: a whole `descr_campaign_ai_db_ex.xml`. Every label name is kept, so the campaign and
  the AI personalities script still find them. Ids, in order: `own`, `relaxed`, `hardened`, `warring`,
  `peaceful`, `holy_war`, `safe_realm`. `own.xml` is the same file the TWEX pass installs as the mod's
  own (keep the launcher's rule that "own" means the mod's file; the copy is here for a fresh install).
- `bai/<id>.xml`: a whole `config_ai_battle.xml`. Ids: `own`, `steady`, `bold`, `stubborn_walls`,
  `engine_defaults`. `own.xml` is the fixed base the pass installs.
- `options/<id>.json`: which script systems are on. `{"id","name","desc","on":[module files],"off":[...],
  "also_off_because_they_need_an_off_system":[...]}`, module names as in `Systems.cs` (without `.nut`).
  Built against `Systems.cs`'s list and `Needs`, so applying "off" then "on" with the launcher's own
  Plan() gives the same set. Core modules are never listed. Ids: `full`, `historical`, `sandbox`,
  `lean`, `classic`.
- `about.json`: the name and one-line description of every preset, and the order to show them in.

The previous campaign AI presets (balanced, expansionist, defensive, opportunist, loyal_ally,
merchant, horde, minor_power) and battle presets (balanced, aggressive, cautious, siege_defender) are
replaced: they rebuilt every label from one TWEX preset, which wiped DLVA's per-realm personalities.
The new ones keep each realm's personality and move it as a play modifier.
