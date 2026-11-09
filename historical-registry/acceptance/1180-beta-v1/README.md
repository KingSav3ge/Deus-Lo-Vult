# 1180 faction/actor acceptance for beta

Source baseline `7f7dc875c4df86cda4ca98503b1c45b46491d011`, default current1180 profile only. This increment implements a portable source acceptance review and an explicit 93-slot roster. It does not activate names, political classes, troops, ownership, actors or a runtime.

## What the current source supports

`ROSTER.md` and `REPORT.json` list all 93 exact native IDs, their readable names, selection status, settlement keys/counts, first-settlement capital convention, AI/profile/style join, ordinary unit-definition evidence, current native character headers, admitted authority proposals and restrictions. There are 65 currently playable IDs, zero unlockable and 28 nonplayable. These source lists are not major/minor authority or beta certification. All 92 canonical mappings resolve to profiles and actual native AI labels; 109 authored profiles are retained. All 1,677 source settlements join uniquely to active crosswalk town records, and no landed actor is flagged dead.

The admitted Assets evidence fingerprints the selected overlay EDU and EDB. Of 93 slots, 62 have no ordinary regular land definitions; 41 of them are currently selectable. Bodyguards and mercenaries are reported separately and cannot satisfy that gate. The other 24 selectable commands having ordinary definitions still lack demonstrated 1180 recruitment/condition/art closure. Definition lists contain later-period units; the reviewer never treats them as available 1180 recruits. The report validates all starting unit references against the actor eligibility table, not model closure or recruitment availability.

`historical_authority_proposals` joins the six admitted complete-ancestry cases and the separate Scotland authority proposal to their exact command contexts. It does not turn a child/titleholder/co-ruler into an engine faction leader. Scotland's William I proposal remains separate from the generic Amlaib header. Scotland is retained as a distinct kingdom; English overlordship does not transfer every Scottish province. Unknown actors, exact ownership and 34 dated naming/identity holds remain explicit.

## Major/minor and Campaigns compatibility

No accepted source supplies authoritative major/minor decisions. `CLASSIFICATIONS-TEMPLATE.json` uses the existing Campaigns version-1 envelope and contains exactly 93 null classes. It is explicitly a request/template, not authority. The existing Campaigns API accepts its schema and correctly blocks output for the 65 unclassified selectable actors. Current playability, titles, unit coverage, genealogy and holding counts do not assign rank. Do not change nulls merely to make a test pass.

An optional caller-supplied classification path requires its exact SHA256, source commit, owner and complete actor coverage; the existing Campaigns parser and selection review are reused. Supplied classes remain labelled caller artifacts, not independently authoritative decisions. They cannot make this tool certify a beta faction. Only Campaigns' existing tool may stage selector exclusions after the integrator accepts an authoritative mapping; this increment emits no native selector.

## Evidence-backed Shetland restriction

The exact current native owner of `Shetland_Province` / region 1 is `scotland`. [Historic Environment Scotland](https://www.historicenvironment.scot/visit/all/jarlshof-prehistoric-and-norse-settlement/history-and-stories/) places its transfer from Norway to Scotland in 1469. The [Shetland Museum account](https://www.shetlandmuseumandarchives.org.uk/blog/the-eyjarskeggjar) describes late-twelfth-century Orkney earls under Norwegian kingship and explicitly notes the civil wars. Its 1192-1193 events are not retimed to 1180. The supported 1180 command representation is Norwegian realm affiliation, not direct personal demesne or an uncontested individual monarch. This resolves the political-direction question while keeping implementation held.

The Scottish generic leader stands at GAME `[2260,1270]`, the Shetland marker. A town-only owner transfer would leave actor-host work unresolved. The report records that exact header/point, affected Scotland/Norway commands and current capital order. No settlement, army, leader, capital, coordinate, model, raster or crosswalk is changed. A later isolated correction must preserve the entire settlement payload and unrelated geometry, resolve the actor's dated role/host and receiving coordinate, then prove exact changes and run native qualification under its own build identity. Lerwick's technical marker is not certified as a medieval capital.

The existing Suidinum alias, Welsh mixed-district, Ireland/Brittany aggregation and unbound Duchy of Burgundy issues remain named restrictions; this review is not an exhaustive historical map audit.

## Commands and result semantics

```powershell
python -I -B tools/review_1180_faction_acceptance.py --root . --baseline-commit <full-source-commit> --report-new C:/Review/factions.json --markdown-new C:/Review/roster.md
python -I -B tests/test_1180_faction_acceptance.py -v
```

Outputs must be new and their parent must exist. Full writes and closed-file readback are verified; existing files are never overwritten and partial outputs remain for inspection. Exit 1 denotes invalid input or I/O failure. Exit 2 means a completed review with explicit beta holds. There is no qualified-release exit path: this readset supplies no exact-build native/historical/recruitment acceptance evidence. It can never silently label the full roster beta-ready. Source ownership/readability and native-observed playability remain different scopes.

28 regressions cover slot/list/ownership and AI joins, empty ordinary coverage versus bodyguards, stale EDU/EDB evidence, unknown classes and owner-envelope compatibility, no beta certification from caller classes, site/actor restrictions, false native role promotion, renamed IDs, missing/duplicate crosswalk records, dead landed actors, unsupported starting units, date drift and no-overwrite output behavior. Real CLI execution returns the expected hold code 2 and supplies the exact 65/0/28, 1,677, 62/41 counts. Native/UI tests are UNRUN.

## Integration and coordination limits

This is an additive tooling/report patch. No earlier names, genealogy, Pecs or writing patch is replayed. Twenty-two nominated receiving files are fingerprinted; the tool reads only its finite declared source inputs and the Campaigns helper. The optional Americas/terrain/saved-cost variants and the installed widescreen A/B require their own selected scene/crosswalk/source identity. Do not transfer these counts or native observations to them automatically.

Direct coordination was attempted once each with Assets and Campaigns under Ian's explicit chat authorization. Both calls returned `Invalid request: AbsolutePathBuf deserialized without a base path`; delivery is unconfirmed and neither was retried. Their admitted source contracts were inspected instead. Read-only task status shows Assets staging Aragon/Sweden recruitment work and Campaigns staging Thorn/population/script fixes. Those pending increments are not admitted by this report. After any EDU/EDB change, Assets must refresh its actor evidence and selected-input fingerprints, then the integrator reruns this review; stale evidence is rejected rather than silently reused. Source-library and native control were never used as a workaround.

Integrator should apply to an isolated checkout, run the two commands and existing Campaigns checks, then collect authoritative classes, troop/recruitment/art closure, historical actor/ownership changes and exact-build native results before release. The active native A/B was not launched, inspected or disturbed by this worker. Canonical years remain 1060/1100/1180, 1225/1280/1330, 1380/1428/1444. Ordinary tests and this report do not complete beta qualification.
