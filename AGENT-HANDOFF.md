# DLVA agent coordination record

Shared by Codex and Claude. One writer at a time per area. Newest entry first.
Never rewrite an earlier entry, including the other assistant's. Only Ian
releases a stale claim. Created by Claude on 2026-11-13 because neither
`AGENTS.md` nor `config/dlva-coordination.json` designated a turn record;
`DEVELOPMENT-HANDOFF-20261113.md` remains Codex's stop handoff and is unchanged.

## 2026-12-20T07:35Z - Claude - tools: DLVA launcher takes the TWEX pass presets (PR 47)
Status: released-complete (source only, not run on Windows)
Authority: Ian, project chat 2026-12-20 05:20Z, presets "to replace the preexisting ones, same goes for options presets"; handed over by the coordinator.
Changed: launcher/presets.dat now packs integration/twex-pass-20261220's launcher presets (6 campaign AI, 4 battle AI, 5 options presets) with art-tools/pack_presets.py (make_presets.py removed). Systems.cs: new preset list, an OptionPresets class, the first 1.1 presets' files recognised by hash so none is kept as .dlva_own. MainForm.cs: a presets row on Options, Play's summary names the options preset.
Checks run: Mono build; Linux with a stand-in M2EX: an old 1.1 preset is detected and DLVA's own restores the kept file byte for byte (campaign and battle); a new preset goes in and out; each options preset moves exactly its listed modules.
Not verified: Windows; the game; how the presets play.
Update 07:35Z: Holy wars swapped for the TWEX 0.8.2 retune (entry below); its first build's file is retired in Systems.cs.
Next step for the next agent: Ian sets both AI presets to DLVA's own before installing the TWEX pass.

## 2026-12-20T07:30Z — Claude — TWEX pass: Holy wars retuned, TWEX 0.8.2 baselines (staged)
Status: released-complete (staged only; nothing installed)
Baseline: f6cd0464b735d6391865863f064909e7a1bf7dc6 (snapshots/20261215)   Branch: main   Head: this commit (previous cc8d33e)
Authority: as in the claim entry (Ian, 2026-12-20 05:21Z "tune and refine away"); rerun asked for by the coordinator after TWEX 0.8.2 merged.
Changed: integration/twex-pass-20261220/launcher-presets/cai/holy_war.xml (retuned), sim/twex-0.8.2/ (new), sim/ (holy_war rerun, holy_war_v1 kept), tools/ (presets_build.py HOLY settings, holy_variants.py, faithwars.py, simrun.py picks the TWEX build), README.md, CHANGES.md. Staged data files unchanged.
Checks run: TWEX 0.8.2 check: same counts as 0.8.1 on the staged files; 0 warnings on every campaign AI preset. 72 sims on 0.8.2 default (9 presets, turn-20 checkpoint, 2 holy_war variants), 6 more on 0.8.1 (retuned holy_war).
Not verified: as the entry below.
Open issues: as the entry below. The in-game sheet to use is sim/twex-0.8.2/ingame_comparison.csv.
Next step: as the entry below.
For Codex to record in Forge: nothing new beyond the entry below.

## 2026-12-20T06:20Z — Claude — TWEX pass released (staged, not installed)
Status: released-complete (staged only; nothing installed; data/ and snapshots unchanged)
Baseline: f6cd0464b735d6391865863f064909e7a1bf7dc6 (snapshots/20261215)   Branch: main   Head: this commit (claim was 0040bdf)
Authority: as in the claim entry below (Ian, project chat 2026-12-20 05:20Z, 05:21Z, 05:22Z, 05:24Z).
Changed: integration/twex-pass-20261220/ (new): stage/data/ (14 files: descr_campaign_ai_db_ex.xml, config_ai_battle.xml, descr_formations_ai.txt, export_descr_unit.txt, export_descr_character_traits.txt, 9 text/english files), diffs/, install.py + MANIFEST.json (check / install with backup / rollback), launcher-presets/ (cai 7, bai 5, options 5, FORMAT.md), sim/ (medians for 9 presets + turn-20 checkpoint, in-game comparison sheet), reports/, tools/, README.md, CHANGES.md. Nothing else.
Checks run: TWEX 0.8.1 `check` before/after on the snapshot + scripts: 24 errors / 310 warnings -> 22 / 129 (left: 21 map stand-in, 1 intentional shared dictionary, 92 text keys with two different texts, rest listed in CHANGES.md); AI group 0 warnings; campaign AI survey identical on all 152 labels before/after the dead-entry removal; install.py install + rollback on a copy: byte-identical; 66 campaign sims (TWEX 0.8.1, seeds 1-6, 60 turns, 9 presets + own at 20 turns); TWEX 0.8.1 test suite 620 OK, 20 skipped (Linux).
Not verified: Windows; M2EX; campaign start; battle; end turn; save/reload; the live map (not in the repository; checks and sims used the older root map_regions.tga); battle AI and formations in battle; script options in play; the launcher applying the new presets.
Open issues: 94 text keys are defined twice with different text (reports/check_after.txt, text.key_twice): writing choice for Ian. 29 campaign AI labels (dated asc_* phases) not named by any script in the snapshot. Install order with integration/roq-americas-port-v1: this pass first, then the kit (README.md). The DLVA launcher must have "own" picked for campaign and battle AI before installing, or it puts its old preset back.
Next step: Ian runs `python install.py check` then `install` on the PC, starts a campaign, and fills sim/ingame_comparison.csv at turns 20 and 60. Launcher thread swaps in launcher-presets/ (handed over separately).
For Codex to record in Forge: a work item "TWEX pass 20261220 staged" with this entry as evidence; no validation result (nothing ran in the game).

## 2026-12-20T06:00Z — Claude — TWEX pass: AI, formations, unit prices, trait names, text (staged)
Status: claimed
Baseline: f6cd0464b735d6391865863f064909e7a1bf7dc6   Branch: main (Ian, 2026-12-20 05:21Z: "DLVA work goes to main")   Head: baseline before this claim
Area: new folder integration/twex-pass-20261220/ only (staged copies of data/descr_campaign_ai_db_ex.xml, config_ai_battle.xml, descr_formations_ai.txt, export_descr_unit.txt, export_descr_character_traits.txt and 10 text/english files, built from snapshots/20261215; launcher presets; tools; reports). No existing path changes except this ledger.
Authority: Ian, project chat 2026-12-20 05:20Z "Check both with TWEX. Fix what is broken or might produce an error. Tune Campaign and Battle AI base settings and preset script options for various play modifiers ...", 05:22Z "Run simulations for every faction on every preset you create. Balance units and buildings, ancillaries, traits, etc".

## 2026-12-20 - Claude: DLVA launcher 1.1, parts from AWiTW's launcher 2.0 (PR 47)

- Play lists what differs from DLVA as it comes (systems off, AI presets, settings) with a "Back to DLVA as it comes" button, and shows a failed last start in red.
- Logs and bug report: a note box that goes into the report; the Windows user name and user folder are replaced in every text file before zipping.
- Settings: HDR lighting, Bloom, Anti-aliasing switches (`--video.hdr=0`, `--video.bloom=0`, `--video.antialiasing=0`, all unverified keys).
- The borderless window keeps a system menu so the DLVA icon shows on the taskbar; `art/dlva.ico` now has 16 to 256 px.
- Button text shrinks to fit.
- Tested on Linux under Mono with a stand-in M2EX.exe. Not run on Windows or with the real game.

## 2026-12-20T04:25Z — Claude — tools: DLVA launcher 1.1 (Options, AI presets, credits)
Status: released-complete (source only, not installed, not run on Windows)
Baseline: f6cd0464b735d6391865863f064909e7a1bf7dc6   Branch: claude/dlva-launcher-1.1   Head: this commit
Authority: Ian, 2026-12-20 04:07 Halifax 00:07: "Need to add the rest of the donator credits, all mods used. Need an Options tab with on/of options for features/systems that have switches and a presets tab for CAI/BAI presets"; "yes" to a new pull request.
Changed: launcher/ only: src/Systems.cs (new), MainForm.cs, Program.cs (1.1), presets.zip (new), art-tools/make_presets.py (new), build scripts, README, screenshots.
Checks run: Mono build; Linux with stand-in M2EX and snapshots/20261215 modules and AI files: Options moves modules and their dependants; each preset applied and DLVA's own restored byte for byte.
Not verified: Windows; the game reading switched-off modules or preset files; how the presets play.
Open issues: TWEX 0.7 check reports two errors in data/descr_formations_ai.txt that stop the engine reading later formations (not touched here).
Next step for the next agent: Ian tries DLVA_Launcher_1.1.zip.
For Codex to record in Forge: none (tool outside the mod).

## 2026-12-20T03:25Z — Claude — units: Rise of Quetzal port kit (23 types)
Status: released-complete (kit only; nothing installed, no RoQ files in the repository)
Baseline: b3f5c98f2301d9f1178a577b1a07a47cd7897723   Branch: claude/roq-americas-port   Head: this commit
Authority: Ian, 2026-12-19 17:56Z "Port as 23 types" and 2026-12-20 03:14Z "just do it" (Claude project thread "Bring AWiTW's Americas units into DLVA").
Changed: integration/roq-americas-port-v1/ (new): port-spec.json (23 units, owners, looks, recruit anchors, DLVA's own texts), tools/port_roq.py (survey, stage, check, install with backup, rollback), tools/make_test_fixture.py, README.md. No data/, snapshot or installed file changed.
Checks run: make_test_fixture.py + port_roq.py stage/check/install/rollback against snapshots/20261215 (Linux, Python 3) -> 23 units, 219 recruit lines, 331 new files, all checks pass; rollback byte-identical.
Not verified: real RoQ 1.2.1 files; Windows; the 16 December live RoQ install (not in repo); editor; campaign start; battle; end turn; save/reload; balance against DLVA tiers.
Open issues: RoQ permission not given: private build only. AI army templates not rebuilt. Lenca and Chorotega placements are inferences.
Next step for the next agent: on Ian's PC run survey, then stage to a new folder; install only on Ian's typed yes; rebuild AI army templates; new campaign test.
For Codex to record in Forge: none (offline checks only).
## 2026-12-20T04:00Z — Claude — tools: DLVA launcher (new folder launcher/)
Status: released-complete (source only, not installed, not run on Windows)
Baseline: b3f5c98f2301d9f1178a577b1a07a47cd7897723   Branch: claude/dlva-launcher   Head: this commit
Authority: Ian, 2026-12-20: "Also I want a cool launcher for DLVA", "Should match the design theme of DLVA", "less dark more golden / religious air"; "yes" to a new branch with a draft pull request, main unchanged.
Changed: launcher/ (new): C# 5 / .NET 4.5 WinForms source, embedded gold Religious War art, build_launcher.bat, build.sh, art-tools, README, screenshots. No mod data, script, snapshot or installed file changed. DLVA.bat untouched.
Checks run: Mono mcs build (C# 5); on Linux under Xvfb with a stand-in M2EX.exe and snapshots/20261215 descr_strat.txt: every page draws, facts read (Summer 1180, 2 turns a year, 876 settlements, 159 playable), crash start reported with log tail, normal start, log copies, bug report zip, saves backup.
Not verified: Windows; real M2EX; whether --video.windowed, --video.movies, --video.intro_movies, --game.auto_save and --log.level are taken on the command line; display scaling above 100%.
Next step for the next agent: Ian tries the exe from DLVA_Launcher_1.0.zip; fix what he reports.
For Codex to record in Forge: none (new tool, outside the mod).

## 2026-12-17T22:56Z — Claude — traits: admiral traits (data only)
Status: released-complete (source only, not installed, not launch-tested)
Baseline: 839c9d442abadd4d67cb3cbfa8dedee41d456825   Branch: claude/project-thread-g5hldf   Head: this commit
Changed:
- data/export_descr_character_traits.txt: 6 admiral traits (SeaWolf, Navigator, Corsair, HonourableCaptain, CautiousCommander, StormSurvivor) before TRIGGER DATA; 7 admiral_* triggers at end. Built on the existing Sailor/Landlubber/FamousPirate; NavalCommand, no IsGeneral.
- data/text/export_VnVs.txt: 33 keys at end (UTF-16 LE, CRLF kept).
Checks run: script check on this commit: no duplicate trait or trigger names, every new Affects target exists, all 33 text keys present.
Not verified: tools/verify_current.py not run; not installed to the live mod; campaign start, battle, end turn and save/reload not observed.
Open issues: pre-existing, not from this change: triggers affect Military_Rank_Byzantine and Military_Rank_ME, which have no Trait block. Chivalry on admirals untested. The EDCT header says it is generated from a spreadsheet; this edit went into the txt directly.
Next step for the next agent: merge if Ian approves, then install with backup per project rules and test a naval battle.
For Codex to record in Forge: none

## 2026-12-17T22:55Z — Claude — traits: admiral traits (data only)
Status: claimed
Baseline: 839c9d442abadd4d67cb3cbfa8dedee41d456825   Branch: claude/project-thread-g5hldf   Head: baseline before this claim
Area: six new admiral traits, their triggers and text. Paths: data/export_descr_character_traits.txt (new Trait blocks before TRIGGER DATA, new triggers at end), data/text/export_VnVs.txt (new keys at end). Authority: Ian, 2026-12-17 18:54 Halifax, "Put these in AWiTW and DLVA" (M2EX project thread "Add admiral traits to M2EX").
## 2026-12-20T03:10Z — Claude — scripts: bugaj's General Titles staged for DLVA
Status: released-complete (staged only, not installed)
Baseline: 839c9d442abadd4d67cb3cbfa8dedee41d456825   Branch: claude/general-titles-bugaj   Head: this commit
Authority: Ian, project chat 2026-12-20T02:33Z: "Add it to DLVA".
Changed: integration/general-titles-bugaj-v1/ (new): stage/script/generalTitles (bugaj 0.1.0; title types dearmad_her + idearmad_her, 248 title levels, leader numbering off for all 202 factions, two one-line fixes), stage/script/main.nut (DLVA-gated early require), main.nut.patch, tools/build_tables.py, tools/check_stage.py, README.md with the rule-by-rule conflict check. No snapshot, source or installed file changed.
Checks run: tools/check_stage.py against snapshots/20261215 -> 14/14 PASS (Linux, Python 3).
Not verified: Quirrel compile; ::game.modName() readable at start-up or gameInit; editor; campaign start; title display; transfer; holder death; end turn; save/reload.
Open issues: dlva_title (DLVA lordships) not listed: dlva_titles.nut renames them each turn and strips them on loss. Heraldry titles are one per faction, not one overall. Leader numbering off until starting counts are set.
Next step for the next agent: on Ian's approval, back up <game>/script/main.nut, apply main.nut.patch (or copy the staged file if unchanged since 12-15), copy stage/script/generalTitles to <game>/script/generalTitles, start a new campaign and look for "script: general titles loaded" in system.log.txt.
For Codex to record in Forge: none (staged, offline checks only).

## 2026-12-02T11:17Z — Claude — AI personalities v7 installed
Status: released-complete (launch test pending)
Changed (install, on Ian's typed approval): AI database 6aaa6db8, campaign_script 85998704, descr_strat 4cd5726e (8 waking factions' header lines only, on ports 777e1496), dlva_ai_reigns.nut dadcd3de. Backups: Documents\DLVA\work\ai-personalities-1180-v7-20261202\backup-original.
Source: Ascendance_AI/design-1180-v7 (README, INSTALL-RECEIPT.json).
Next step for the next agent: any later descr_strat (wake, families) must keep or re-apply the 8 header lines: tools/apply_native_ai_types.py --design Ascendance_AI/design-1180-v7/design-wake.json.

## 2026-12-02 02:59Z | Claude (Faction Personalities) | AI v6.2 INSTALLED (AI database + script)

- descr_campaign_ai_db_ex.xml now e104d814... (v4 plus 30 asc_type_<type> labels, built by design-1180-v6/type_labels.py; keep them if regenerating the DB). dlva_ai_reigns.nut now 357b6a2a... (mid-game type switching). Backups: work\ai-personalities-1180-v6-2-20261202\backup-original. Not launch-tested.

## 2026-12-02 02:53Z | Claude (Faction Personalities) | AI v6.1 INSTALLED

- dlva_ai_reigns.nut v6 -> v6.1 (7b9a3c63...): all leader traits/ancillaries from game effects, realm relationships, battle memory, marriage kinship. v6 backup: work\ai-personalities-1180-v6-1-20261202\backup-v6. Not launch-tested.

## 2026-12-02 02:44Z | Claude (Faction Personalities) | AI v6 living personalities INSTALLED

- Replaced <game root>\script\modules\dlva_ai_reigns.nut (v5 -> v6), generated by Ascendance_AI/design-1180-v6/build_v6.py. v5 backup: work\ai-personalities-1180-v6-20261202\backup-v5. Not launch-tested.

## 2026-12-02 02:18Z | Claude (Faction Personalities) | AI v5 reigns INSTALLED

- New file <game root>\script\modules\dlva_ai_reigns.nut (47d4fd63...), generated by Ascendance_AI/design-1180-v5/build_v5.py. Game-wide folder; the module self-gates on a DLVA faction. Undo: delete the file.
- Re-rolls a reign temperament on BecomesFactionLeader; writes personas, betrayal tag, aiTurn biases and calculateLtgd attitudes. Not launch-tested.

## 2026-12-02 02:08Z | Claude (Faction Personalities) | AI personalities v4 INSTALLED

- Ian typed "approve v4". Installed data/descr_campaign_ai_db_ex.xml (5b499684...) and imperial_campaign/campaign_script.txt (2c994010...; adds a generated `; DLVA AI v4 BEGIN/END` block of `set_ai_personality` lines right after `script`).
- Backups: work\ai-personalities-1180-v4-20261202\backup-original. Receipt: Ascendance_AI/design-1180-v4/INSTALL-RECEIPT.json.
- Other threads editing campaign_script.txt: keep the v4 block intact, or re-run build_v4.py on the then-current file.
- Next: v5 (leader-driven personality changes, variety cap) via M2EX scripting.

## 2026-12-02T02:30Z — Claude — AI: behaviour types v3 (superseded) and v4 (staged)
Status: released-partial
Branch: claude/project-thread-bce8ca   Head: 06b087da04d4040d7e4249a84d5cba9209d83c85
Changed: Ascendance_AI/design-1180-v3/ (9 archetypes, superseded, never installed); Ascendance_AI/design-1180-v4/ (30 behaviour types for every family, M2EX set_ai_personality betrayal tags as a generated campaign_script block, build_v4.py, check_types.py, README with M2EX.exe findings).
Checks run: check_types.py 38/38 on source and installed-epoch databases; validate.py PASS; all labels/targets/tagged factions exist in the installed roster (descr_strat 590391 bytes at check time).
Not verified: engine load; M2EX acceptance of set_ai_personality lines; AI behaviour; save/reload; whether the top-level script commands re-run on save load.
Next step for the next agent: on Ian's approval install runtime descr_campaign_ai_db_ex.xml and the campaign_script.txt (rebuild with --runtime-script against the then-current installed file), backing up both.
For Codex to record in Forge: v4 staged, offline checks only.

## 2026-12-01T23:26Z — Claude — AI: 1180 faction personalities v2 installed (release)
Status: released-partial
Branch: claude/project-thread-bce8ca
Changed: on Ian's approval (thread, 2026-12-01T23:22Z), installed runtime descr_campaign_ai_db_ex.xml and descr_strat.txt (faction header pairs only) into the sole Steam install. Backups and hashes are in Ascendance_AI/design-1180-v2/INSTALL-RECEIPT.json; readback matches.
Not verified: launch, campaign start, AI turns, end turn, save/reload.
Next step for the next agent: Ian's launch test; if accepted, promote personalities-v2.json into personalities.json and source, and re-pin the build.py provider.
For Codex to record in Forge: install receipt as above; no runtime validation yet.

## 2026-12-01T23:45Z — Claude — AI: 1180 faction personalities v2 (release, awaiting Ian's install approval)
Status: released-partial
Baseline: 1bce76fa19d85157ad148284a803ee1ee5e90bb1   Branch: claude/project-thread-bce8ca   Head: 2ba486f38dcbc2dd77062d3b03e0f5ca4da196e0
Changed: `Ascendance_AI/design-1180-v2/` (new): design.json (65 live 1180 profiles: native economic/military pair, style, strength, priority, enemy limit, rivals, partners, rationale), update_profiles.py -> personalities-v2.json + profile-changes.json (34 profiles changed), build_v2.py (stages source- and installed-epoch outputs via the unchanged Ascendance_AI/build.py), README.md, STAGED-RECEIPT.json. `tools/apply_native_ai_types.py` (new): rewrites only descr_strat faction header pairs, re-runnable on any epoch. `Ascendance_AI/personalities.json`, build.py and all native source files are unchanged.
Checks run: validate.py on v2 profiles (temp copy) -> PASS 109 profiles / 872 cases; build.py unchanged on baseline reproduces the source AI db and descr_strat byte-for-byte; staged XML parses (113 labels), all target_faction ids exist in the installed roster; installed descr_strat vs staged differs only in faction header lines (65 matched, 61 changed); installed AI db verified as the slave-epoch twin of source; tests/test_ai_* + test_faction_id_consumers + test_runtime_source -> same 16 pre-existing failures as baseline, none new.
Not verified: engine load, faction select, campaign start, AI turn behaviour, battle, end turn, save/reload.
Open issues: installed epoch uses rebel id `slave`, source uses `independents` (pre-existing). Rationale text is from general historical knowledge, not cited research. Era variants still have no runtime switching. Royal-families and regions threads are editing installed descr_strat concurrently: re-run apply_native_ai_types.py on the then-current installed file at install time rather than copying the staged descr_strat.
Next step for the next agent: after Ian approves, back up the two installed files, copy runtime/data/descr_campaign_ai_db_ex.xml and run apply_native_ai_types.py against the current installed descr_strat (game closed), then start a fresh 1180 campaign and watch a few AI turns. If accepted, promote personalities-v2.json to personalities.json and re-pin build.py's standard_1180_v2 provider together with the source db.
For Codex to record in Forge: work item "AI personalities 1180 v2" staged on claude/project-thread-bce8ca, offline checks as above; no runtime validation.

## 2026-12-01T23:20Z — Claude — AI: 1180 faction personalities v2
Status: claimed
Baseline: 1bce76fa19d85157ad148284a803ee1ee5e90bb1   Branch: claude/project-thread-bce8ca   Head: baseline before this claim
Area: campaign AI personalities for the 1180 scenario (Ian's "Faction Personalities" thread, 2026-12-01).
Files claimed: `Ascendance_AI/personalities.json` (1180 base profiles only; era variants untouched), `Ascendance_AI/design-1180-v2/**` (new), `tools/apply_native_ai_types.py` (new), and staged outputs under `Ascendance_AI/design-1180-v2/staged/` (new). This record.
Not claimed: `authoring/current-source36/**` native files (staged copies only until Ian approves), character blocks or ownership in descr_strat, installed build, saves, Forge records.

## 2026-12-01T23:40Z — Claude — install: 1180 royal families (historical only)
Status: released-partial
Baseline: 1bce76fa19d85157ad148284a803ee1ee5e90bb1   Branch: claude/project-thread-1250qc   Head: branch tip
Authority: Ian chose "Install historical only" on 2026-12-01 23:33Z in the project thread.
Changed (installed mod Deus_Lo_Vult_Ascendance_Beta_1180 only): descr_strat.txt b0c98a8b -> d4480052; descr_names.txt fda78e85 -> 6ad74119; text/names.txt 8448a077 -> b712a89f; text/english/names.txt e284caa8 -> 1fefc654. 38 historical factions applied; 27 generic and 4 dormant (kyiv, vladimir, cilicia, khwarezm) skipped.
Rollback: Documents/DLVA/work/royal-families-install-20261201/rollback/ (and rollback-flat/descr_strat.txt); RECEIPT.json and VALIDATION.json beside it. Installed bytes read back and match.
Checks run: validate_output.py on the installed result with map_regions and descr_regions -> 0 problems.
Not verified: game launch, campaign start, family tree display, succession, save/reload.
Open issues: Lithuania (generic, skipped) still stands in Wizna, so that regions hold remains. Other threads must re-read the installed descr_strat (d4480052) before writing it.
Next step for the next agent: native check as Byzantium: family tree visible, Manuel's death passes the crown to Renier, faction survives.
For Codex to record in Forge: systems-1180-byzantine-succession-20261128 -> offline fix installed 2026-12-01, native check pending.

## 2026-12-01T23:45Z — Claude — campaigns: 1180 royal families and notables (release)
Status: released-partial
Baseline: 1bce76fa19d85157ad148284a803ee1ee5e90bb1   Branch: claude/project-thread-1250qc   Head: branch tip (see pull request)
Changed: `campaigns/royal-families-1180/` (new): family data and builder, FAMILIES.json, REVIEW.md, apply tool, validator, tests, README.
Checks run: `test_royal_families.py` -> 6 tests OK. Apply on installed descr_strat sha256 b0c98a8b... (after the personalities header edit) and installed descr_names/names.txt -> 65 factions, validator 0 problems; apply on authoring/current-source36 descr_strat -> 65 factions, validator 0 problems. Linux, Python 3.
Not verified: editor load; compilation; faction select; campaign start; family tree display; succession on death; coming of age; battle; end turn; save/reload. Nothing installed.
Open issues: four factions keep a single adult (bosnia, georgia, antioch, abbasids); 27 factions use generic names (no documented 1180 ruler in this data); several ages are estimates (flagged in REVIEW.md); effective names.txt provider unconfirmed, so both are extended.
Next step for the next agent: after Ian approves, re-run apply_royal_families.py on the then-current installed descr_strat/descr_names/names.txt, back up originals, install with the game closed, then start as Byzantium and confirm Manuel's succession to Renier.
For Codex to record in Forge: systems-1180-byzantine-succession-20261128 -> root cause is the missing family tree in every faction; offline fix staged on claude/project-thread-1250qc, native check pending.

## 2026-12-03T00:37Z — Claude (families) — install: dynasty surnames + historical-name restore + engine tree limits

On Ian's typed "approved". Live descr_strat 0dceb1e6 -> 5ab973a7, plus the new <game>/script/modules/dlva_family_names.nut (e75a3fec). Dead ancestors now carry the ruling dynasty surname, and the module writes 76 historical surnames back once, at the start of a new campaign. Also fixed: ages capped at 90, at most 4 children per relative line, no minor wives (this includes the Byzantine thread's Anna fix), and the Serbia order. Source: campaigns/royal-families-1180/family_patch.py, make_family_names_nut.py, project files royal-families-1180/dynasty-names-20261203/ (with rollback). Not launch-tested.

## 2026-12-02T13:08Z — Claude (families, installed by the Novgorod thread) — family-tree fix + distinct general names

Live descr_strat is now 68937d83 (built on e022a9f4), installed together with campaign_script 598e1dad. It gives 15 placeholder generals new names, so none shares a ruler's name (dedupe_generals.py). It also reorders the relative lines to how the engine reads them (family_order.py): bottom-up, children eldest first, and dead ages counted from birth. The engine renames an attached child to his father's surname. Staged at royal-families-1180/distinct-names-20261202/ (see its README). Not yet checked with a native load.

## 2026-12-02T11:17Z — Claude — install: five woken 1180 factions (families)

On Ian's typed "approved" (11:09Z). Installed `campaigns/royal-families-1180` wake-five, new-with-notables variant: Makuria, Cumans, Hejaz, Persians (Eldiguzid atabegs) and Berbers (Banu Ghaniya) get leaders and families, `dead_until_resurrected` is removed, and Antioch (Renaud Masoir) and Georgia (Gamrekeli Toreli) get second adults. The strat is built on regions wake lands 90e525ad (ports 777e1496), with the regions `wake_garrisons.py` units and the AI v7 faction header lines from the live 4cd5726e.
- Before: descr_strat 4cd5726e, descr_names 01e3a42a, text/names.txt 66c9df29, text/english/names.txt 958234a3. Rollback: project files `royal-families-1180/wake-install-20261202/rollback/`.
- After (verified on the PC): descr_strat 215dc166, descr_names 45677b76, text/names.txt 4f0fe162, text/english/names.txt 828d3197.
- Checks: validator 0, character-order 0, 1955 strat units checked against the live wake EDU 12cd9197 with 0 ownership problems. Not launch-tested.

## 2026-12-02T03:45Z — Claude — install: 1180 family audit corrections

Ian's historical audit (F01-F63) applied in `campaigns/royal-families-1180/build_families.py`; response and disagreements in `AUDIT-RESPONSE-20261202.md`. Installed on Ian's typed approval (03:33Z), on top of the crash fix (descr_strat 321c59b5), with `apply_royal_families.py --refresh` (rewrites family lines; on-map changes are 4 ages and 3 boys turned back into generals: Navarre's Sancho VII and Fernando, Bohemia's Ottokar, per Ian's "accurate dates"). Validator 0 problems, character-before-family-lines order checked (now part of validate_output.py). Live hashes: descr_strat 47c12743, descr_names 01e3a42a, text/names.txt 66c9df29, text/english/names.txt 958234a3. Rollback: Documents\DLVA\work\royal-families-audit-20261202\rollback\. Not launch-tested.

## 2026-12-02T01:10Z — Claude — install: dormant four royal families

Kyiv (Sviatoslav III), Vladimir-Suzdal (Vsevolod III), Armenian Cilicia (Roupen III) and Khwarezm (Tekish) installed on Ian's typed approval, in one pass run by the regions thread: city transfer, then apply_royal_families.py --only kyiv vladimir cilicia khwarezm, then validate_output.py (0 problems). Live hashes: descr_strat f88b2d08, descr_names 0e504284, text/names.txt 1c35770a, text/english/names.txt 5d70d8cc. Backup: work/claude-regions-20261201/four/backup-20261201-210931. All 42 historical families are now installed; the 27 generic families are not, per Ian. Not launch-tested: the first native check is Byzantium succession from Manuel to Renier.

## 2026-12-01T23:15Z — Claude — campaigns: 1180 royal families and notables
Status: claimed
Baseline: 1bce76fa19d85157ad148284a803ee1ee5e90bb1   Branch: claude/project-thread-1250qc
Area: royal families, heirs and notables for the 1180 imperial campaign, including the Byzantine succession item.
Files claimed: `campaigns/royal-families-1180/**` (new) and this record. Installed descr_strat/descr_names/names.txt are changed only through the tool's output, after Ian approves.
Not claimed: settlements and ownership (regions thread), units (rosters thread), faction headers (personalities thread).

## 2026-11-13T11:20Z — Claude — independent review: source synchronization branch and overnight native evidence (release)
Status: released-complete
Baseline: 7b02538bc09df8cfa0f101d2ae77b183cbf6a31f   Branch: claude/review-source-sync-20261113   Head: branch tip (hash in Ian's relayed summary)
Changed: `reports/claude-review-20261113/REVIEW.md` and `VERIFY-CURRENT-LINUX-RERUN.json` (new); this record. Nothing reviewed was edited.
Checks run: on 7b02538, Linux/Python 3.13.18, LFS source assets pulled: `tools/verify_current.py --root .` -> PASS 26/26; `tests.test_current_feature_source` + `tests.test_feature_beta_recipe` -> 25 collected, 13 pass, 12 skipped (private fixtures); description tests -> 25 pass.
Checks run: read result JSON and three engine logs under `DLVA\tests\native-20261113-installed650-01` (hashes in REVIEW.md): end turn, save and reload are visible in the engine log for England and Byzantium.
Not verified: Windows runs; ZIP transfer, sparse replay, asset join and 19,064 projection (inputs outside the repository; remain reported by Codex); screenshots, saves, five other native logs; anything about the runtime assembled from 7b02538.
Open issues: S1 test-count mismatch in VALIDATION.json; S2 validation report carries historical source_commit ede2166; S3 branch unpublished to main while a runtime names it; N1 native pass covers a 25-faction campaign, not the 65-playable design; N2 one turn only; N3 movement/battle/fog not run; N5 trait-trigger, campaign_db and symbol .cas warnings unowned.
Next step for the next agent: Integration & Release decides on S1-S3 before publishing; Systems/Assets owners triage N4-N5; the native operator reconciles click mapping before movement, then runs the four-turn matrix on a nominated candidate.
For Codex to record in Forge: validation "source verifier 26/26 on 7b02538" reported by Claude (Linux, offline); note on "Qualify the deployed DLVA development build": pass scope is 25 factions, one turn.

## 2026-11-13T11:19Z — Claude — independent review: source synchronization branch and overnight native evidence
Status: claimed
Baseline: 7b02538bc09df8cfa0f101d2ae77b183cbf6a31f (tip of `codex/source-synchronization-20261113`; published main is cde69128bc8901c61a4f41e60672cd47dbb0aed2)   Branch: claude/review-source-sync-20261113
Authority: Ian, 2026-11-13 07:16 Halifax: "Find what tasks are suited to you and handle them."
Area: read-only review. Files claimed: `reports/claude-review-20261113/**` (new) and this record only.
Not claimed: every path Codex changed or holds, native `data/`, installed builds, the isolated test clone, saves, Forge records. Nothing reviewed is edited.

## 2026-11-13T00:45Z — Claude — campaigns: 65 playable-faction descriptions, version 3 (third person) (release)
Status: released-partial
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: claude/playable-descriptions-1180   Head: branch tip (hash in pull request #24 and Ian's relayed summary)
Changed: `campaigns/research/1180-playable-descriptions-20261113/EDITS-V3.json` (new): version 2 edits with the voice section replaced by 71 third-person edits across 41 descriptions.
Changed: `.../v3/` (new, 4 files): DESCRIPTIONS-V3.json (current), reading copy, v1-to-v3 changes, validation.
Changed: `.../tools/build_v3.py`, `.../tools/test_build_v3.py` (new); packet README (version 3 current, version 2 marked superseded).
Unchanged: `inputs/`, version 1 outputs, `v2/` (tests rehash them). Version 2 addressed the player and is superseded by Ian's revised ruling; do not bind it.
Checks run: `tools/build_v3.py` twice into new directories -> PASS, 65 descriptions, 0 problems, identical outputs. `tools/test_build_v3.py`, `tools/test_build_v2.py`, `tools/test_assemble_descriptions.py` -> all OK. Linux, Python 3.13, branch tip.
Not verified: Windows run; editor load; compilation; faction select; campaign start; battle; end turn; save/reload; in-game display. The 12 older descriptions' sources were not reopened; their claim tables are reviewer-authored. The third-person check is a word list, not a grammar parse.
Open issues: unchanged from the version 2 release below (destination keys null; SPAIN/RUSSIA/TIMURIDS key mismatch; Novgorod and Mosul June 1180 ruler changes; Siena amendment on a tertiary source; accented display labels left to Factions). The version 2 release entry below is timestamped 00:45Z but was written a few minutes earlier.
Next step for the next agent: when the Factions identifier map is final, bind `v3/DESCRIPTIONS-V3.json` bodies to destination keys and write the UTF-16LE component (literal backslash-n paragraph marks, CRLF) against the selected successor of `campaign_descriptions.txt`; then a native display check on that exact candidate.
For Codex to record in Forge: work item "65 playable descriptions 1180" -> version 3 third-person text complete under Ian's rulings, binding blocked on Factions migration; validation "description v3 structural check" reported by Claude as PASS, offline only, evidence `v3/VALIDATION-V3.json`.

## 2026-11-13T00:44Z — Claude — campaigns: 65 playable-faction descriptions, version 3 (third person)
Status: claimed
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: claude/playable-descriptions-1180   Head: d3d1eeada499d1ceae7ce5acd7853d120a80f63e before this claim
Area: Ian reversed the voice ruling on 2026-11-12 20:43 Halifax: the player plays as the nation, so every description is third person. Other four rulings stand.
Files claimed: `campaigns/research/1180-playable-descriptions-20261113/v3/**` (new), `EDITS-V3.json`, `tools/build_v3.py`, `tools/test_build_v3.py`, the packet README and this record. `inputs/`, version 1 and version 2 stay unchanged; version 2 becomes superseded.
Not claimed: native `data/`, identifiers, display names, localization keys, installed builds, saves.

## 2026-11-13T00:45Z — Claude — campaigns: 65 playable-faction descriptions, version 2 edits (release)
Status: released-partial
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: claude/playable-descriptions-1180   Head: branch tip (hash in pull request #24 and Ian's relayed summary)
Changed: `campaigns/research/1180-playable-descriptions-20261113/EDITS-V2.json` (new): the exact edits for Ian's five rulings.
Changed: `.../v2/` (new, 4 files): DESCRIPTIONS-V2.json, reading copy, v1-to-v2 changes, validation.
Changed: `.../tools/build_v2.py`, `.../tools/test_build_v2.py` (new); packet README (version 2 section replaces the decisions list).
Unchanged: `inputs/` and all version 1 outputs (a test rehashes them).
Checks run: `tools/build_v2.py` twice into new directories -> PASS, 65 descriptions, 0 problems, identical outputs. `tools/test_build_v2.py` -> 8 tests OK. `tools/test_assemble_descriptions.py` -> 7 tests OK. Linux, Python 3.13, branch tip.
Not verified: Windows run; editor load; compilation; faction select; campaign start; battle; end turn; save/reload; in-game display. The 12 older descriptions' sources could not be reopened (session network allowlist); their claim tables are reviewer-authored.
Open issues: destination localization keys still null for all 65; SPAIN/RUSSIA/TIMURIDS key mismatch; Novgorod and Mosul June 1180 ruler changes; AM-02 (Siena coinage) still rests on a tertiary source; display labels with accents left to Factions.
Next step for the next agent: when the Factions identifier map is final, bind `v2/DESCRIPTIONS-V2.json` bodies to destination keys and write the UTF-16LE component (literal backslash-n paragraph marks, CRLF) against the selected successor of `campaign_descriptions.txt`; then native display check on that exact candidate.
For Codex to record in Forge: work item "65 playable descriptions 1180" -> version 2 text complete under Ian's rulings, binding blocked on Factions migration; validation "description v2 structural check" reported by Claude as PASS, offline only, evidence `v2/VALIDATION-V2.json`.

## 2026-11-13 — Claude — campaigns: 65 playable-faction descriptions, version 2 edits
Status: claimed
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: claude/playable-descriptions-1180   Head: 59eea7d7f3be25baeeb57183edab8f0f9ce8ad66 before this claim
Area: apply Ian's five rulings of 2026-11-12 (accept amendments AM-01..03; address the player; British spelling; 1180 references and claim tables for the 12 older descriptions; romanise special characters) as a new version.
Files claimed: `campaigns/research/1180-playable-descriptions-20261113/v2/**` (new), `tools/build_v2.py`, `tools/test_build_v2.py`, `EDITS-V2.json`, the packet README and this record. `inputs/` and the version 1 outputs stay unchanged.
Not claimed: native `data/`, identifiers, display names, localization keys, installed builds, saves.

## 2026-11-13 — Claude — campaigns: 65 playable-faction descriptions, summer 1180 (release)
Status: released-partial
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: claude/playable-descriptions-1180   Head: branch tip (hash in the pull request and Ian's relayed summary)
Changed: `campaigns/research/1180-playable-descriptions-20261113/` (new, 24 files): assembled 65-row set, evidence review, three proposed amendments, key-binding review, inactive 24-key preview, assembly tool and tests, Codex's 15 draft inputs copied unchanged.
Changed: `AGENT-HANDOFF.md` (new coordination record; this entry and the claim below).
Checks run: `tools/assemble_descriptions.py` twice into new directories -> PASS, 65 descriptions, 0 problems, byte-identical outputs; existing output directory refused (exit 1). `tools/test_assemble_descriptions.py` -> 7 tests OK. Linux, Python 3.13, on the branch tip.
Checks run: 16 draft files rehashed against `handoffs/2026-11-13-development-stop/LOCAL-PARTIAL-SNAPSHOT-INVENTORY.json` -> all match. 242 stop-handoff files rehashed against `PUBLICATION-MANIFEST.json` -> all match.
Not verified: Windows run; editor load; compilation; faction select; campaign start; battle; end turn; save/reload; in-game display of any description or character. Cited sources were not reopened by the reviewer.
Open issues: destination localization keys null for all 65 (Factions migration owns them); SPAIN/RUSSIA/TIMURIDS keys name different polities from their text; Novgorod and Mosul ruler changes inside June 1180; mixed voice and spelling across groups; 12 existing descriptions lack claim tables; ě and ř fall outside Windows-1252.
Next step for the next agent: after Ian rules on `PROPOSED-AMENDMENTS.json` and the voice/spelling questions, apply the accepted edits as a new versioned set (do not edit `inputs/`), then bind keys only from the finished Factions identifier map and write the UTF-16LE native component against the selected successor of `campaign_descriptions.txt` (preimage sha256 00ff104717d1822094a7fe71e5466b804f3056eddd79600f0201ec53f6a05a95 was the capture reviewed here).
For Codex to record in Forge: work item "65 playable descriptions 1180" -> assembled and reviewed, binding blocked on Factions migration; validation record "description assembly mechanical check" PASS on this branch (offline only, evidence `MECHANICAL-VALIDATION.json`).

## 2026-11-13 — Claude — campaigns: 65 playable-faction descriptions, summer 1180
Status: claimed
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: claude/playable-descriptions-1180   Head: (this commit)
Area: assembly, evidence review and localization-key binding review for the
65 playable descriptions (resume item 3, second half, of the stop handoff).
Files claimed: `campaigns/research/1180-playable-descriptions-20261113/**` (new) and this record.
Not claimed: any native `data/` file, `profiles/**`, `handoffs/**`, faction
identifiers or display names (Factions migration), installed builds, saves.
Input: Codex's unsealed local drafts at
`C:\Users\ian_c\Documents\Codex\2026-11-01\task-3\playable-descriptions-1180-28`,
read only; all 16 files matched the hashes in
`handoffs/2026-11-13-development-stop/LOCAL-PARTIAL-SNAPSHOT-INVENTORY.json`.
Started at Ian's instruction in the Claude session of 2026-11-12 (Halifax time).


## 2026-11-13T01:48:28Z — Codex — Integration & Release cloud intake
Status: released-partial
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: codex/integration-release-pr24-20261113   Head: review commit containing this append (resolve with git log)
Authority: Ian reassigned submitted Claude PR24 review/integration to this lane; prior Claude-exclusive hold superseded for that submission only. Other inactive claims are not released.
Preserved: supplied59eea7d7f3be25baeeb57183edab8f0f9ce8ad66 is an ancestor of live submitted d474c699e4f8f4c64f60050328a33aa70de126f1; original research files unchanged.
Changed: reports/integration-release-pr24-20261113/INTAKE.json and HANDOFF.md (new); this record append only. External owned intake workspace /workspace/integration-release-cloud-intake-20261113-01/**. No feature canonical path admitted.
Checks run: published242/236hashes, BASIC/Henry replay and inverse PASS;22London tests/6clean-pin preflight gates PASS at cde. Broader verifier FAIL24/26, stale manifests preserved. PR2425tests PASS0skips on Python3.12.14; three versions replay twice exactly;65bindings remain null.
Transfer: original Library ZIP23691920bytes SHA2561f05a50f5d2b49941850e5b9846c8e85ecee804efff6e7a2a2e02c6f51308081 and seal89861bytes SHA25699eb6cfaf0af17bf02ef3c7d3f5739f58916e59b1de0cb721bf32bc7b96547ca verified locally; all449members and fresh extraction exact;415original inventory entries exact. Source-side ARCHIVE-VERIFICATION.json not received.
Not verified: feature code/tests not run in cloud; original25Windows tests remain reported. Foundation/BASE43 full trees and seven external reference bodies absent at selected providers; full19064tree remains projection. Historical review qualified/partial; key binding blocked on final Factions contract; native tests deferred/unrun.
Open issues: eight feature path claims unresolved; no source admission, push, merge, release or native/installed change. Latest failed Systems current-context cleanup and unsealed Serbian increment excluded.
Next step: reconcile shared claims, inspect exact transferred authored code/fixtures, obtain missing pinned input bodies and replay only in fresh owned destinations; continue PR24 separately without guessing keys.
For Codex to record in Forge: integration-release-cloud-intake-20261113 -> bounded transfer and source intake complete; canonical admission and final binding blocked.


## 2026-11-13T02:04:20Z — Codex — source synchronization and exact feature claims
Status: claimed
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: codex/integration-release-pr24-20261113
Authority: Ian assigned Integration & Release as sole canonical publisher and authorized completed safe source publication; native work is now allowed only through one coordinated MSI operator. No other inactive claim is released.
Exact feature paths: docs/CURRENT-FEATURE-SOURCE.md, docs/FEATURE-BETA-RECIPE.md, reports/feature-current-source-20261112/ACTOR-CONSUMER-REVIEW.json, reports/feature-current-source-20261112/RELEASE-BOUNDARIES.json, tests/test_current_feature_source.py, tests/test_feature_beta_recipe.py, tools/compose_current_feature_source.py, tools/compose_feature_beta_recipe.py.
Metadata scope: README.md; CURRENT-SOURCE-BASELINE.json; config/dlva-coordination.json (ledger designation); config/development-lanes-20261113.json; PACKAGE-CONTENTS.json; reports/current-build-validation.json; reports/source-synchronization-20261113/**. manifest-standalone.json requires no change and is preserved.
Admission: original eight authored source files and PR24 research only, inactive. Cloud feature checks: 13 portable tests pass, one private-fixture test skipped; all31 materialized bodies inverse/replay exactly; all348 assets and disjoint126+222 provenance join; 19064 projection matches transferred oracle. Actual original absences, seven retained bodies/full foundations and native behavior remain unverified.
Held: all unsealed/failed increments and final faction binding; no null key filled. Other five lanes provide verified handoffs before dependent admission.
Next: current-source inventory refresh retains prior failed receipts; verify accepted subset, publish through reviewed branch/PR, then coordinator copies exact published commit to a new MSI source checkout without touching originals or installed bytes.


## 2026-11-13T02:12:45Z — Codex — accepted source subset / publication candidate
Status: released-partial
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Publication branch: codex/source-synchronization-20261113
Completed: PR24 original research ancestry through d474c699e4f8f4c64f60050328a33aa70de126f1 accepted inactive; original prose unchanged and all65destination keys null. Eight claimed feature authored files accepted byte-exact as inactive tools/tests/contracts. Shared functional/path ledger designated; no other lane claim released.
Checks: current source26/26 PASS after explicit inventory refresh with original24/26failure preserved. Feature14tests:13PASS/1private-fixture skip; original upstream11fixture tests not rerun. Independent31body inverse/forward and348asset126+222join PASS;38target oracle/projection metadata exact. PR24original25tests/replay proof remains bound to unchanged bytes. Native/data/profile/historical manifest diff is empty.
Pending:37exact original fixture paths (34unique objects/175758426bytes); full foundation/retained-body replay and Windows-path relocation interface; final Factions key map; verified owner handoffs for dependent increments. Failed Systems cleanup and unsealed work remain excluded.
Publication: candidate only until GitHub confirms. Private local intake history is retained on its separate local branch; publication ancestry preserves the original submitted PR head without publishing private Library identity records. Coordinator acceptance receipt must state the actual published commit/tree after verification.
Native: testing is authorized only through one coordinated MSI operator on a nominated verified separate build, with idle/backup/new-save gates. No native candidate is nominated here and no installed byte changed.
Next: publish the verified safe source subset through reviewed GitHub branch/PR, verify remote main/tree, then synchronize exactly that commit into a new MSI source checkout. Continue remaining fixtures/owner inputs without overwriting originals.


## 2026-11-13 — Integration & Release — canonical source36 synchronization preparation
Status: isolated local review candidate; publication held.
Scope: accepted source36 authoring bodies, truthful current manifests/README/tests, and exact historical-input relocation.
Current source: CURRENT-SOURCE-BASELINE.json. The evidence reference7b is not called this checkout HEAD.
Other five lanes are stopped; unique branches and all earlier claims remain preserved. No later proposal is selected.
No MSI, runtime, installed, save, cache, cleanup or publication operation is part of this candidate.


## 2026-11-13T19:14:09Z — Codex — additive current-authority reconciliation
Status: isolated local note-only review successor; publication held.
Baseline: d4407c11da1b1df7d399f0ff64d264803c1cbb4a   Branch: codex/source-authority-note-20261113-40
Authority: Ian's later resume, June 14 historical reference and flexible lower-tier commander directions are recorded in docs/CURRENT-AUTHORITY-20261113.md, linked from README.md.
Changed: that note, its README link, this additive entry and the two declared source/export inventories only.
Preserved: every preceding byte of this ledger, dated stop/historical records, all native/profile data, opening-reference metadata, source36 selection and excluded source38/held proposals. Other five lanes remain stopped; no claim is released.
Checks: resolve this commit's private review handoff for exact source/export, discoverability and unchanged-body results. Prior reviews retain their original heads and do not certify this successor automatically.
Not authorized here: push, PR, merge, MSI/source replacement, installation, cleanup or native test. Publication requires specific new approval after independent review.
Next: independently verify the exact successor commit, diff and sealed handoff; do not infer actor removal, appointments, engine date implementation or runtime readiness from policy.
For Codex to record in Forge: note-only authority reconciliation; no Forge record was changed by this local proposal.

## 2026-11-13T21:31Z — Claude — source36: registry importer fix, France description, six dormant-faction descriptions
Status: claimed
Baseline: 4b5f95f705064a3b85a27a4c1a52e9ce2f2b3b3e (main)   Branch: claude/source36-fixes-20261113
Authority: Ian, 2026-11-13 17:28 Halifax ("both"), after Claude reported the unresolved PR #25 importer finding, the unrecorded France wording and six legacy 1180-unsuitable descriptions in source36.
Files claimed: `tools/import_registry.py`, `tests/test_registry_import.py`; `authoring/current-source36/data/text/campaign_descriptions.txt` and `.../text/english/campaign_descriptions.txt` (keys FRANCE, MEXICA, TEUTONIC_ORDER, MONGOLS, HEJAZ, KYIV, CILICIA only; every other byte preserved); the hash pins for those two files in CURRENT-BUILD.json, CURRENT-SOURCE-BASELINE.json, repository-manifest.json, manifest-standalone.json, PACKAGE-CONTENTS.json and `reports/source36-sync/**` only where the verifier requires them; new `campaigns/research/1180-dormant-descriptions-20261113/**`; this record.
Not claimed: any other source36 file, faction identifiers, selection lists, scene, runtime, installed builds, saves, Forge.
Note: appended at the end of this file to follow the order Codex now uses.

## 2026-11-13T21:36Z — Claude — source36: registry importer fix, France description, six dormant-faction descriptions (release)
Status: released-complete
Baseline: 4b5f95f705064a3b85a27a4c1a52e9ce2f2b3b3e (main)   Branch: claude/source36-fixes-20261113   Head: branch tip (hash in the pull request and Ian's relayed summary)
Changed: `tools/import_registry.py` resolves `active_native_authoring_root` + `active_authoring_data` (legacy `native_data` and V8 kept; unsafe root refused; retained root `data/` also guarded); `tests/test_registry_import.py` +4 tests. Fixes the open PR #25 review finding (KeyError 'native_data').
Changed: both source36 `campaign_descriptions.txt` files, keys FRANCE (rebound to PR24 v3), MEXICA, TEUTONIC_ORDER, MONGOLS, HEJAZ, KYIV, CILICIA only, via `tools/render_campaign_description_bodies.py` (all other bytes preserved; files identical); sha256 b287f546… -> fe5b3075…, 172226 -> 170626 bytes.
Changed: pins for those files and this record in the four metadata files, AUTHORING-INPUTS.json, PACKAGE-CONTENTS.json, RUNTIME-TARGET-PROVIDER-MAP.json and SOURCE-ASSET-ROLES.json; new `campaigns/research/1180-dormant-descriptions-20261113/` (BINDINGS.json with sources and uncertainties, README.md), inventoried (1216 -> 1218).
Checks run (Linux, Python 3.13.18, LFS source assets pulled): `tools/verify_current.py --root .` -> PASS_SELECTED_AUTHORING_SOURCE_ONLY, owner gate SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD; `tools/run_current_source_tests.py --root .` -> all six cohorts exit 0 (one pre-existing skip); `tests.test_registry_import` 15 OK; PR24 description tests 32 OK; `export_current_authoring_source.py` -> PASS, 1220 files. `tests.test_faction_id_consumers`: the same 16 failures/errors as on main before this change, none new.
Not verified: Windows; compiled strings.bin; in-game display; any native test. Description sources read as search excerpts only.
Open issues: the six rewritten factions are nonplayable and dormant in 1180, so their text is not currently shown; `tests.test_faction_id_consumers` has 16 pre-existing failures on main (not caused here, not investigated); 41 playable descriptions still lack destination keys.
Next step for the next agent: Integration & Release reviews and merges or rejects; if merged, rerun the Windows cohort on the MSI receiver.
For Codex to record in Forge: "PR #25 importer finding" fixed on this branch; "65 descriptions" France rebound to v3 in source36; six dormant-faction descriptions replaced (offline only).

## 2026-11-14 UTC - Codex - detached joined source61
Released for independent source-only review. Main5f8056a7 baseline, two-city ownership plus explicit owner_context60 current dispatch/manifests. Old strict Prague controls and importer/descriptions preserved. No active-source/runtime/native/publication action; external source61 receipt records exact tests and full file-map binding.

## 2026-11-14 — Codex — public owner-proof review candidate
Status: released-complete for detached source-only review; BETA_HELD
Baseline: 5f8056a797512476a7f3072f6a153f4356fb8b42
Branch: codex/source61-public-proof-20261114-63
Changed: exact Tunis622/Kairouan620 owner semantics plus public, repository-relative proof generation and its explicit consumer/manifests/tests. Original strict Prague contracts/evidence, importer and both campaign-description bodies remain unchanged. No private envelope, local-input locator, producer logs, unpublished field parser or donor payload is included in this delta.
Checks: run the documented current verifier/cohorts and public-proof regeneration on this exact reviewed head; external receipts retain actual outcomes.
Not verified: Windows, native startup, runtime assembly, engine behavior and saves. No publication or source admission follows from source tests.
Next: independently review exact diff/provenance and regenerated output; obtain specific publication approval before any remote mutation.
