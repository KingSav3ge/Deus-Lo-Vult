# Independent review: source-sync branch and overnight native evidence

Reviewer: Claude. Date: 2026-11-13. Read-only: nothing reviewed was edited.
Requested by Ian ("find what tasks are suited to you and handle them").

## Part 1. `codex/source-synchronization-20261113` at `7b02538bc09df8cfa0f101d2ae77b183cbf6a31f`

Verdict: **no blocking finding.** The branch does what its handoff says.

Checked on Linux, Python 3.13.18, in a separate worktree with Git LFS source
assets pulled (`--exclude="downloads/**,**/*.zip"`, 152 objects):

| Check | Result |
| --- | --- |
| Ancestry | One Codex commit on top of PR #24 head `d474c69`; merge base with main is `cde6912`. |
| Description packet | 0 files under `campaigns/research/` differ from `d474c69`. |
| Coordination record | 36 lines added, 0 removed; no earlier entry rewritten. |
| Native and build identity | 0 differences from main in `data/`, `profiles/`, `runtime-overlay/`, `CURRENT-BUILD.json`, `manifest-standalone.json`. |
| Eight admitted feature files | All 8 SHA-256 values appear in `FEATURE-SOURCE-ADMISSION.json`. |
| `tools/verify_current.py --root .` | **PASS, 26 of 26**, same check names as the committed report. Output: `VERIFY-CURRENT-LINUX-RERUN.json`. |
| Feature tests | 25 collected: 13 pass, 12 skipped (11 "Explicit private fixture plan missing", 1 "Separately pinned private source input plan is unavailable"). |
| Description tests | 25 pass, 0 skipped. |
| Unintended content | No LFS pointer among changed files; no credential-like strings. |
| New tools | No subprocess, network or delete calls. Two `exec(compile(...))` loaders read a module only after a SHA-256 pin check. |

Findings, none blocking:

- **S1 (reporting).** `VALIDATION.json` gives the feature tests as "run 14,
  passed 13, skipped 1". The two test modules collect 25 and skip 12. The
  handoff text does say the 11 upstream fixture tests were not rerun, so the
  substance agrees; the JSON counts do not match what a runner prints.
- **S2 (identity).** The fresh PASS report `reports/current-build-validation.json`
  carries `source_commit ede21662…`, `edition 2026.11.01.1`, `branch main`.
  Those come from `CURRENT-BUILD.json`'s retained historical identity. A reader
  could take the 26/26 as a statement about `ede2166`. The baseline document
  explains the retention; the report itself does not.
- **S3 (publication).** The branch has no pull request and main is unchanged
  nine hours after "publication candidate". The runtime assembled this morning
  (`work/cloud-runtime-20261113-01`) names `source_commit 7b02538`, a commit
  that is not on main. That is traceable, but it is not yet "published source".
- **S4 (ledger order).** The record's header says newest entry first; Codex's
  three entries are appended at the bottom. Its 01:48Z entry names branch
  `codex/integration-release-pr24-20261113`, which does not exist on GitHub.
- **S5 (privacy, low).** Two new files contain the Windows user path
  `C:\\Users\\ian_c\\…`. The repository is private.
- **S6 (not rechecked).** The 449-member ZIP transfer, the 31-body inverse
  replay, the 348-asset join and the 19,064-entry projection depend on files
  outside the repository. They remain reported by Codex.

## Part 2. Native evidence in `DLVA\tests\native-20261113-installed650-01`

Read: the result JSON files and three engine logs (SHA-256):
turn-persistence `44180b4864b4af10a690ba5753fa266b8d7b6151badec6778abf3b6c790430f1`, byzantium-cycle `2309309bd6ce0752e9ede11352ecd2cac96c4b4a1fb80a8a31b201d7e3cd6b1c`, movement `a3cc2be4fde13707c5d37d062a3ca35c903439850b633586b0bd31edda0f8be0`.
Not read: screenshots (none were exported), saves, the other five logs.

**Supported by the log.** For the England run the engine log itself shows, in
order: a save load at year 1180.0 season 2 (summer); the end-turn bell at
00:34:00; AI turns; `turn number(1)`; `Campaign saved: …/DLVATURN13B9C4.sav
for year 1180.499968, season winter`; then a second save load at year 1180.5
season 0 (winter). That matches the reported end turn, save and reload. The
Byzantium log shows the same pattern with 24 other factions taking a turn.

Findings:

- **N1 (scope of the pass).** Exactly **24 factions take an AI turn** in each
  run (25 with the player): byzantium or england, denmark, egypt, elo, flanders,
  france, hre, hungary, ireland, lit, milan, moors, norway, papal_states,
  poland, portugal, russia, scotland, sicily, slave, spain, timurids, turks,
  venice. The pass is for this 25-faction installed beta, not for the
  65-playable design. Aragon, Sweden, Wales, León, Navarre, Georgia-as-Georgia
  and every Americas actor are absent from the turn order.
- **N2 (one turn only).** Each result is one end turn. `BETA_ACCEPTANCE.md`
  requires at least four consecutive turns, a full season cycle and a
  separate-process restart for its multi-turn and persistence gates. Codex's
  own scope line says the same.
- **N3 (not run).** Movement, battle and fog are NOT_RUN in every result. The
  movement attempt loaded the save and stopped because no army selection could
  be established; the earlier persistence attempt records an unreconciled
  click-coordinate mapping. No engine fault is shown for either.
- **N4 (errors).** Each campaign load logs three error-level asserts, all
  strategy-map model data: two `model_weighted.cpp(63)` "bone index -1 out of
  skeleton range" under `data/DLV_ext/models_strat/textures/` and one
  `model_db.cpp(661)` auto-promotion of `data/models_strat/spy.cas`. Six in
  a two-load run. No fatal or crash line.
- **N5 (warnings worth an owner's look).** Per run: 135 distinct trait-trigger
  parse warnings in `export_descr_character_traits.txt` ("we should only have
  trait(Title_Heraldry) additional affects for triggers(Clean_up_…)"), logged on
  two channels; 66 "tag not found when parsing descr_campaign_db.xml"; about 300
  "out of sync" reads of faction symbol `.cas` files (rebels 208, aztecs 42,
  venice, turks, france, spain, russia, egypt); unresolved sprites
  `FACTION_LOGO_SPEZIAL` and `SMALL_FACTION_LOGO_HEDJAZ`; and
  `unknown option: multiplayer.playable` from the launch cfg. Whether any of
  these changes behaviour is not established here.
- **N6 (balance, reported).** After one turn the results give England's
  treasury as 10000 to 15828 and Byzantium's as 10000 to 29379. Not checked
  against the log.
- **N7 (fog, reported).** The Byzantium result records North American interior
  terrain visible on the main view at start. Codex labels it visual only.
- **N8 (identity).** These runs are on the installed-650 clone. They say
  nothing about `7b02538` or the runtime assembled this morning, which is
  marked not nominated and not qualified.

## What this review does not establish

Windows behaviour of any tool; editor load; anything about saves or
screenshots; any result for the new runtime; historical accuracy of anything.
