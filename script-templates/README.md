# DLVA script templates for M2EX

Reusable templates of the scripts made, rebuilt, redesigned or repurposed for **Deus Lo Vult: Ascendance**
(DLVA), a Medieval II: Total War mod on M2EX. Shared by T!DEMARCH Studios, December 2026.

**Licence:** MIT (see `LICENSE`). Ideas taken from other mods are credited in `CREDITS.md`.

Every template keeps the working logic and structure of the installed DLVA file. What changed:

- Each `.nut` opens with a **TEMPLATE** block: what it does, what to change, how to load it, the hooks and
  M2EX API it uses, what it depends on, and anything to check.
- Large data tables were cut to **two example entries** and marked `TEMPLATE-DATA` (the DLVA build has
  ~190 factions and ~950 regions; the examples show the shape). Faction and region names left in the
  examples are DLVA's and only illustrate the format.
- The DLVA mod folder name is replaced by `YOUR_MOD_FOLDER`.
- One bug fix while templating: `local_unit_names.nut` called `.find()` on strings (always throws in
  Quirrel); it now uses `.indexof()`.

The modules are **not a drop-in mod**: with the data cut they will run but do little until you fill the tables
for your own factions and regions. They are meant to be read, copied and adapted.

## File names

The files were renamed for this pack to say what they do. In DLVA's own install they carry the old names:

| In this pack | In DLVA |
| --- | --- |
| `00_panel_kit.nut` | `dlva_00_ui_compat.nut` |
| `01_event_engine.nut` | `dlva_01_incidents.nut` |
| `ai_personalities.nut` | `dlva_ai_reigns.nut` |
| `ai_army_templates.nut` | `dlva_ai_armies.nut` |
| `ai_activity_log.nut` | `dlva_ai_watch.nut` |
| `ai_rebel_push.nut` | `dlva_ai_rebelpush.nut` |
| `ai_siege_and_invasion_watch.nut` | `dlva_ai_warwatch.nut` |
| `realm_economy_bb_systems.nut` | `dlva_realm.nut` |
| `grain_and_famine.nut` | `dlva_grain.nut` |
| `court_and_crown.nut` | `dlva_crown.nut` |
| `siege_aftermath_and_revolts.nut` | `dlva_settlements.nut` |
| `convoys_mercenaries_border_quarrels.nut` | `dlva_trade_war.nut` |
| `settlement_rule_types.nut` | `dlva_province.nut` |
| `small_realm_income.nut` | `dlva_purse.nut` |
| `faith_leaders_and_holy_wars.nut` | `dlva_faiths.nut` |
| `faith_yearly_practices.nut` | `dlva_faith_ways.nut` |
| `military_orders_events.nut` | `dlva_orders.nut` |
| `reformation_and_missions.nut` | `dlva_missions.nut` |
| `union_of_krewo.nut` | `dlva_baptism.nut` |
| `culture_mechanics.nut` | `dlva_cultures.nut` |
| `regional_cultures.nut` | `dlva_culture_depth.nut` |
| `settlement_lordships.nut` | `dlva_titles.nut` |
| `military_offices.nut` | `dlva_offices.nut` |
| `provincial_great_offices.nut` | `dlva_provinces.nut` |
| `generals_and_climate.nut` | `dlva_climes.nut` |
| `local_unit_names.nut` | `dlva_local_names.nut` |
| `historical_surnames.nut` | `dlva_family_names.nut` |
| `technology_spread.nut` | `dlva_tech.nut` |
| `inventions_charters_envoys.nut` | `dlva_ventures.nut` |
| `historical_turning_points.nut` | `dlva_history.nut` |
| `dated_disasters.nut` | `dlva_shocks.nut` |
| `formable_nations.nut` | `dlva_formables.nut` |
| `colonies_and_revolts.nut` | `dlva_breakaways.nut` |
| `prestige_victories.nut` | `dlva_victories.nut` |
| `community_homeland_goals.nut` | `dlva_community_homelands.nut` |
| `siege_reserves_pilot.nut` | `dlva_building_reserve_pilot.nut` |
| `story_events.nut` | `dlva_stories.nut` |
| `opening_book.nut` | `dlva_prologue.nut` |
| `succession_guard.nut` | `dlva_succession.nut` |
| `starting_access.nut` | `dlva_access.nut` |
| `armies_at_home_and_veteran_names.nut` | `dlva_host.nut` |
| `court_heir_and_council.nut` | `dlva_court.nut` |
| `realm_ledger.nut` | `dlva_ledger.nut` |
| `02_options.nut` | `dlva_02_options.nut` |
| `faction_revival.nut` | `dlva_revival.nut` |
| `unit_upgrades.nut` | `dlva_upgrades.nut` |
| `unions_by_agreement.nut` | `dlva_unions.nut` |
| `realm_tidings_and_last_stands.nut` | `dlva_tidings.nut` |
| `great_people.nut` | `dlva_people.nut` |
| `natural_wonders.nut` | `dlva_wonders.nut` |
| `minimap_zoom_on_load.nut` | `dlva_minimap.nut` |
| `ui/panel_kit_renderer.nut` | `ui/dlva_ui_compat.nut` |

`00_panel_kit` and `01_event_engine` start with numbers on purpose: modules load in name order and the
others use them. Console commands (`sq ::dlva_..._probe()`), log prefixes and saved-state names inside the
files still use DLVA's names; rename those to your own along with the file.

## How to load a module in M2EX

1. Copy the `.nut` into `<Medieval II Total War>\script\modules\` (the game root; the stock
   `script\main.nut` requires every file there on the first campaign map or battle frame, under every mod).
2. Keep a mod gate in the file (most check `::game.modName()` or a faction only your mod has).
3. Copy what it depends on: anything using `::dlvaInc` needs `01_event_engine.nut`; anything using
   `::dlvaUI` needs `00_panel_kit.nut` **and** `script/ui/panel_kit_renderer.nut`, plus
   `hud.keepScene(true)` in `ui/main.nut` (see `docs/ui_main_patch.md`).
4. Start a campaign, open the console and run the module's probe, e.g. `sq ::dlva_purse_probe()`. Read
   `system.log.txt` for its log prefix, or `script: MOD FAILED [modules.<name>]` if it did not compile.
5. Rename the `dlva_` prefix, the `::persistent` namespace and the console names to your own so two mods
   never share state.

Before installing, run the checkers in `tools/` on your edited file:
`python tools/quirrel_pitfalls.py my_module.nut`, `python tools/nut_lint.py my_module.nut`,
`python tools/freevars.py my_module.nut`.

## Index

"Seen loading in game" means the DLVA version of the script loaded without errors in the launch of 13 December 2026.
Entries dated 14 Dec refer to a launch of eight turns that day, with no failed modules.
It does not mean every feature was played through. The templates themselves, with their cut data, have not been run.


### Core services (load first)

| File | What it does | Seen loading in game |
| --- | --- | --- |
| `00_panel_kit.nut` | Immediate-mode panel kit (::dlvaUI) rebuilt on the daRg overlay after M2EX dropped ::UI. Launcher strip of medallion buttons, one window at a time, tabs, bars, wrapped text, tooltips, wheel scroll. Screens call kit.register({id,title,tip,icon,order,draw=function(area){...}}). | yes |
| `01_event_engine.nut` | Shared services for event modules: engine-clock quarters, once-per-save receipts, an accept/decline card queue (one player card at a time, AI answers at once), a chronicle, news routing and promises with due dates. | yes |

### AI

| File | What it does | Seen loading in game |
| --- | --- | --- |
| `ai_activity_log.nut` | Read-only log of what the campaign AI does each round: towns taken, sieges and their age, idle armies, treasuries, turn times. The next two need it. | not yet (written 14 Dec) |
| `ai_army_templates.nut` | Per-faction army templates. Each AI turn: pick an active template by personality, steer recruiting via setProductionControllers -> setRecruitBias, add quick templates (relief/levy/raid) when besieged or short, and top up through Settlement.recruitmentOption/queueRecruitmentOption without ever creating free units. | yes; the v5 recruitment change not yet |
| `ai_personalities.nut` | Living AI personalities: a behaviour vector summed from six layers (base type, world era, ambition, ruler temperament, trait quirks, mood drift) that drives production personas, betrayal tag, agent/region biases (aiTurn) and stance to every faction (calculateLtgd). Switches Faction.aiLabel mid-game. | yes; the Hindu and Buddhist faith family not yet |
| `ai_rebel_push.nut` | Sends a strong idle AI army at a weak rebel town next door, and the nearest one against rebels in its own land. Starts in dry run: it only logs until you switch it on. | not yet (written 14 Dec) |
| `ai_siege_and_invasion_watch.nut` | Logs AI sieges that could be ended by assault, and which armies could gather against an invader. Gives no orders. | not yet (written 14 Dec) |

### Realm, economy and settlements

| File | What it does | Seen loading in game |
| --- | --- | --- |
| `court_and_crown.nut` | Court mechanics on the incidents core: regency for under-age rulers, commander allegiance demands, estates charter when taxes are high and order falls, local worship rights, a foreign patron subsidy for a losing player. | yes |
| `grain_and_famine.nut` | Grain stores, shortage and famine stages judged against each town's own learned seasonal normal, paid relief, delivery contracts drawn at signing (reload-safe), displacement along protected routes. | yes |
| `settlement_rule_types.nut` | Form of rule per settlement (native / settlers / royal governor) kept as a building chain the script places; capture asks the human ruler, AI chooses by rule. Idea from EB II, no EB code. | yes |
| `small_realm_income.nut` | Income floor for tiny realms via Faction.kingsPurse (own purse + stipend), re-applied each quarter and on load. | yes |
| `realm_economy_bb_systems.nut` | Port of Bulgarian Brigade-style campaign systems to M2EX: inflation, economy score and sector events (switch EDB counters), investments and loans, government/military points that open building gates, defence spending, unit limits, Black Death window, ally sight sharing; with a panel. | yes |
| `siege_aftermath_and_revolts.nut` | Settlement aftermath on the incidents core: post-siege cards, market reopening, lasting damage, revolt stages, winter quarters. Every change is detected by comparing this quarter with the saved last quarter. | yes |
| `convoys_mercenaries_border_quarrels.nut` | Convoys for blockaded ports, mercenary arrears, frontier incidents between neighbours, port charters that survive succession only if honoured. | yes |
| `unit_upgrades.nut` | Veterans standing in a town that can recruit the better unit are re-equipped for gold and chevrons. Regiments can be named. AI realms use the same rules. | loads (14 Dec); features not yet seen |

### Faith

| File | What it does | Seen loading in game |
| --- | --- | --- |
| `union_of_krewo.nut` | A timed, conditional historical offer between two factions (Krewo-style union): proposer card or AI auto-propose, answer card or AI 2-in-3 accept, second offer after refusal, outcome locked once and saved. | yes |
| `faith_yearly_practices.nut` | One yearly practice per faith (pilgrimage, monastic endowment, waqf, financiers, omens, sacred groves, ...), with player cards and AI rules. | yes |
| `faith_leaders_and_holy_wars.nut` | Faith leaders, favour (0-10) and scripted holy wars for faiths the engine leaves out (the engine only has Pope/crusade for catholic and jihad for islam), elected councils voting by priest piety, and a Faiths screen. | yes |
| `reformation_and_missions.nut` | A dated religious movement (Reformation-style) spreading through a zone once a technology is held, AI adoption via set_religion, and colonial missions shifting held regions toward the owner's faith up to a cap. | yes |
| `military_orders_events.nut` | Dated + conditional events for military orders (founding, merges, dissolution, emergence of an order faction) that set event counters the EDB reads. | yes |

### Culture

| File | What it does | Seen loading in game |
| --- | --- | --- |
| `regional_cultures.nut` | Regional cultures on top of faction cultures: per-region culture tags, ethos/traditions (applied as EDB effects gated on hidden resources), a cultural regiment, and culture-clash unrest for foreign rulers. Has a panel page. | yes |
| `culture_mechanics.nut` | One living mechanic per faction culture (tournaments, communes, boyars, court intrigue, mamluks/iqta, trans-Saharan trade, monsoon trade, steppe tribute, etc.) with a 'Ways of Your People' panel page. | yes |

### Characters, offices and titles

| File | What it does | Seen loading in game |
| --- | --- | --- |
| `generals_and_climate.nut` | Hidden clime labels on campaigning lords from the climate/ground of their tile; EDCT triggers turn them into acclimatisation traits and Hard Country / Familiar Ground modifiers. Idea from EB II, code written for DLVA. | yes |
| `military_offices.nut` | Three military offices per faction (commander, marshal, admiral) as ancillaries named by culture group; vacancies go to the best general by command/career. | yes |
| `provincial_great_offices.nut` | Great provincial offices (Duke of X, Strategos of Y) held for the faction that holds the key city, given to the lord governing it, named by culture group. | yes |
| `great_people.nut` | Historical scholars, builders, poets, captains and others seek a patron in their own lifetimes. A ruler takes them in for a price and a pension; they leave a court in debt, and leave a legacy at death. | loads (14 Dec); features not yet seen |
| `succession_guard.nut` | Names an heir when a faction has none, and crowns the best living lord when it has no living leader, so a realm does not fall while a grown lord is left. Raises a young kinsman when an ageing leader has nobody to follow him. | yes: crowned a leader and named heirs (14 Dec); the young kinsman not yet |
| `starting_access.nut` | Military access on turn one between vassals and lords and between listed pairs, which `descr_strat` cannot express. | not yet (written 14 Dec) |
| `settlement_lordships.nut` | A lordship ancillary per settlement given to its governor, renamed by culture/faith/size (Count of Paris, Emir of Aleppo); ruler and heir titles follow succession; raises ancillary limit. | yes |

### Names

| File | What it does | Seen loading in game |
| --- | --- | --- |
| `historical_surnames.nut` | Once at a new campaign, writes historical surnames back through characterRecord.lastName for characters the engine renamed when descr_strat linked them to a father. | yes |
| `local_unit_names.nut` | Shows units under the player faction's own name, e.g. 'Local Name (Common Name)', by writing UnitType.displayName during the human turn and restoring on unload. | yes |

### World, history and victory

| File | What it does | Seen loading in game |
| --- | --- | --- |
| `colonies_and_revolts.nut` | Colony / breakaway chain using dormant faction slots (dead_until_resurrected): when a crown holds enough of a zone, hand the slot those settlements, make it a client (vassal), raise an army, rename it; later revolts turn the slot against its crown and defect local generals. | yes |
| `siege_reserves_pilot.nut` | Pilot (written by Codex for DLVA): during a siege, a settlement's barracks levels raise extra defenders from a per-level unit list, capped, then removed after the siege. | yes |
| `community_homeland_goals.nut` | Generated by Codex for DLVA: small homeland goals for community factions (seasonal reward if buildings exist, a guard goal with garrison count). | yes |
| `formable_nations.nut` | Formable nations as scripted unions (M2EX cannot create factions): when a faction holds every required region group, it is renamed in place (re-applied every load), juniors hand over their last towns, treasury grant, event counter formed_<id>. | yes |
| `historical_turning_points.nut` | Historical windows: a dated group opens early, tests the live map, and the first witnessed outcome locks it; follow-ups stay tied to the same expedition. Example: a Fourth-Crusade-style route. | yes |
| `story_events.nut` | Dated story events tested against the live map: plain news, accept/decline cards with an AI answer, delayed follow-ups. Helpers raise rebels, land an army, hand over a town, wake a dormant faction, shift a faith, start a crusade, and reward reuniting an old realm. | yes |
| `natural_wonders.nut` | Shows a picture and a short text the first time one of the player's family earns a "saw a natural wonder" trait. | loads (14 Dec); features not yet seen |
| `opening_book.nut` | A book that opens a new campaign: chapters, pages of text and a last page on your neighbours. Needs the panel kit; falls back to scrolls. | yes |
| `dated_disasters.nut` | Dated localized disasters (example: an earthquake) with a rising per-quarter chance over a window, reload-safe saved rolls, damage by exposure tier, and a paid repair card. | yes |
| `technology_spread.nut` | Faction-by-faction technology spread: per-round rolls boosted by homeland, neighbours, war, ports, required buildings; learning a tech grants units per faction (UnitType.setOwnership) and retires others; optional ocean attrition, contact, virgin-soil epidemics, colonial AI. | yes; the ownership read-back too (14 Dec) |
| `inventions_charters_envoys.nut` | Adoption of known civil techniques town by town, ransom chronicle, overseas venture charters, refugees, foreign delegations. | yes |
| `prestige_victories.nut` | Prestige victories on top of descr_win_conditions (the engine has no scripted 'you win'): hegemony share of a macro-region, holy cities, faith leadership, trade hubs, imperial crowns, endurance; paid once, trait on the leader, panel. | yes |
| `faction_revival.nut` | Brings a fallen faction back once: the player restores it as an ally from its old capital, or it rises by itself in a restless town. | loads (14 Dec); features not yet seen |
| `unions_by_agreement.nut` | Long-standing allies of one faith join their crowns by treaty. Towns, garrisons and lords pass over, and the realm may take a new name. | loads (14 Dec); features not yet seen |
| `realm_tidings_and_last_stands.nut` | News when a neighbour or ally rises, declines, or has its capital besieged or lost. A beaten AI realm makes one last stand. | loads (14 Dec); features not yet seen |
| `court_heir_and_council.nut` | Choose your heir, win over the lords or pardon the towns, and hear of new rulers abroad. | not yet (written 14 Dec) |
| `armies_at_home_and_veteran_names.nut` | Field armies in their own land slowly refill their ranks for pay, for every realm, and veteran regiments earn a name. | not yet (written 14 Dec) |

### UI

| File | What it does |
| --- | --- |
| `script/ui/panel_kit_renderer.nut` | daRg renderer for the `::dlvaUI` panel kit: draws the recorded rectangles, images, text and hot spots each frame, with tooltips and wheel scrolling. |
| `docs/load_modules_for_one_mod.md` | Why modules also run under other mods, and the check in `script/main.nut` that stops it. Not yet tested in game. |
| `docs/ui_main_patch.md` | The three changes DLVA made to the stock `ui/main.nut` (keepScene, labels on the campaign map, Labels Redone hook). |
| `02_options.nut` | Switches for optional scripts, saved with the campaign, on one panel page. Other scripts ask ::dlvaOptionOn("id"). | not yet (written 14 Dec) |
| `minimap_zoom_on_load.nut` | Presses the minimap's own zoom-in button once when the campaign map loads. | not yet (written 14 Dec) |
| `realm_ledger.nut` | A sortable table of every town and a treasury page with this turn and last turn. Read-only. | not yet (written 14 Dec) |

### Campaign script and data files

| File | What it does |
| --- | --- |
| `campaign_script/campaign_script_patterns.txt` | Eight campaign_script.txt blocks: AI betrayal dispositions, reveal the known world once, a historical death exactly once, unlock in a historical year, switch content on at start, alternating seasons, a player yes/no event with expiring answers, a debug census. |
| `data/descr_ex.template.txt` | `max_factions`, `client_status_enable`. |
| `data/descr_caps_ex.template.txt` | `fog_of_war_shroud`, `enable_file_toggles`, `sprite_format xml` (each one cost DLVA time when missing). |
| `docs/edct-edan-edb-patterns.md` | The trait, trigger, ancillary and EDB shapes the modules pair with: hidden label traits, offices as ancillaries, HasAncType rule, event-counter and hidden-resource gates, script-placed buildings, descr_strat shapes. |
| `docs/holy-war-traits.txt` | The four traits `faith_leaders_and_holy_wars.nut` gives and removes, and how a building reads its holy war counter. |

### Build and install tools (Python 3)

| File | What it does |
| --- | --- |
| `tools/quirrel_pitfalls.py` | Flags `base` as identifier or key, `.find(`, `delete`, `::campaign.`, writes to `UnitType.name`, calls above a local function's definition. |
| `tools/nut_lint.py` | Bracket balance outside strings/comments, unterminated strings, functions called but not defined. |
| `tools/build_upgrade_paths.py` | Drafts the PATHS table of `unit_upgrades.nut` from your unit and building files. Read-only. |
| `tools/freevars.py` | Rough free-variable check (Quirrel refuses unknown names at compile time). It catches `format`, `rand`, `min` and `max` used without a `require`. `--strict` accepts only `println`, `getroottable` and `require` as root names. |
| `tools/build_from_table.py` | Generate a module's data table from a human-edited pipe table, validated against the live descr_strat and descr_sm_factions, into a `.template.nut` with a `/*DATA*/` marker. |
| `tools/build_wincond.py` | Build descr_win_conditions.txt for every faction from an override table and the live map (tier defaults, nearby rival capitals, vassal-aware). |
| `tools/strat_move_settlements.py` | Move settlement blocks between factions in descr_strat, delete rebel garrisons, relocate characters. |
| `tools/replace_block.py` | Replace one `; TAG BEGIN` / `; TAG END` block in a text file, so several tools can own separate blocks of campaign_script.txt. |
| `tools/install_stage.py` | Hash-guarded install with backup, receipt, after-copy hash check and one-command rollback; refuses if the game is running or the live file changed since the stage was built. |
| `tools/rollback.bat.template` | One-command rollback for a script-module stage. |

### Reference

| File | What it is |
| --- | --- |
| `M2EX-NOTES.md` | Load model, language pitfalls, saving rules, the API DLVA uses, UI and data-file switches. |
| `CREDITS.md` | Where ideas came from and what is not included. |

## Changes

**14 December 2026**

- **14 Dec 2026, settlement positions and payments:** `culture_mechanics`, `faith_leaders_and_holy_wars` and `faith_yearly_practices` read
  `tileX`/`tileY` (a Settlement has no `x`/`y`, so every distance rule was silently off). Payments are one direct write to `Faction.money`:
  retrying a console payment that shows up late could pay twice. Troops are bought with `Army.createUnit` and the stack is checked.
  A steppe realm demands tribute from one neighbour at a time, and AI realms no longer buy peace from the rebels. Not yet seen in game.
- New: `story_events.nut`, `opening_book.nut`, `succession_guard.nut` (untested in game), `docs/holy-war-traits.txt`.
- `00_panel_kit.nut`: one bar button can hold several screens as pages (the `SHELF` table, untested in game). `story_events.nut`: a spawned general is read from `army.leader`.
- Fixed: `00_panel_kit.nut` asks for the interface scene itself, so panels should also appear when the game starts in the classic UI (not yet seen in game).
- Fixed: `prestige_victories.nut`, `realm_economy_bb_systems.nut`, `formable_nations.nut`, `colonies_and_revolts.nut` and `military_orders_events.nut`
  log what the console answers instead of taking it for success, and read positions from `tileX`/`tileY` (untested in game).
- `technology_spread.nut` now sets one event counter per realm and technique, so building files can gate recruit lines on it (untested in game).
- New: `court_heir_and_council.nut` and `armies_at_home_and_veteran_names.nut` (untested in game).
- New: `realm_ledger.nut` and `02_options.nut`; four world scripts now ask `::dlvaOptionOn` before acting (untested in game).
- New: `faction_revival.nut`, `unit_upgrades.nut`, `unions_by_agreement.nut`, `realm_tidings_and_last_stands.nut`, `tools/build_upgrade_paths.py`
  (all written from scratch, untested in game).
- New: `great_people.nut` (written from scratch, untested in game).
- New: `starting_access.nut`; `succession_guard.nut` can raise a young kinsman as a last resort (both untested in game).
- `succession_guard.nut` puts grown relatives ahead of outsiders, and an outsider it named gives way to a relative who comes of age (untested in game).
- `technology_spread.nut`: finds units through `::units`; a technology outside a faction's sphere no longer locks its
  units; each unit change is read back and only counted if it took (the read-back is not yet seen in game).
- `ai_personalities.nut` and `ai_army_templates.nut`: coasts are read from ports and regions, because
  `Faction.hasSeaAccess` was always false in DLVA. Army templates are weighted by castles and cities, and fleets have their own target.
- `ai_personalities.nut` hands its opening notes to `opening_book.nut` instead of showing a scroll.
- `inventions_charters_envoys.nut`: overseas regions come from a list, not a map coordinate.
- `union_of_krewo.nut`: the faith conversion now runs in the right direction.
- `settlement_lordships.nut`: a picture per title size and people, and arms for named places. Picture names are placeholders.
- `00_panel_kit.nut`: the launcher is a bar in the top-right corner and hides under the game's large scrolls.
- `tools/quirrel_pitfalls.py`: also flags `hasSeaAccess` and one-string `runScriptCommand` calls.
- `formable_nations.nut` and `colonies_and_revolts.nut`: renaming goes through `Faction.displayName` first, and refused script
  commands are noticed (untested in game).
- New: `natural_wonders.nut` (untested in game).
- The faith, culture and military order scripts confirm console commands in the game state before counting them as done, and
  `reformation_and_missions.nut` notices refused script commands. Hinduism and Buddhism were added to the faith and title
  scripts (all untested in game).
- New: `ai_activity_log.nut`, `ai_rebel_push.nut` and `ai_siege_and_invasion_watch.nut` (untested in game; run only in a mock).
- `ai_army_templates.nut` (v5): reads each town's recruitment list once a turn, and from the unit pools where a unit is
  locked, so the engine logs fewer ownership warnings. `ai_personalities.nut` (v7.8): Hinduism and Buddhism count as one
  faith family (both untested in game).
- New: `minimap_zoom_on_load.nut` (untested in game).

## Working rules that kept DLVA installable

- Stage every change outside the game, install with the game closed, back up every file first, verify
  hashes after, keep a one-command rollback.
- When two tools touch the same file, the later one rebuilds on the live file (each stage records the
  hash of the file it was built on and refuses to install over a different one).
- Generated data lives in tables people edit; modules are rebuilt from them, never hand-edited.
- Anything a module changes at runtime that the engine does not save is re-applied on every load.
