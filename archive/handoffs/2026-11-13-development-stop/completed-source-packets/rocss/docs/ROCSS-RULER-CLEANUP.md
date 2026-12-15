# RoCSS ruler-loyalty cleanup

This restores four complete RoCSS role-cleanup programs as a required base
refinement. It is native trait data, with no new player switch, engine API,
script loader, faction/personality assignment or civil-war controller.

| Existing trait | RoCSS trigger | Conditions / action |
|---|---|---|
| Near_Loyalty | cleanup_the_king6 | CharacterTurnEnd; IsFactionLeader; positive level; -1 point at 100% |
| Far_Loyalty | cleanup_the_king7 | Same scope/action |
| ContentGeneral | Cleanup_King_ContentGeneral | Same scope/action |
| DiscontentGeneral | Cleanup_King_DiscontentGeneral | Same scope/action |

The source policy removes subject-loyalty state gradually when the character is a
faction leader. It does not instantly delete traits, affect ordinary generals or
heirs who are not leaders, restrict cleanup to the player, or normalize by years.
Native behavior/ordering remains unobserved. This is restoration of a source
policy, not proof of a previously observed engine bug.

The four programs begin at lines 19931, 19940, 19949 and 19958 of the supplied
RoCSS EDCT SHA256 f4d8f725890400ec14c99e78b23b96c0a4f80cca75dced9d1253016c84f30afa.
Their five active lines each match exactly after native whitespace normalization.
The unrelated trailing commented authority-system proposal is excluded. The
actual added native data is 675 bytes. No donor code or executable is executed.

## Scope and side effects

All 672 prior trait definitions/statistics and all existing program bytes remain
unchanged. Four programs increase trigger identities from 2098 to 2102. DLV
education, title/Thorn behavior, royal-reference repairs, prior BB/KU mechanics,
RoCSS fortification loyalty, FX source and the current recipe's other targets
are preserved.

The trait definitions include more than loyalty: Near/Far tiers can contain troop
morale and personal-security effects. Removing points may change those existing
effects when thresholds are crossed. The feature is not merely cosmetic. No
definition values are changed, but native character impact must be qualified.

Existing positive acquisitions remain intact, including ones that may award
these traits to a leader. The new code cleans on the source event; it does not
promise the state can never be reacquired between cleanups. Callback ordering and
point/level semantics require actual M2EX tests. Save migration/restoration of
removed points is not supplied.

The adapter rejects existing IDs, case aliases and any explicit negative writer
to the four targets under another name. This is a bounded EDCT check, not proof
that every dynamic campaign/native writer is absent. All existing trait,
AntiTraits and root/English text dependencies are checked. No localization file,
asset, map coordinate, religious/faction ID or new trait definition is needed.

Other RoCSS cleanup groups are deliberately not copied: Locked already has a
current ruler cleanup, while Stripped/heir and authority/civil-war programs need
their broader policy/dependency review. HRE imperial behavior remains separate;
this does not model interstate loyalty to an emperor or alter AI personalities.

## Recipe integration

The input is the reviewed feature recipe output sealed by
b2a6851a780e5bcbb18ef30e51adc9fff22fc826b1a7ced6c55c08c258f76887,
whose final trait input is 5eb688661c6d13fc5734bdf6a74c44bff1940e870a608e1e681d1bfceccfec28.
The original foundation receipt is
f68466a898a38039d4e1220da4d51bda02cf48c539fc5b8e79590c99836cb4cb.

The producer uses the reviewed trait helper
adcd64f528036f54658be8baba2cedc10d36c5ce837452a60a576dbde60e5283
and merger 8a9fcd91a55a0abcde33881f6c813a6e37d679d3cbf367e959c3245149628716.
Their authored Python is loaded from exact verified bytes; native donor data is
parsed only. The full prior 38-file recipe seal is checked before adaptation.

```text
python -I -S -B tools/stage_rocss_ruler_cleanup.py --inputs REVIEWED_PLAN.json --inputs-sha256 PLAN_SHA256 --output NEW_EXTERNAL_DIRECTORY
```

The dlva-rocss-ruler-cleanup-inputs/1 plan requires foundation, recipe_root,
rocss_traits, trait_helper and merger. No feature-enable/disable fields are
accepted. Paths are explicit; the output must be new and outside inputs/tools.

The single net original-foundation-to-traits target is updated, keeping the
common-preimage contract. Do not append stale sequential byte offsets. All ten
components are carried forward; 35 of 36 full-recipe output targets remain
byte-identical. The entire original/new recipe is replayed in memory, and all
inverses must restore the foundation. Map/campaign targets are not emitted as
payloads. Only the changed EDCT is written under feature-payload/; all other data
remain in the retained base/recipe, including the reviewed FX closure.

Every input and emitted output/receipt is read back. Failures retain partials
without a valid success receipt; postpublication readback failure quarantines
the receipt. This is ordinary fault detection, not hostile-host authentication.

## Tests and admission

Set DLVA_ROCSS_RULER_INPUTS to an explicit private plan, then run:
`python -I -S -B -m unittest discover -s tests -p test_rocss_ruler_cleanup.py -v`.
Missing fixtures are explicit skips. Fifteen source cases check exact source
semantics/role/zero guards, untouched old programs, no unrelated authority import,
duplicate/competing writers, both text dependencies, required education, recipe
preservation, protected outputs and write-corruption failures.

The sole integrator admits the source and creates/readback-seals a separate full
candidate using the emitted recipe and explicit existing providers. This output
is not a full build, install or native pass. It retains the previous recipe's
233-byte context and its lifecycle/London/I-03 composition gate. Do not activate
this recipe alone or overwrite a protected test candidate.

Native tests must establish parser acceptance and one callback per intended
event; leader-only eligibility with subject/heir controls; positive/zero trait
levels and gradual removal; retained positive-acquisition ordering; actual
loyalty/morale/security effects; AI/player parity; and full-process save/reload
followed by another eligible callback. No test API or persistence facility is
invented. Previous candidate observations do not qualify the changed trait table.

Other title/asset/Thorn, education/aging/calendar, context/recruitment/revolt,
FX/shoreline and full-combat gates remain. Source rollback selects a preserved
full build or a fresh recipe without this refinement. It does not restore points
already removed in a save or guarantee old-save interchangeability. No canonical,
installed, shared-library, runtime, save, cache, city/castle or registry changes
are performed by this tool.
