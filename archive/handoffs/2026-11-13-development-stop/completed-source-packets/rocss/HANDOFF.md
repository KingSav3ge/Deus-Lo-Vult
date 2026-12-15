# RoCSS faction-leader loyalty cleanup

**New feature implemented and recipe-integrated in isolated source; native M2EX
admission held.** Four complete RoCSS programs now gradually remove subject-
loyalty traits from a character who is a faction leader. This is a required base
role refinement, without a player toggle. It is not the wider RoCSS civil-war or
HRE system, and is not claimed as a previously observed engine-bug fix.

Sole integrator: `01a18f92-6e0e-73a3-8bc6-d536537320fd`. Main ref observed at
`fd8265efb6c470f3bb40b5c726ec745ebc43dc29`. No canonical, installed or other-owner
source was changed. City/castle and faction/personality work remain separate.

## Native behavior restored

At CharacterTurnEnd, if IsFactionLeader and the named trait has positive level:

| RoCSS trigger | Action |
|---|---|
| cleanup_the_king6 | Near_Loyalty -1, Chance 100 |
| cleanup_the_king7 | Far_Loyalty -1, Chance 100 |
| Cleanup_King_ContentGeneral | ContentGeneral -1, Chance 100 |
| Cleanup_King_DiscontentGeneral | DiscontentGeneral -1, Chance 100 |

This is gradual one-point-per-eligible-callback cleanup, not instant deletion or
annual conversion. Positive/zero guards and AI/player-neutral source scope are
preserved. Ordinary generals and nonleader heirs do not satisfy IsFactionLeader.
Existing acquisitions remain unchanged and may still occur between cleanups;
ordering and actual point/level behavior require native observation.

The accepted trait definitions/statistics are unchanged. However, Near/Far levels
also contain existing morale/security effects: decay may change those effects
when a threshold is crossed. This is not merely cosmetic. Native character
impact is held for tests. No saved points are automatically restored on rollback.

Source is the user-supplied RoCSS EDCT, SHA256
`f4d8f725890400ec14c99e78b23b96c0a4f80cca75dced9d1253016c84f30afa`.
Programs start at lines 19931/19940/19949/19958. All five active lines in each
match the selected source exactly after whitespace normalization. Unrelated
trailing commented authority-system proposals are excluded. **675 native bytes**
are appended; the prior EDCT is an exact prefix and every prior raw block remains
identical. Four IDs raise triggers from 2098 to 2102; traits stay 672.

Root and English text, trait and AntiTraits dependencies close without new text
or assets. Duplicate IDs/case aliases and any differently named explicit negative
writer to these four targets block composition. That inventory is bounded to the
EDCT; global native/script writer absence is not claimed.

Stripped/heir and authority/civil-war rules are excluded pending broader policy
review. Locked already has current ruler cleanup, so its RoCSS counterpart is not
duplicated. No historical ruler, faction, dynasty, emperor or personality mapping
is guessed. No new engine API, loader, counter or persistence backend is used.

## Concrete delivery

`ROCSS-RULER-CLEANUP.patch` adds exactly three authored files:

- tools/stage_rocss_ruler_cleanup.py
- tests/test_rocss_ruler_cleanup.py
- docs/ROCSS-RULER-CLEANUP.md

Patch: **29,802 bytes**, SHA256
`d790e728fa60ff5b696e63098811d3e59f033da7f53ed7d3c10953f66f65d561`.
It contains authored code/tests/contracts, not donor full-file payloads.

Current source output: `candidate-01/` (fresh applied replay is byte-identical).

- Updated selection `recipe/beta-selection.json`, SHA256
  `8f55d06386a73d55ca27a83c748df68ec231ce467ad88087e4599fbf40f37156`.
- EDCT `feature-payload/data/export_descr_character_traits.txt`, **1,081,584 bytes**,
  SHA256 `3edaecab89c956a2b5d1f998b54d5564257c5483abd8cb068320bed03f242d8a`.
- `ROCSS-RECEIPT.json`, 2,431 bytes, SHA256
  `4935b38065ed526bca811903cb456ebf004389a1071f0c4dddb5dfef10789c50`.
- ROCSS-RULER-REVIEW.json binds source/program/input/recipe preservation evidence.

The recipe remains ten components / 36 targets. The original foundation-to-final
EDCT target is updated as a single reversible net operation. All **35 other full
recipe outputs** are byte-identical, including existing BB/KU-related texts,
reviewed FX, campaign/map/roster/cfg/context/title data. Unchanged component files
are preserved byte-for-byte. Full recipe replay and every inverse pass in memory.
Only the changed trait file is emitted as payload; no map/campaign/asset writes.

## Exact incoming chain

- Foundation receipt:
  `f68466a898a38039d4e1220da4d51bda02cf48c539fc5b8e79590c99836cb4cb`.
- Reviewed prior recipe receipt:
  `b2a6851a780e5bcbb18ef30e51adc9fff22fc826b1a7ced6c55c08c258f76887`,
  task-2/feature-recipe-integration-20261112/recipe-02.
- Prior final EDCT:
  `5eb688661c6d13fc5734bdf6a74c44bff1940e870a608e1e681d1bfceccfec28`.
- Trait helper:
  `adcd64f528036f54658be8baba2cedc10d36c5ce837452a60a576dbde60e5283`.
- Merger:
  `8a9fcd91a55a0abcde33881f6c813a6e37d679d3cbf367e959c3245149628716`.

The preceding recipe's complete 38-file seal is physically read back. Helpers are
loaded only from exact authored bytes. Native donor data is parsed, never
executed; no donor executable, script, DLL or new download is used.

The new recipe carries prior DLV education/title source, BB family-role guards,
KU sabotage with the accepted 85% general award, siege-engineering training,
RoCSS fortification loyalty, royalty-reference repairs, held Thorn behavior and
FX closure unchanged. The original 672 trait definitions and all prior program
bytes remain exact. No education or other mandatory feature becomes optional.

## Verification

**15 focused tests PASS, no skips**, staged and against the exact fresh applied
patch: 15 distinct cases, not 30. Fresh Git --no-index check/application pass;
all three authored postimages match exactly. Applied CLI replay reproduces **all
15 generated artifacts**, including receipt, byte-for-byte.

Cases cover source role/positive guards/gradual decrement, full prefix and raw-
block preservation, excluded authority/heir/Locked groups, stale source, duplicate
and conflicting writers, root/English text closure, required education, actual
recipe/nontrait preservation, input/output protections and payload/receipt
corruption/quarantine. No command failed or was denied in this increment.

SOURCE-READSET.json binds 58 named source/selected-foundation input files, rehashed
after work. All **801 manifested files across 20 prior Features deliveries**
remain unchanged. Full foundation-tree, physical asset-provider and installed
state validation are outside this source-only check.

## Integration / native contract

After admitting the authored source patch, reproduce into a new external directory
using trusted Python `-I -S -B`:

```text
python -I -S -B tools/stage_rocss_ruler_cleanup.py --inputs REVIEWED_PLAN.json --inputs-sha256 PLAN_SHA256 --output NEW_EXTERNAL_DIRECTORY
```

LOCAL-INPUTS.json is the exact demonstrated private plan; the strict plan fields
are documented. The producer consumes the sealed complete incoming feature recipe,
not arbitrary current installed files. It refuses already-applied/changed policies
and existing outputs. Use the resulting full recipe with the original foundation
and explicit existing asset providers, then fully read back/seal a new full build.
The output is not itself a full mod build or an installer.

The prior recipe's historical 233-byte context remains unchanged. The admitted
lifecycle/London/I-03 control layer must be retained or explicitly rebased by the
existing owner before native testing. Do not activate this recipe alone, apply
stale offsets to changed full files, or overwrite a protected test candidate.

Native M2EX tests are **not_run**. Required controls: parser acceptance; each new
program exactly once; leader versus subject/nonleader-heir eligibility; positive
and zero trait states; one-point progression; AI/player parity; existing positive
award/cleanup order; actual loyalty/morale/security changes; full process
save/restart/reload and another eligible event. No test/persistence API or saved
state guarantee is invented. Old native observations do not qualify this change.

Rollback selects a preserved full build or freshly generates a recipe without
the refinement. No saved-point migration/interchange guarantee is supplied.
Existing title/asset/Thorn, education/aging/calendar, context/London/revolt,
FX/shoreline and complete combat/release gates remain independent. Wider
finance/civil-war, careers/logistics, GR/CRPFR/WotN integration is still pending.

No canonical/shared/installed/runtime/map/castle/settings/save/cache or other
workstream file was changed. No GUI/game/native launch, executable change,
download, archive, branch, publication, deletion or denied retry occurred. No
source action needs Ian; admission/native control remain with the sole integrator.
