# Credits and origins

Written for Deus Lo Vult: Ascendance by T!DEMARCH Studios with Claude (Anthropic) and ChatGPT/Codex
(OpenAI), November-December 2026. The DLVA code is under the MIT licence (see
`LICENSE`): reuse and adapt it, and keep the copyright and licence notice with your copies. "A T!DEMARCH Studios Revival Project, no
personal credit owed or desired."

## Built on

- **M2EX** and its stock scripts (`script/main.nut`, `ui/main.nut`, `ui/tools.nut`, the daRg HUD). Not
  included here; the templates assume them.
- **Deus Lo Vult** and **Deus Lo Vult: Bulgarian Brigade** (DLV / DLV:BB): DLVA revives DLV.
  `realm_economy_bb_systems.nut` rebuilds BB's campaign systems (economy, state points, war rules) as an M2EX module;
  the code is DLVA's, the design follows BB's systems. Counter names it switches (`tokus_*`,
  `gov_level_*`, `mil_level_*`) are DLV/BB's EDB names.
- **Europa Barbarorum II** (the EBII team): ideas only for `generals_and_climate` (region-label traits),
  `provincial_great_offices` (provincial offices) and `settlement_rule_types` (government buildings). No EBII code, text,
  art or data was copied.
- **BCBuff 3.0** for Broken Crescent: the ideas, dates and prices behind `story_events`. The text and code were
  written for DLVA; no BCBuff script, text or art is included.
- **Stainless Steel**: the idea that famous people join a court, behind `great_people`. The people, text, rules and
  code are DLVA's own; nothing was copied.
- **A World in Total War**: its paintings of natural wonders prompted `natural_wonders`. The code and text are DLVA's
  own; the paintings belong to that mod and are not included. Its per-turn AI timing also gave the idea for the timing in
  `ai_activity_log`; no code was reused.
- **Divide and Conquer** (EUR): ideas only, behind `ai_rebel_push`, `ai_siege_and_invasion_watch` and the AI activity
  log. No code, text or names were copied.
- **Medieval II: Kingdoms** (Teutonic campaign): the timed-offer pattern behind `union_of_krewo`.
- **Crusader Kings III** and **Europa Universalis V**: read-only references for 1180 history, cultures,
  traditions and regions used in DLVA's data (not included in these templates).
- `local_unit_names.nut` follows the pattern of M2EX's shipped `modules/recruit_order.nut`.
- `siege_reserves_pilot.nut` and `community_homeland_goals.nut` were written by Codex for DLVA.

## Not included

- M2EX's own stock modules and UI files, and the general modules installed alongside DLVA
  (`raze_settlement.nut`, `recruit_order.nut`, `avoid_growth.nut`): they are not DLVA's work.
- **Labels Redone** (`ui/labels_redone/labels.nut`): third-party; DLVA only tuned its settings block
  (label zoom thresholds and a brightness cap for pale faction colours).
- DLV's restored court events in campaign_script.txt (DLV's content); the generic yes/no pattern in
  `campaign_script_patterns.txt` is written from scratch.
- All art, music, unit models and text from DLV, DLV:BB, EBII, Tsardoms, Bellum Crucis, A World in Total War, Divide and Conquer or any other mod.
- DLVA's full data (faction tables, AI profiles, region lists), which is mod-specific.
