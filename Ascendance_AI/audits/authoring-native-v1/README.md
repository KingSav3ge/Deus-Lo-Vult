# Personality authoring and native-field review v1

The current 109 profiles are valid. Temporary malformed definitions reproduced a
builder fault: `NaN`, infinity and `True` were accepted in numeric controls and
written into XML; an unknown style silently selected the default template.
The successor rejects these inputs before creating staging output. Existing
profiles, numerical settings, mapping IDs, active XML and scenarios are unchanged.

The reviewed source is PR20 plus the separate UTF-8 correction,
`cd2011ff67c46c40a830a18b8b2270590b65c8a0`. PR20 remains frozen at `484ee7e`.
Main `c8881a3` was separately inspected; it is the coordinator's Edition .6,
not the branch edited here. No unpublished campaign-owner files were imported.

## Field-level result

`field-map.json` inventories all 25 fields actually present in the definitions.

| Authoring field | Existing generated/native use |
| --- | --- |
| `strength_required` | `min_entry.frontline_balance` |
| `peace_below` | `max_entry.military_balance` in defensive and invasion decisions |
| `invasion_priority` | `faction_attitude.invade_priority`; rebel preference subtracts 40 |
| `max_existing_enemies` | `max_entry.num_enemies`; additional-front guard uses the value plus one |
| `opening_turns` | `max_entry.turn_number` |
| `truce_turns` | `max_entry.num_turns_ceasfire`, retaining the supplied spelling |
| `rivals`, `partners` | Family-to-current-actor resolution followed by generated preferences; no forced historical war or alliance |
| `style` | Eight pack-specific authoring archetypes; seven use `default`, only `papal` uses `papal_faction` |
| `aliases`, `family`, `era_from` | Build-time actor/family/year selection, with explicit mapping overrides taking precedence |
| Remaining fields | Descriptive/research metadata, including names, legitimacy, chronology, ambitions, temperament, military disposition, internal pressures and adaptive behaviour |

The correction checks four integer controls without accepting Python booleans,
and two finite numeric ratio controls. It does not invent supported numeric
ranges or historical numerical calibration. The eight accepted style strings
are now explicit; introducing another archetype requires an authoring-contract
review. They are not eight native AI modes. Additional descriptive metadata is
still allowed and does not become an engine control.

The supplied XML header documents the emitted attribute spellings and the
`stance`, `defense` and `invade` enums used by all 109 generated labels. No enum
mismatch was found. Its examples are not a parser schema: the minimum and maximum
example attribute sets differ, so their union is used for this bounded spelling
comparison. `native-enum-review.json` retains the observations and limits.

## Dates, aliases and runtime limits

All 92 aliases and 92 families resolve; the 17 era variants have no aliases.
`phase-routing.csv` records every definition. Existing regression checks cover
base fallback before the first authored phase, phase boundaries, explicit
override and valid native-label fallback. An 1180 authoring phase is not a polity
foundation date; selecting it for an earlier scenario does not certify presence.

The pinned public [M2EX reference commands](https://github.com/Pannoniae/rex/blob/7cd24b52abc2c7df58f7e8b1453e7e7aaa930185/scripting/m2docs/docudemon_commands.txt)
document `link_faction_ai` with faction and label arguments. The paired
[conditions](https://github.com/Pannoniae/rex/blob/7cd24b52abc2c7df58f7e8b1453e7e7aaa930185/scripting/m2docs/docudemon_conditions.txt)
document `FactionAILabel` and `I_FactionAILabel`. This is evidence for documented
label operations, not proof that DLVA schedules era changes or that the installed
October executable implements these reference semantics. No command or adapter
was added. The builder CLI exposes scenario, database, output and mapping inputs;
it does not expose native JSON temperament controls.

The Windows installation and binary were not accessible in this cloud session.
The earlier executable hash in `M2EX-source-constraints.json` is inherited
evidence, not a fresh inspection. Source spelling agreement, Python decision
tests and staged-byte equality do not establish native loading or AI behavior.

## Executed verification

```sh
python -B -m unittest discover -s tests -p 'test_ai_*.py' -v
python -B Ascendance_AI/validate.py
```

All 43 test methods pass, including ten new authoring tests, eleven PR20
reference tests and 22 existing lifecycle/evidence tests. The existing
109-profile/872-case decision suite passes. Temporary before/after builds for all
93 current actors produce byte-identical scenario, AI XML and build report;
hashes and four original/corrected malformed-input probes are in `validation.json`.
Nothing generated was promoted into the active mod or runtime overlay.
