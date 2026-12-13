# AI army templates: feasibility and prototype

2026-12-07 · STAGED ONLY: nothing is installed or pushed. No EDU or EDB edits.

Ian asked for factions that "play uniquely": the AI should have a few signature army templates it fields well, plus quick
templates for levies, relief and raids. Builds and Units writes the template data
(`work/claude-roster-parity-20261207/templates/army_templates.json`, not there yet). This folder holds the AI side: what M2EX lets a
script do, a consumer module that reads the templates, and the schema fields that module still needs.

## 1. Feasibility

**Answer: (c), a mix of real and soft templates. Both levers are in the M2EX API.**
- **Real templates.** The script queues the missing unit for a template in a settlement's own recruitment queue. The engine
  charges the treasury, and buildings and pools still apply.
- **Soft templates.** Each production pass, the script steers the engine's own recruiting toward the template's category mix.

Everything below is in the M2EX API docs (`work/m2ex-capabilities/api.d.nut.20261031` and `api_compact.txt`). The tag after each
item says how far it has been proven:
- **LIVE:** used by an installed module.
- **DOC:** documented but not yet run in DLVA.

### Queueing units (real templates)

| Member | Signature | Status |
|---|---|---|
| `Settlement.recruitmentOptions()` | `-> table\|null`, a summary with `.count` | LIVE: Labels Redone `labels.nut:1054` |
| `Settlement.recruitmentOption(index)` | `-> table\|null` with `.cost`, `.unitType` (UnitType) and `.agentType` (-1 for units) | LIVE: `labels.nut:1055-1057` |
| `Settlement.queueRecruitmentOption(index)` | `-> bool`: "Put an available recruitment item in the queue and pay for it." | DOC |
| `Settlement.setRecruitmentOption(index, field, value)` | `-> bool`, sets the experience or upgrades of an option before it is queued | DOC (not used) |
| `Settlement.recruitmentQueueCount`, `queuedRecruitment(i)` (`.recruitTime`) | read-only | LIVE: `labels.nut:691` |
| `Settlement.recruitPoolCount`, `recruitPool(i)` (`.unitTypeIndex`, `.available`) | Medieval II pools | LIVE: `labels.nut` |
| `Faction.money` (r/w), `treasuryAtTurnStart` (r), `settlementCount`, `settlement(i)`, `armyCount`, `army(i)` | | DOC; reigns reads factions this way |

### Creating or removing units directly (exists, but not used)

| Member | Signature |
|---|---|
| `Army.createUnit(typeName, experience, armourLevel, weaponLevel, soldiers)` | `-> Unit\|null` |
| `Army.createUnitOfType(type, experience, armourLevel, weaponLevel, soldiers)` | `-> Unit\|null` |
| `Unit.kill()` | `-> bool` |
| `Unit.soldiers` | r/w; writing 0 kills the unit |
| `Unit.type` | r/w; writing it retypes the unit |
| `Unit.army` | r/w; writing it moves the unit to another stack |
| `Faction.spawnArmy(name, lastName, characterType, label, portrait, x, y, age, family, subFaction, unitIndex, experience, weaponUpgrade, armourUpgrade, soldiers)` | `-> Army\|null` |
| `Character.createArmy()` | `-> Army\|null` |
| `spawnArmy` event | fires for the `spawn_army` campaign-script command |

I don't use these. They skip buildings, pools and recruit time, and creating a unit and then charging its cost by writing
`money` would be honest only on paper. Queueing keeps every engine rule.

### Production AI (soft templates)

| Member | Signature | Status |
|---|---|---|
| `Faction.productionAi` | `-> FactionProductionAi` | DOC |
| `FactionProductionAi.setRecruitBias(unitCategory, value)` / `recruitBias(unitCategory)` | `-> bool` / `-> integer\|null` | DOC |
| `FactionProductionAi.setBuildForUnitBias(unitCategory, value)` | `-> bool`, biases buildings that recruit a category | DOC |
| `RegionProductionAi.setRecruitBias(unitCategory, value)`, `.mayRecruit` (r/w), `.productionType` (r/w), `setHint(hint, value)` | per region; re-seeded from the faction values each pass | DOC |
| event `setProductionControllers` | "A faction's production priorities are computed and about to be pushed to its per-region production controllers. Borrowed, writable view." | DOC |
| `Faction.aiTroopPersona` / `aiBuildingPersona` (r/w) | persona index | LIVE (reigns v7) |
| event `calculateUnitValue` | "scoring how strong a unit type is for the campaign AI: recruitment choices, army strength... Return a replacement value or nil. Not used by autoresolve." | DOC; the payload fields are not listed |
| `Army.countUnitsOfCategory(category)`, `Army.unit(i)`, `Unit.type`, `UnitType.category` / `.unitClass` / `.name` / `.index` / `hasAttribute(kw)` / `hasOwnership(factionId)` / `hasEraOwnership(era, factionId)` | reading army make-up and ownership | partly LIVE (`recruit_order.nut` reads `category`, `unitClass` and `mount`) |
| `::Enum.UnitCategory` (6 values), `::Enum.UnitCategoryClass` (11 values: heavyInfantry, spearmenInfantry, missileCavalry ...), `::Enum.UnitClass` | | LIVE (`recruit_order.nut`) |

The questions you asked:
- **Can we read an AI army's units?** Yes: `Faction.army(i)`, then `Army.unit(j).type`, which gives the name, category and class.
- **Can we read what a settlement can recruit?** Yes: `recruitmentOption(i).unitType`, with `recruitPool(l).available`.

### What `dlva_ai_reigns` steers today

`dlva_ai_reigns` touches recruitment in three ways:
- It writes `aiTroopPersona` / `aiBuildingPersona` from the header words (`steer_production` and the persona code around line 25388).
- In the `aiTurn` hook (`steer_production`, line 25684), it scales the agent recruit biases (priests, spies and so on) and the
  counts of regions run for finance, military, growth and culture.

It sets **no unit-category recruit bias** and reads no unit types. The template work does not overlap with it.

### Campaign AI database and config

- `descr_campaign_ai_db_ex.xml` per-label blocks set war, invasion and defence decisions (the asc_ labels). As read for the
  personality work, they hold no per-unit recruit weights.
- Troop mix comes from the troop persona (the header's military word: smith, mao, genghis and so on). That is the only data-file
  lever, and it is coarse: one of seven words.
- There is no recruit-priority knob in M2EX config.

### Open points (tests before any install)

| Test | What | Why |
|---|---|---|
| T-A1 | Run `queueRecruitmentOption` from the console for an AI settlement, then read `money` and the queue. | It must charge, and the item must train next turn. The module also charges the cost itself if the engine does not. |
| T-A2 | Read `recruitBias(k)` for k = 0..10 on one faction's `productionAi`. | `unitCategory` is either `UnitCategory` (0-5) or `UnitCategoryClass` (0-10); the module assumes `UnitCategoryClass` and logs once if reads are null. |
| T-A3 | Check whether `setProductionControllers` hands over a `FactionProductionAi`, and whether its biases are fresh each pass. | The module multiplies the current value; if values carry over between passes, the bias would compound. |
| T-A4 | Run the module in dry run for 10 turns, then turn the dry run off. | The log shows which template and units each AI faction would queue, and the reserve held. |
| T-A5 | Log the `calculateUnitValue` payload once. | If it carries the faction, a per-faction unit value is a third lever, finer than the category bias. |

## 2. The consumer: `dlva_ai_armies.nut` (prototype)

Staged: `stage/dlva_ai_armies.nut`, generated from `dlva_ai_armies_template.nut` + the templates JSON by `build_armies.py`.
It currently runs on `mock_army_templates.json` (3 factions in Builds and Units' schema: england, holy_roman_empire, ayyubids, using
real unit names each faction recruits). The mixes in the mock are placeholders, not a design.

### Once per AI faction turn (`FactionTurnStart`)

1. **Pick the core template.**
   - The pick is a weighted draw among the faction's core templates whose era has arrived. It is seeded by faction and 8-turn
     period, so it is the same after a reload, and the faction rotates its signature armies.
   - Weight = base (core 1.0, quick 0.6) × current-era bonus × reigns type group × temperament × world era × playstyle tag.
     The weights are tables in `build_armies.py` (`W_GROUP`, `W_TEMP`, `W_ERA`, `W_PLAY`). For example, steppe types lean to raid
     and missile templates, castellan and cautious rulers to defence, conquerors to siege and field armies.
   - The weights are squared, so the favourite wins most periods but not all.
2. **Situational quick templates.**
   - A besieged settlement recruits from a relief or levy template.
   - A faction with fewer than 8 land units recruits from a levy template.
3. **Top up.**
   - Count the faction's land units by role, across all its stacks.
   - Find the role furthest below the template's share, then queue one unit for it in a settlement. The choice is the template's
     own unit first, then its fallbacks, then any unit of that role the settlement can recruit.
   - Limits:
     - One unit per settlement and two per faction per turn.
     - Only when the settlement's queue holds fewer than 2 items.
     - Never from an empty pool.
     - Never below a money reserve: 35% of turn-start money, at least 800, scaled by temperament (gambler 0.5×, miser 1.8×).
   - Cost check: if the treasury did not drop, the module charges the cost and logs it. There are no free units.
4. **Soft steer (`setProductionControllers`).** Each category's recruit bias is scaled by the template's share of that role,
   between 0.5× and 2× (strength 0.5).

### Personality inputs

- **Behaviour type:** built into the module's data from the live reigns DATA.
- **World era:** read from the `dlva6_era` counter that reigns already writes.
- **Temperament:** reigns keeps it in a local table, so the module needs one accessor in `dlva_ai_reigns.nut` (below). Without
  the accessor, temperament weights stay neutral.
- **Tech era:** taken from the year (era 0 from 1080, 1 from 1250, 2 from 1350, 3 from 1450) until Builds and Units confirms what
  its `era` field means.

### Patch plan for `dlva_ai_reigns.nut`

Add this at the end of the file, beside `dlva_reigns_list`, as a read-only accessor. Nothing else changes:

```
getroottable().dlva_reigns_state <- function(nm) {
    if (!(nm in rg.st)) return null
    local s = rg.st[nm]
    return { type = cur_type(nm), temp = s.temp, amb = s.amb, era = DATA.eras[rg.era].key }
}
```

`cur_type(nm)` (reigns line 25449) returns the switched type when reigns has changed it mid-reign, and the native type otherwise.

### Checks done

- The builder found 0 problems on the mock (all unit and fallback names exist in the live EDU and the faction owns them).
- Static checks: brackets balance, no `base`, no `delete`, all 39 local functions are defined before use. It self-starts at
  load like reigns.
- The `pick-sim.txt` simulation shows England rotating longbow line and siege train about 60/40 over 400 turns.

It has not been run in game. It ships with `dry_run` on.

## 3. Schema requests for Builds and Units

The consumer runs on the schema as announced (`faction -> [{id, kind, era, purpose, units:[{type, count}]}]`). These fields would
make it much better:

1. **`role` per unit:** one of `general, spear, melee_inf, missile_inf, gunpowder, light_cav, shock_cav, missile_cav, siege`
   (the roster audit's roles). Without it, the module derives the role from EDU category and class. That works but can misfile
   units, for example dismounted cavalry listed as spear.
2. **`fallback` per unit:** a list of EDU names that can fill the slot when the main unit cannot be recruited yet (tier, pool,
   region).
3. **`era` meaning:** is it the EDU ownership period (0-2), a game year, or a tier? The module accepts 0-3 or
   early/mid/late/gunpowder and maps the year to a period.
4. **`purpose` vocabulary:** a fixed list, so personality weights can attach to it. The module uses
   `field, shock, missile, siege, defence, raid, relief, levy, naval`.
5. **Optional `min_building`** (EDB level) per template or slot: lets the AI skip a template it cannot fill without probing
   every settlement. The module already checks real availability, so this is a speed and logging aid, not a must.
6. **PLAYSTYLES tags:** the list of tags, so each gets weights. Unknown tags are neutral and listed by the builder.
7. **Naval templates:** mark them with `kind` or `purpose`. The prototype ignores ships.

## 4. Next steps

1. When `army_templates.json` and `PLAYSTYLES.csv` appear, run
   `py -3.13 -I -B build_armies.py --templates <file> --playstyles <csv> --output stage` and fix any problems it reports.
2. Run console tests T-A1 to T-A3 and T-A5 in one session (about 10 minutes, game running, a 1180 campaign).
3. Add the reigns accessor (patch plan above) as a reigns v7.5 stage, so it installs together with the armies module.
4. Install the module with `dry_run` on (T-A4), read the `[ARMIES]` lines for 10 turns, then turn the dry run off.
5. Optional: if T-A5 shows a faction in the payload, add `calculateUnitValue` weights for each faction's signature units.

## Files

- `dlva_ai_armies_template.nut`: the module source (`@@DATA@@` is filled by the builder).
- `build_armies.py`: validates the templates against the live EDU, ownership and reigns DATA, and writes `stage/dlva_ai_armies.nut` and `stage/RECEIPT.json`.
- `mock_army_templates.json`, `mock_playstyles.csv`: 3-faction mock in the announced schema.
- `stage/`: the built module (from the mock), its receipt and `pick-sim.txt`.

---

## 5. Real build on Builds and Units' templates (2026-12-07 23:30Z)

The input is `work/claude-roster-parity-20261207/templates/army_templates.json` (schema_version 1) plus `PLAYSTYLES.csv`. Its
units are validated against the **parity2 stage EDU** (`parity2/stage/data/export_descr_unit.txt`, 676 types), because the templates
assume it.

**Result:**
- 0 problems and 0 notes.
- 195 factions and **1,546 templates** (728 core, 585 quick, 233 naval), using 535 distinct unit names.
- `stage/dlva_ai_armies.nut` is 297,538 bytes; units are stored as indices into one name table. The live reigns nut is 397 KB.

**Builder changes:**
- Era objects `{name, from, to}` are read. A template is usable from `from` onward. It gets a ×1.25 bonus in its own window and
  ×0.5 afterwards, so an older template stays as a fallback. The year comes from `Campaign.year`.
- `kind`/`role` `naval`: fleets are a separate track, only when `Faction.hasSeaAccess` is true (as reigns uses it). The track
  queues at most one ship per turn in a port, with a 1.5× money reserve.
- The top-level `schema_version`, `eras`, `purposes` and `playstyle_tags` are read. All 13 tags have weights, starting from
  Builds and Units' table; `secondary_tag` counts at half strength. The template `weight` (0-1) scales the base weight.
- Ownership counts the faction **or its culture** (`descr_sm_factions`).
- `min_building` is validated as data but not carried into the nut. The module asks each settlement what it can recruit
  this turn, which is the engine's own answer.

**Module changes:**
- The role comes from the template data first, then from EDU category and class.
- Quick triggers are: besieged, then relief/defence/levy; fewer than 8 land units, then levy/relief/defence; and for one
  settlement per turn, a raid roll of 0.12 × personality weight, capped at 0.2.
- The core template is re-drawn when the era changes.

**Static checks:**
- Brackets balanced (`check_nut.py`; its 3 remaining lines are reigns-only name checks).
- No `base`, no `delete`.
- All 43 local functions are defined before use (`check_order.py`).
- It self-starts at load.

### Simulation (`simulate_armies.py`, `stage/sim-400.txt`, `stage/sim-1200.txt`)

10 factions: england, france, holy_roman_empire, ayyubids, cumans, venice, kilwa, mayans, upemba_communities, zengids_mosul.
The world is synthetic: timescale 0.25 per turn, so 400 turns runs from 1180 to 1279. A new ruler comes every 40-80 turns,
reigns' world era changes every 60 turns, and a settlement is besieged on 4% of turns.

- **400 turns:** every faction stays on `field_early_core` until 1250 (turn 280), because the data has only one early core
  template per faction. After 1250 the signature template takes over (England missile, France and HRE shock, Ayyubids, Cumans
  and Venice raid). Siege armies come up a few periods. There are 1-9 core switches per faction and one era re-draw each.
  - Raids: 23-74 quick raid picks (steppe and jihad factions most).
  - Besieged reliefs: 8-27.
- **1,200 turns (to 1479):** the signature template is active 33-61% of periods (Cumans raid 61%, France shock 43%, England
  missile 33%). Late templates come in after 1400, at 13-23% of periods. There are 26-69 core switches over 300 years.

### Data request from this run

Each faction has **one early core template**, so in 1180-1250 (the first 70 years, the 1.16 test window) no faction rotates its
core army and every faction fields the same `field` mix. Two or three early core templates per faction would let signature
armies show from the start. One option is the playstyle template at early tier.

### Dependency on roster parity

The live EDU is 041ac552 with 552 types. **116 of the 535 template units are not in it** (the parity additions, for example
Forest Spearmen and Palisade Defenders). `install.py` refuses until the live EDU has every unit. Install roster parity first, then
rebuild with `--edu <live EDU>` to confirm.

### Install set (`install.py`)

- `--check`: shows the staged module, the refusals and whether the game is running. Passes on the live EDU since 12-08 (section 6).
- `--install`, with the game closed and Ian's typed approval:
  1. Runs `ai-personalities-v7-4/install_v74.py --install`, which rebuilds reigns **v7.5** on the live files, backs it up and
     verifies it. The 12-08 stage run (run-20261208T030539Z) goes cf8438bf to 3a822a2d (559,313 bytes): the accessor, 1,506 title/heir/ruler/office ancillaries and 4 new faith traits. Strat and script
     do not change.
  2. Copies `dlva_ai_armies.nut` (new file, `dry_run` on) and verifies it.
  3. If step 2 fails, rolls reigns back.
- `--rollback <run>`: removes the armies module (or restores what it replaced), then runs install_v74's rollback.

### Console tests for the first launch (game running, fresh 1180 campaign, `sq` console)

1. `sq print(::dlva_reigns_state("england"))`: returns a table (v7.5 accessor live).
2. `sq ::dlva_armies_show("england")`: type, temperament, playstyle and templates with weights.
3. Charge test (T-A1): for one AI settlement `s`, `sq local m=s.owner.money; s.queueRecruitmentOption(0); print(m+" "+s.owner.money)`.
   The second number must be lower.
4. Bias index (T-A2): `sq local p=::Campaign.current().factionByName("france").productionAi; for(local k=0;k<11;k++) print(k+" "+p.recruitBias(k))`.
   The module assumes UnitCategoryClass indices 0-10.
5. Play 5 turns, then read `[ARMIES]` lines in `system.log`: core picks, and `DRY ... would queue` lines with costs.
6. If the lines look right: `sq ::dlva_armies_dry(false)` and play 5 more turns. Treasuries should drop only by queued costs,
   and the queue should never empty a pool.

## 6. Rebuild on the live roster (2026-12-08 03:10Z), stage only

- Inputs: live EDU ce509c0e (roster parity 4 installed 03:03Z), final templates bc81bd4e, live descr_sm_factions, staged reigns
  v7.5 3a822a2d. Output `stage/dlva_ai_armies.nut` 339925e3, 382,458 bytes. Built against the live reigns too: byte-identical.
- 0 problems, 0 notes. 195 factions; 2,042 templates (1,224 core, 585 quick, 233 naval); 562 units, all live EDU types owned
  by their faction or its culture. `install.py --check`: no problems. `check_order.py`: 43 local functions, none used before
  definition, no `base` or `delete`.
- Consolidation map (parity4, 105 rows, 44 merged-away names): the armies module uses only two of them, Americas Bowmen and
  Americas Dart Throwers. Both are still live types, and only factions that own them use them. The merge only skipped granting
  them to the Aztec-area realms. The reigns nut holds no unit names: troop personas are the engine's AI persona words
  (smith, mao, ...), not units. Nothing to fix.
- Reigns v7.5 on live: the hash moves cf8438bf (396,727 bytes) to 3a822a2d (559,313 bytes). DATA.ancs goes from 738 to 2,244:
  1,047 dlva_title, 195 dlva_heir, 195 dlva_ruler and 69 dlva_office, all with effects, so they feed the leader's personality
  vector when held. 4 new traits (DLVA_PerkunasBlessing, Pilgrim, SkyFavour, SpiritGuide). Strat and campaign_script do not change.
- Simulation (`stage/sim-400.txt`, 1180-1279): every sampled faction now rotates in the early window, with 22-38 core switches
  and 3-5 early cores in use (for example England field/field_2/missile/siege; Cumans raid/missile/field). One era re-pick at 1250.

## 7. v2 (12-09, staged; install_v2.py)

Why 72 of 164 factions picked a core template but never queued in the 12-09 7-turn run (diag_never_queued.py,
feasibility.py on live strat/EDB/descr_regions): 58 had no recruitable unit for any role the template was short of
(1180 recruitment is regional: 3,258 recruit_pool lines need a hidden resource, 2,151 a religion share), 10 were held
by the 800 floor on 1,500-3,000 treasuries, 4 were near misses. Ownership was not a cause (builder check: 0 problems).
v2 changes:
- module: nearest-role stand-ins (NEAR_ROLE), any land role for armies under levy_below; a role that fails on money
  tries the next instead of stopping; floor capped at floor_frac (0.4) of the treasury; spend cap spend_frac (0.25)
  per faction-turn (a faction under levy_below may buy one unit over it, never below the reserve); SKIP log once per
  faction per log_every (5) turns: spend_cap / below_reserve / pool_empty / no_option / queue_full / no_template.
- builder: core templates starting before 1230 are weighted by the share of their land units in roles the faction
  can recruit by turn 6 (factor 0.35..1.0); RECEIPT start_feasibility lists the shares. Mean share 0.43.
Offline estimate for the 72 at turn 1: 64 would queue, 6 recruit nothing at all from their starting buildings
(ahlatshahs, antioch, bosnia, norse_greenland, tripoli, zengids_aleppo), 2 held by the cap (alania, khwarezm).

## 8. v3 (12-09, staged; install_v3.py)

Built on claude-templates-settlement-20261209/templates/army_templates.json (97fd71ab: settlement_type + cover per
template, 332 start templates) against the live EDU 5de1a080 and EDB 61b29261 (early recruit). stage-v3 589302ea.
- builder: row[7] = [type either/castle/city, castle cover, city cover, start]; DATA.castle_only = units whose EDB
  recruit_pool lines sit only at castle levels (236 of 568); RECEIPT records the EDB hash.
- module: template weight x (castle share x castle cover + city share x city cover), floor min_mix 0.1; quick
  templates use the recruiting settlement's own type; start templates x start_bonus 1.5 before 1200; castle-only units
  never queued in a city; growth rule: a faction whose mix already matches but is smaller than one template army
  grows in the template's proportions (without it, 12 factions whose start army matched never queued).
- install_v3.py refuses unless live armies = v2 94f9bf45 and live EDB = the build's EDB.
estimate_turn1.py (live data, turn 0): the 72 -> v2 70 queue (44 by stand-in), v3 69 (13 by stand-in); 3 held by the
25% cap (alania, hejaz, khwarezm). Early sim (80 turns, 165 factions): start templates hold 67% of turns.

## 9. v3b (12-09, pre-staged; install_v3b.py)

Same module as v3, built on the castle-map templates (claude-castle-recruit-20261209/templates-castles, c0320e5d) with
--mod-data claude-castle-recruit-20261209/validate-data (castles strat 8eaefa27, castle-recruit EDB e5d26e0d) and the
live EDU 5de1a080. stage-v3b 3e1b9d8a (= Builds' validate nut). install_v3b.py refuses until the live strat, EDB and EDU
are those three; accepts live v2 or v3. If the castles never install, install_v3.py (589302ea) stays the path.
Sim (80 turns; simulate_armies.py reads the mix from DLVA_STRAT): 56 starting castles in 44 factions. Castle-typed core
share of turns: v3 on today's map 0.108 overall; on the castle map v3 0.133 / v3b 0.157 overall, castle owners 0.26 -> 0.35.

## 10. Globe map check (12-10, strat 5d63334c)
v3 rebuilt on the globe strat + live EDU 5de1a080 / EDB 61b29261: byte-identical 589302ea (no faction's settlements,
buildings or castles changed; feasibility shares identical). install_v3.py --check unchanged. v3b STALE (stage-v3b/STALE.txt).
