# DLVA development stop handoff
Prepared 13 November 2026 UTC.

## Stop state and publication boundary
Ian requested that all current DLVA work chats stop, completed safe work be pushed with a development handoff, and new chats be created later. The six current development workstreams were archived and stopped. Do not resume them automatically, start new chats, or begin new implementation from this handoff alone.

This publication follows source commits:
- `fd8265efb6c470f3bb40b5c726ec745ebc43dc29`: previous published source baseline.
- `617d7031df5ccdcda1701820f7ee58ac5c8ae1b2`: completed village-commander policy and intermediate faction authoring aliases; 156 checks, zero skips, per sealed source handoff.
- `7d0da0fbc1f3d908ba7e3bda821a1a9edc32e3ee`: isolated Henry II London identity source layer; 14 proposal plus 22 builder/consumer checks, zero skips.

The stop commit adds handoff material and **inactive source snapshots only** under `handoffs/2026-11-13-development-stop/`. It does not activate those snapshots, alter the installed game, qualify native behavior, or finish unfinished work. The two existing completed integration commits remain distinct from the inactive packets.

No force push, new native test, installer execution, save overwrite, cleanup or new development is part of this handoff.

## Installed checkpoint: preserve it
Installed folder: `C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180`.

Last verified installed receipt SHA-256: `6e58ef194624e24693e39f740a6935cfce3ea05533f2048b0d906d3bf41a4b40`.
The BASIC650/towns2 installation was verified on 12 November: 19,043 managed files / 6,028,594,330 bytes, with zero differences in independent full hash verification. It supplies starting military coverage for 1,613 settlements, but is not a fully native-qualified release. Native tests for that installed update remain UNRUN and beta_ready remains false.

The prior installer retained all save metadata, settings, three Papal-name additions and recovery controls. A saves-directory reported-size variance was explicitly documented, not repaired by altering metadata. Existing-save compatibility is unqualified after changed unit ordinals. Do not load older saves under a newly changed roster as a test shortcut. Test later remains the current direction.

**Cleanup dependency:** the removed old non-Beta `Deus_Lo_Vult_Ascendance` is reconstructible from 24 archived unique files and 18,717 exact files currently in active Beta. Before any future installed update changes one of those depended-on files, preserve its exact bytes elsewhere and verify the reconstruction.
Protected local records:
`C:\Users\ian_c\Documents\DLVA\_WorkspaceBackups\cleanup-old-ascendance-20261112-01\PRESERVATION-MANIFEST.json`
and `RECONSTRUCTION-DEPENDENCY.md`.
Do not delete any further backup, source, installed or save material based on this handoff.

## Latest requirements
- Full faction standardization means **internal native identifiers and displayed names together**. The alias-only approach in 617d703 is intermediate and does not satisfy the final requirement. Preserve distinct identities and use simultaneous reference migration; prove actual engine limitations instead of silently retaining mismatched keys.
- Every playable faction needs a historically grounded description for summer 1180. The selected source currently exposes 65 playable factions, not all 93 declared slots.
- Civil villages require units, not new named commanders. An optional single higher-quality company may be used for TWME commander conversion only with size/cost/upkeep accounting and later mechanical qualification. Preserve existing village actors; do not delete them merely because of the exemption.
- Non-village settlements, including the lowest castle branch, retain the commander requirement.
- Garrison size and quality follow city/castle branch, settlement tier, capital status, suitable faction/regional rosters, physical assets and costs. Starting troops alone do not make the campaign historically complete.
- Minimap fog must conceal unexplored geography. No complete fix is established.
- Preserve existing maps and source work; no whole old campaign scene may overwrite newer garrisons.
- Gameplay testing remains deferred. The latest stop instruction supersedes prior ongoing-development/resume directions until Ian starts the new work.

## Completed source packets included, not activated
See `COMPLETED-PACKETS.json`, `COPY-RECEIPT.json` and the final `PUBLICATION-MANIFEST.json` in the handoff folder. All 296 original seal members across these six packets were rehashed before capture with zero differences. Selected superseded replays and whole-workspace coordination exports are omitted; original manifests are provenance records, not claims that omitted files were published. Current included bytes are independently listed in the copy/publication receipts. Source files preserve their original bytes.

| Packet | Completed result | Remaining gate |
|---|---|---|
| features | BB loyalty, KU sabotage/siege training and FX share a foundation-compatible recipe. 11 tests; 39 output artifacts replay exactly. | Compose with current roster, London and 4,127-byte lifecycle/I-03 controls; do not restore the old 233-byte context script. |
| rocss | Four guarded CharacterTurnEnd faction-leader loyalty cleanup programs; 15 tests; all 15 artifacts replay. Existing 672 traits and previous raw programs preserved; trigger IDs 2098 to 2102. | Native callback/order, gradual point semantics, actual morale/security effects and persistence are untested. Not the full RoCSS/HRE system. |
| levy-recovery-courts | Repair-only source experiment for five BASIC levy types at 633 existing companies/sites; existing recruitment preserved. Separate court view joins 56 research entries to the source. 31 focused tests and exact patch/merger/inverse replays. | Selected-engine repair semantics, native rulers/families and broader tier/capital/calendar work remain unqualified. |
| faction-asset-inventory | All 93 keys and 44 candidate changes inventoried; 15 checks, 303 input rehashes, 222 staged assets rehashed. | Factions final map and exact edit ownership; length-prefixed BMDB, case and simultaneous namespace collisions need coordinated migration. Not an asset rename or native admission. |
| commander-name-support | Three missing English/localization tokens, Ranulf, de_Glanvill and fitz_Ralph, in a reversible three-file source component. 16 checks and archive replay. | No actors, families or bodyguards added. Compiled display, age/host choices, persistent role and succession remain unqualified. |
| map-v4 | Corrected current BASIC650 join for Central Plains geometry. Map-only v3 strands Neka; v4 changes only his coordinates from 910,792 to 918,844. Eight checks, three rejection tests and exact three-target replay. | Campaigns ledger amendment, historical seat identity, undeclared consumers and native tests. |

Map v4 is relative to the exact BASIC650/towns2 scene `b07adb4f1768318eec6387326c135abac9916f75247182698557b94f64297498`, producing `8b8fdbf93cf5ffcc09f5313f005356eb1cf0c5705a4f08457c5f9e408340318c`. It retains London's selected localization but **does not already compose the later Henry identity scene**. Explicitly rebase against any Henry/castle/source successor. The offline join returns 1,613 towns with an army, not qualified persistent commanders or native playability. Only Neka is on the changed actor footprint; no resource cells were changed.

## Interrupted work preserved locally, not published as completed payload
`LOCAL-PARTIAL-SNAPSHOT-INVENTORY.json` records exact file hashes and locations for resumption. These files were inventoried, not changed or blindly regenerated.

### Integrator
Interrupted source checkout:
`C:\Users\ian_c\Documents\DLVA\work\beta-integration-20261109\reviews\feature-current-source-integration-20261112-01\source`.
Six untracked authored docs/tests/tools plus a reports directory remained. The saved candidate process exited 0 with empty stderr: 10 components, 38 targets, 31 materialized payload files, 7 retained references, 348 asset providers and a projected 19,064-file source candidate. Full runtime verification is false and native tests UNRUN. A later independent-oracle directory exists, but no final handoff/seal/commit is established. Do not treat process exit 0 as completed integration. Do not rerun its create-new producer over existing output.

### Factions
`C:\Users\ian_c\Documents\Codex\2026-11-02\task\fp-native-faction-migration-20261112`.
Staged 93 identities and 44 internal-key changes; 31 checks reported, preserving 1,624 unit records and 1,616 character headers. Native/authoring components, asset-path manifest and Campaigns localization join exist. Final packaging, one ancillary capture, consumer/asset closure and pinned-engine rename qualification remain incomplete. Preserve original staged work and reconcile its saved input hashes first.
Simultaneous collisions include the future spain/russia/timurids slots versus current Castile/Novgorod/Georgia keys. Do not perform cascading replacements or rename every filename substring.

### Campaigns
- `...\task-3\playable-descriptions-1180-28`: all 65 playable drafts are represented by 53 new researched drafts plus 12 existing descriptions. Assembly, final evidence review and localization-key binding are incomplete.
- `...\task-3\priority-castles-1180-27`: six exact sparse changes convert Schwerin, Ras and Karak class/core only. Every actor, unit, owner, population and other scene byte is unchanged. Fourteen focused tests passed, but the final frozen CLI correctly rejected a selection/output path overlap. Do not rerun the full create-new sealer or weaken the guard. Resume with a new selection inside final and a sibling output; then finish replay/inverse/rejection checks and seal.
- Correct branch policy produces 1,607 civil villages and six non-village sites; generic-role gaps are York, Rouen, Schwerin and Karak. Source named actors at Ras/London remain historically/mechanically unqualified.
- Core changes alter capacities: slots 1 to 2, free-upkeep capacity 2 to absent, trade-base 0 to -4 and conditional order differences. Unchanged economic records do not imply unchanged gameplay.
- Map v4 requests two coordinate-field amendments to the accepted ledger for Shipaulovi_Bikeyand_province. Apply only after exact current scene/ledger rejoin.

### Assets
`...\task-5\asset-assignment\three-castle-asset-options-1180-20261112`.
Serbian Castle Spearmen is a separate proposed Serbia-only 72-man, 720-value, 72-upkeep company with 13 physical files. It does not relabel Southern Peasants, widen an original ownership list, add recruitment or place an army. Regional visual proxy, not a certified Serbian uniform. Original 503 definitions/995 models were asserted exact; new totals 504/997, with save-ordinal implications.
The resumed visual readback produced the formerly uncertain inspection files and HRE UI addendum before interruption. There is still no final source admission/seal. Reconcile exact saved hashes before continuing.
HRE/elo Sergeant Spearmen suitability and officer/flag period holds remain separate from the Serbian option.

### Systems
The RoCSS packet above is sealed. HRE behavior contract is documentary/source research, not an active hook. After reconnection, an actual loader observation found feature modules load at campaign-map open or first battle frame; they cannot be assumed to receive earlier events. The planned trace work was interrupted.
The EOP war callback is documented after declaration. Reverting diplomacy to peace does not prove prevention of direct attack, allied entry, occupation or repeated declarations; emperor succession and save/reload are independent cases. API names in executable strings and donor stubs do not establish live signature/order support.

### Map
V4 finished before the stop and is preserved above. No further map work is active.

## Historical and engine qualifications for the new chats
Summer 1180 is accepted; **1 July is only a proposal, not an adopted exact day**. Keep French co-kingship, Manuel I alive before 24 September, Henry the Lion's legal forfeiture versus continued possession/resistance, and Otto of Wittelsbach's later 1180 appointment distinct. Keep historical date, represented leader and native event turn separate.

Kilnsey's 1174 charter establishes a narrow land/pasture-rights grant, not wool scale, uninterrupted 1180 ownership or resource footprint. Valencia rice presence does not prove local cultivation. No resource placement follows from those findings.

Current M2EX documentation advertises EOP API support, but selected bindings and callback behavior require verification. Expanded faction capacity is not proof that arbitrary native-key renames are safe. Donor balance may compensate for original-engine defects M2EX has fixed; do not rebalance broadly without actual evidence.
Public documentary starting points:
- https://pannoniae.github.io/rex/gettingstarted/faqs/
- https://eop-labs.github.io/M2TWEOP-library/_static/LuaLib/index.html#onFactionWarDeclared
- https://github.com/Pannoniae/rex/discussions/30
- https://deeds.utsc.utoronto.ca/charters/00550120

## Minimap unresolved
The shipped radar script draws a backdrop without requiring a valid overlay. Whether the backdrop is unmasked geography and whether the overlay carries shroud are unknown engine semantics, not a proven cause. All 28 shipped UI scripts lacked an exposed tile-exploration-mask API. Existing preferences already include shroud opacity 255 and stale opacity 140, with black shroud configured. Do not invent a settings fix or use entity fowVisible as terrain exploration.

Later isolated diagnostic: record overlay validity/atlas rectangle, faction and readiness at fresh display, after exploration and after reload, comparing the same location on both maps. Acceptance requires concealed unexplored geography/hostile markers, matching reveal, distinct explored-but-unseen terrain, reload persistence, faction/new-campaign separation and no missing-overlay flash. No game was launched for this investigation.

## Resume order, only when Ian starts the new work
1. Establish remote/source identity and exact local saved snapshots; verify hashes before retrying any incomplete producer.
2. Finish the source integration seal without discarding admitted lifecycle, names or preservation controls.
3. Finish simultaneous faction-ID/assets/localization migration and 65-description evidence/key review.
4. Finish castle and Serbian asset source gates, with cost/upkeep/physical-role accounting.
5. Rebase Map v4 and its ledger amendment against the actually selected successor.
6. Preserve the cleanup reconstruction dependency before any later installed write.
7. Obtain a new explicit testing direction before native game tests. Record compilation, campaign start, turns, battle, save/reload and full restart separately on the exact candidate.
