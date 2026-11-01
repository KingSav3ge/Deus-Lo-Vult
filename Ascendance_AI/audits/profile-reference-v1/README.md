# Personality reference validation v1

The builder previously accepted duplicate aliases and silently kept the last
profile. In a temporary copy of the current definitions, adding `england` to
France's aliases made an England actor receive `asc_france`. The current 109
definitions have no such collision; this is a reproduced loader defect, not a
claim that the active England mapping was wrong.

`build.py` now rejects ambiguous or missing references before creating staged
outputs. Existing profiles, numbers, canonical mappings and native files are
unchanged. This correction remains isolated for the sole integration writer.

| Input | Previous behavior | Corrected behavior |
| --- | --- | --- |
| Alias claimed twice | Last dictionary entry silently won | Reject with alias and both profile keys |
| Same family and `era_from` twice | Lexical profile key broke the tie | Reject ambiguous family/year |
| Missing family, rival or partner | Late failure or ignored preference | Reject unresolved reference |
| Rival/partner names an era variant | Never matched the target's family | Require the family/base profile |
| Duplicate JSON object key | JSON parser discarded an earlier value | Reject before routing |
| Mapping is not an object or its target is not a profile key | Invalid routing input or incidental exception | Reject explicit invalid input |

These checks preserve the existing build-time era selection, explicit overrides,
and valid native-label fallback for an unmapped actor. They do not implement
formation, revival, succession, runtime era switching or new historical gates.
The technical `timurids` actor remains distinct from `dlva_timurid_empire`.

## What the fields actually control

| Field group | Existing consumer and limit |
| --- | --- |
| `aliases`, `family`, `era_from` | Authoring/build-time routing; `build.py` resolves the source scenario's year. These are not native runtime activation fields. |
| `rivals`, `partners` | Family references used to generate preferences toward actors present in that build. They are design preferences, not forced wars, alliances or measured historical loyalties. |
| `style` | Selects the existing default or papal XML template. |
| `strength_required`, `invasion_priority`, `peace_below`, `max_existing_enemies`, `opening_turns`, `truce_turns` | Existing rule-generation inputs emitted into AI XML. Offline tests exercise those rules; this audit does not establish engine acceptance or balance. |
| Historical notes and descriptive traits such as legitimacy, strategic ambitions, diplomatic temperament, military disposition, internal pressures and adaptive behaviour | Research/design metadata; their presence in JSON does not make them supported native controls. No numerical or historical temperament revisions are made here. |

## Source and validation

Development baseline: `e39441e0552e20cfdfa2eb29151af509b75e2e60`, Edition .5.
Latest Main inspected: `c8881a316448547b57436c8ca2e889a7af652ec4`, Edition .6.
The seven relevant registry/profile/mapping/bookmark/campaign/database/builder
inputs are byte-identical between those sources; see `latest-main-inputs.json`.
The isolated research branch has not been rebased or used to replace Main.

From the repository root:

```sh
python -B -m unittest discover -s tests -p test_ai_profile_references.py -v
python -B Ascendance_AI/validate.py
python -B tools/verify_current_matrix.py
python -B tools/verify_ai_lifecycle.py
```

Executed result: 11 regression methods, including six year-boundary subcases,
and all 109-profile/872-case behavior checks pass. The current matrix's 16 checks
and lifecycle audit's six checks pass. Regression cases cover ambiguous alias
substitution, duplicate phases/JSON keys, broken family/partner links, invalid
mapping shape, fallback resolution and refusal to create output on invalid input.

`validation.json` records a fresh temporary reproduction against the baseline
builder and the corrected builder. For all 93 current actors, the staged campaign,
AI XML and build report are byte-identical before and after this correction.
Only temporary staging directories were written; no generated overlay was
promoted. Native execution, editor loading and gameplay were not tested here.

The companion research packet is
`historical-registry/research/dynamic-faction-pool-v1/HANDOFF.txt`. It preserves
historical identity/source uncertainty and provisional territory independently
of this tool correction. Integration must regenerate any combined-source
qualification receipts rather than treating this audit as native qualification.
