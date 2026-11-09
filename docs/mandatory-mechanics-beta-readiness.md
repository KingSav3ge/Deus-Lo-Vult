# Mandatory mechanics on the current 1180 candidate

Review baseline: Main `7f7dc875c4df86cda4ca98503b1c45b46491d011`.
Required DLV titles and education remain base systems without player switches.
The accepted R2 trait adapter is already present, with SHA-256
`0a8c8967e9695476f2308f963cc475e8a5a0f55671c297e737206f69efae7f21`;
do not reapply its original patch.

## Small compatible source component

`tools/stage_title_case_bindings_1180.py` stages two character-case corrections
after the complete required base layer is generated. It changes only the first
letter of each literal `SettlementName` token:

| Assignment program | Before | Current native target | Stable region |
| --- | --- | --- | --- |
| `ren_badajoz` | `badajoz` | `Badajoz` | `Badajoz_Province` |
| `idearmad_Acre` | `acre` | `Acre` | `Acre_Province` |

Each corrected spelling is a unique case-only match in the pinned native region
definitions and belongs to an actual settlement in the pinned imperial scenario.
No spelling, geographic or historical alias is inferred. Each of the 700
ancillary definitions remains byte-exact; all 1,616 trigger occurrences and
their identities remain. No title statistics, grant chances, religion, faction
or uniqueness conditions change. Native case sensitivity is not assumed: this
aligns the literals with their exact defined tokens without claiming that the
old casing alone caused a demonstrated native failure.

```text
python -I -S -B tools/stage_title_case_bindings_1180.py --repository <reviewed-checkout> --ancillaries <required-base-layer>/native-candidate/data/export_descr_ancillaries.txt --output <new-external-title-stage>
```

Expected ancillary postimage: 938,257 bytes, SHA-256
`0a55b6dc17284dd1a568e0722ffec3237343d8daaa1302b5e505dd30f7b5b060`.
The output includes only this file and a detailed receipt. The receipt records
the unresolved references and keeps `beta_mechanics_ready` and
`native_activation` false. Output and pending/final receipt readbacks reject
corruption, preserve partial evidence and withhold/quarantine the success receipt.
Changed pins, missing/inactive/ambiguous targets and existing/protected outputs
fail. This is a developer source component, not a gameplay enable checkbox.

## What is present and what still blocks qualification

The current profile already includes the DLV ancillary data and all 15 audited
education programs. Those programs match the required-core source byte-for-byte;
do not describe education as absent. It has not been observed through eligibility,
school progression, graduation, penalties and reload in this task.

The profile still declares trait SHA-256 `3ded527b...c99aeaf`, rather than required
R2 postimage `30d975e4...a774bb5`. The complete core changes therefore still need
composition into a separately identified candidate. Its profile inventory has
no `campaign_script.txt` or other native script entries. The player/AI bridge is
a staged native fragment, not an observed loader binding. Thirty-five accepted
building lines consume `event_counter is_the_ai`; source retention alone cannot
prove the counter's initialization or timing. Qualify the selected M2EX loading
contract and writer ownership rather than assuming that copying a fragment
activates it. No new script registration or persistence API is invented here.

The title audit covers 370 title/regalia/office definitions, 431 assignment
occurrences and 1,108 resolved localization keys. After the two case corrections,
89 distinct literal settlement names have no exact native-region match. Four
more are defined but absent from the scenario's owned settlements: Aberdeen,
Adana, Caen and Edessa. These are explicit binding/eligibility holds, not proof
that every associated title is unreachable: some titles have additional grant
programs, and native alias behavior is unqualified. Resolve them through reviewed
stable map identities. Do not fabricate aliases, move towns, drop programs or
remove mandatory titles. Thorn remains Campaigns-owned; this component records
its literal reference without attempting its separate repair.

All 254 distinct title images have unique copy targets and source hash/size
declarations in the current profile. This text stager checks those declarations,
not source file bytes or native rendering. A preliminary bounded read-only probe
hashed 254 icon files totaling 1,057,653 bytes. The subsequent production metadata
verifier encountered access-denied errors at the donor root and, on one narrowed
attempt, a source path. Those failures are retained; that dependent verifier was
stopped. Physical asset qualification remains a separate gate. No directory
enumeration, source copy or restriction workaround is part of the delivered tool.

Economy/inflation, logistics/manpower, WotN battle AI and realm transformations
are deferred enhancements with incomplete adapters, not substitutes for these
mandatory systems and not working gameplay toggles.

## Native verification contract after the protected A/B

Only the integration owner performs these steps, in a new controlled candidate
after the active widescreen A/B ends. Keep the current installed candidate and
existing saves intact. Record the complete managed-file identity, selected
engine/config, clean start, per-case state changes and saved-file identity. No
earlier native pass transfers to changed mechanics.

1. Bind the complete required layer, R2 trait postimage and this ancillary
   postimage into the new candidate, with retained text/building/context
   dependencies and updated receipts. Establish actual script loading and the
   single writer of `is_the_ai`. Observe local-player value 0 and other-faction
   value 1 at the relevant event, including initial load, turn handoff and reload,
   with supported selected-engine instrumentation. The required instrumentation
   interface is still a dependency; no guessed console command is supplied.
2. Use reviewed test characters, not an invented change to the actual campaign.
   A general at Badajoz with no factionwide `ren_badajoz` should satisfy its
   100-percent native assignment; at Acre, the general must additionally be
   Islamic and lack factionwide `idearmad_Acre`. Observe title/icon/effects and
   same-faction duplicate prevention on a second eligible holder. Distinguish
   factionwide uniqueness here from a crown's worldwide uniqueness. Separately
   qualify transfer, inheritance and worldwide crown behavior; do not infer them
   from these two programs.
3. Have Campaigns prepare a controlled student case without retiming the real
   scenario. Existing `Become_Student` uses `CharacterComesOfAge`, family agents
   and local-faction eligibility. Civilian progression needs a city school at
   least `scholarium`; military progression needs a castle `drill_square`.
   Observe Student increments through level 5, then `Graduate` from
   `Graduation_Day` with Student greater than 4. Record event ordering rather than
   assuming graduation happens in the same callback as the final increment.
   No-education penalties use 5-percent rolls; a single no-effect turn is not
   failure evidence. Test actual aging and calendar separately under Campaigns.
4. Qualify the other mandatory trait changes at their actual boundaries: KU
   diplomat practice at the retained distance threshold, the three RoCSS
   fortification-loyalty programs without stacking old counterparts, player
   cleanup of BB AI bonuses, and corrected royal references. Preserve source
   rates rather than normalizing them to an unverified calendar.
5. Save, exit the application and reload each progressed case. Check retained
   titles, uniqueness, education/graduate state, bonus cleanup and context timing;
   then complete another turn and a campaign battle on the exact same candidate.

Campaigns retains calendar, population, Thorn and defeat-event repair ownership.
The feature component does not clear those gates or modify the current 1180
summer/0.50 fixture. Passing this source audit is not beta playability.
