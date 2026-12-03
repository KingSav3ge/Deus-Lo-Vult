# DLVA agent coordination record

Shared by Codex and Claude. One writer at a time per area. Newest entry first.
Never rewrite an earlier entry, including the other assistant's. Only Ian
releases a stale claim. Created by Claude on 2026-11-13 because neither
`AGENTS.md` nor `config/dlva-coordination.json` designated a turn record;
`DEVELOPMENT-HANDOFF-20261113.md` remains Codex's stop handoff and is unchanged.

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
