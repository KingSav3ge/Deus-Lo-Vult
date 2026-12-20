# What the TWEX pass changes (20 December 2026)

Built from `snapshots/20261215` (live-mod + live-script) with TWEX 0.8.1. Every change below is in the
staged copies under `stage/data/`; the line-by-line view is in `diffs/`.

## Fixes: things that were broken or could produce an error

### Battle AI formations (`descr_formations_ai.txt`)
- Line 295: `defend_and_fire_at_will` is not a formation order. Changed to `fire_at_will_and_defend`.
- Line 1453: `skirmisher infantry` is not a unit class. Changed to `skirmish infantry`.
- The engine stops reading this file at its first error, so before the fix only the formations above
  line 295 loaded. All 19 now load.

### Battle AI settings (`config_ai_battle.xml`)
- `unit-group-strength-tolerance` (250.0) and `defend-line formed-percentage` (15.0) were written as
  decimals. The engine reads these two strictly as whole numbers, so it couldn't read them. Now 250 and 15.
- `retreat-counter` and the attack battlegroup's formation were single values. The engine reads both
  once per difficulty, so they are now given per difficulty (retreat-counter 90 on all eight; formation
  `ai_triple_missiles_in_front`).
- `max-engage-dist` for six unit groups (open and settlement fights: infantry, missile, cavalry) had
  no value for very_easy, fair, extreme and hell. Filled from very_hard.
- An empty `<variations>` block after `</config>` removed.
- Result: TWEX reports 0 problems and 0 missing difficulties. The 71 retail setting names this engine
  doesn't read are left in place: they never did anything.

### Campaign AI (`descr_campaign_ai_db_ex.xml`)
- 234 decision entries in 103 labels could never be reached: an earlier entry with no `continue`
  already covered every situation they covered. They came from the "v4" personality rows being placed
  above the generated base rows. Removed, so the file says what the AI actually does.
- 7 papal labels had the partner rule split in two; merged (the papacy rule now also carries
  `want_ally` and the alliance points).
- TWEX's survey gives the same behaviour on all 152 labels before and after.

### Units (`export_descr_unit.txt`)
- 13 units listed the `peasant` attribute twice. Duplicates dropped.
- Al holpop militia and Chichimec Scout used `peasant` where the engine reads `is_peasant`. Fixed.
- 7 units had `start_skirmishing`, which isn't an attribute the engine reads. Dropped.

### Trait level names (`export_descr_character_traits.txt`, `text/english/export_VnVs.txt`)
- Two traits had a level with the same name as a level of another trait, which makes the game show
  the wrong text and can confuse trigger checks:
  - `Bloodthirsty` level `Bloodthirsty` (shared with CommandExperience) is now `Bloodthirsty_Lord`.
  - `Healing` (the AI boost trait) level `Battle_Hardened` (shared with CommandExperience) is now
    `AI_Battle_Hardened`.
- Their text keys are renamed to match. CommandExperience keeps both original names.

### Text files (`text/english/`)
- 2,355 keys were listed twice with the same text (names.txt 2,274, expanded_geo 45, export_buildings
  20, export_units 7, export_VnVs 4, campaign_descriptions 2, event_strings 2, historic_events 1).
  Second copies removed.
- 94 keys are listed twice with *different* text. These are left alone for Ian to choose: the game uses
  one of them and the choice is a writing one. The list is in `reports/check_after.txt` (text.key_twice).
- `shortcut.txt` was UTF-8. The game reads these files as UTF-16 LE with a byte-order mark, so it is
  converted.

## Balance

### Unit prices (`export_descr_unit.txt`)
DLVA prices units on the Battle Balance scale: about 590 for 80 militia, upkeep about 15% of cost.
27 units, mostly the Americas factions, were still on vanilla prices (cheap to buy, upkeep about 70% of
cost), which made them cheaper to recruit and dearer to keep than their DLVA peers. They are repriced
on DLVA's scale, keeping each unit's place relative to its old peers:
`cost = 590/80 x men x old_cost / base` (base 180 for old costs up to 200, else 270), upkeep 15% of cost.
Examples: Aztec Spearmen 270 / 188 becomes 530 / 80; Mound Levy 153 / 135 becomes 450 / 70. Three upkeeps
that were plainly wrong are corrected too: Gasmuli 502 to 70, Eagle Warriors 0 to 225, Aztec Bodyguard
0 to 210. Every unit's old and new numbers are in `reports/unit_reprice.json`; the regression used to
find units off the scale is in `reports/unit_fit.json`.

### Buildings, ancillaries, other traits
Checked, nothing changed:
- Buildings whose cost goes down a level are wonder chains of alternatives; admin buildings at zero
  cost are built by script.
- No ancillary errors (`dlva_regalia` giving Subterfuge 9 is a deliberate flag).
- The `Healing` AI boost trait (+3 Command, 70 BattleSurgery) is a deliberate AI bonus.
- `Loseauthority` has a duplicate `auth3` level and `ManagementStarter` gives Piety: noted only.

## Tuning: the campaign AI base

On top of the fixes, every realm that may start wars (112 labels) gets rows for a **human neighbour**
on hard, very_hard, fair, extreme and hell: it plans a war on a smaller edge as difficulty rises. They
sit just before each label's "Directed expansion" rows, so the realm's own temperament still decides
everything else. The 36 labels that never start a war get none. Nothing changes on very_easy to medium.

## Presets for the launcher (`launcher-presets/`)
- Campaign AI: own, relaxed, hardened, warring, peaceful, holy_war, safe_realm. All keep every label
  name and every realm's personality, and change it as a play modifier.
- Battle AI: own, steady, bold, stubborn_walls, engine_defaults.
- Script options: full, historical, sandbox, lean, classic.
See `launcher-presets/FORMAT.md`. The launcher itself is not changed here.

Holy wars was retuned after the TWEX 0.8.2 simulations: the first version added wars rather than moving
them to other faiths (more wars than Age of war). It now plans a war on another faith on 90% of the
realm's own edge (was 80%), with +150 priority against other faiths (was +200) and -300 against fellow
believers (was -150). On 0.8.2 that moves wars across faiths from 63% to 76% with only 13% more wars.
`sim/twex-0.8.2/SUMMARY.md` has the comparison; the first version is kept there as `holy_war_v1`.

## Left as they are
- `Norse_Swordsmen` shares its dictionary entry with a Rus variant on purpose.
- `introduction_*` counters are never set, but merchants have a fallback.
- `dlva_landmark_never` and `dlva_admin_by_script` are deliberate locks.
- 29 campaign AI labels aren't used by any faction or a script in the snapshot (the dated `asc_*`
  phases). They are probably switched to by scripts outside it; left in.
