# V8 personalities

Current content: 109 custom profiles, including 17 era variants, supporting 93 campaign entries with the native rebel profile. The active profile definitions and AI XML are exact copies of the validated V8 dataset. Existing profiles are not changed by this repository cleanup.

`personalities.json` holds profile definitions; `canonical_mapping.json` and `canonical_personality_registry.csv` describe mappings and coverage. `canonical-faction-roster.csv` is the current editor roster with V8 ownership counts. The 309-row personality research table remains separate from the current 366-record historical registry.

The active database is `../data/descr_campaign_ai_db_ex.xml`; `data/descr_campaign_ai_db_ex.xml` is its identical personality-pack copy. `source/descr_campaign_ai_db_ex.xml` is the required builder input, not an alternative mod installation. `build.py` writes to a separate staging directory and requires an actual scenario path. `validate.py` performs offline structure and decision checks:

```sh
python Ascendance_AI/validate.py
```

The campaign begins in summer 1180. Major-content cutoff: 1780. Limited event-support scope: January 1, 1800. The distant engine end date does not implement runtime era switching, formation, revival, vassalage or contact events. The supplied global force-peace/attack override remains disabled. Gameplay loading and balance remain untested.

Personality design belongs to [the designated personality conversation](https://chatgpt.com/s/cx_6ae34f9af4148191ae4aab3ecc821b57). Hand off versioned profiles and canonical mappings for integration; numeric preferences must not become forced historical conquests.

Current behavioural research: `../historical-registry/tables/behaviour.csv` (42 phases from registry 0.3.0). Use its source/interpretation fields when developing personality revisions; the present 109 profiles have not been rewritten from these research rows.

## Personality review matrix

Open [the V8 matrix workbook](matrix/Ascendance_V8_Personality_Matrix.xlsx). Its ten sheets and equivalent CSV files cover 93 actors, 109 profiles, 547 holdings, 8,556 directed preferences, 33 historical phases and 89 source records. All exported settings and holdings were independently checked. Workbook numeric formatting and formula-safe text quoting are preserved.

This is the received export of the pinned `37f4e4a` V8 baseline. Its native actor settings remain useful as historical evidence, but its registry links and phase/source counts predate the current registry. Use the current matrix below for combined-source review. Spreadsheet edits do not import into game files. Era changes, internal politics and geographic goals remain research/design data where runtime support is absent.

## Current-baseline reconciliation

The [current matrix](matrix/current/README.md) is regenerated for DLVA Source
Edition 2026.10.30.3 with exact source fingerprints. It includes 93 actors,
109 preserved profiles, 8,556 directed preferences, 547 editor holdings,
366 registry links, 42 historical phases and 110 sources. Its independent
validator checks mappings, ownership, source references and every workbook data
cell, and runs from either the checkout or an extracted package:

```sh
python3 -B tools/verify_current_matrix.py
```

The [original owner export](matrix/history/20261030-owner-6e8fdf2/README.md)
retains its original e47832b/registry-0.2 input receipts and 33-phase evidence.
The active [reconciliation](matrix/current/RECONCILIATION.json) identifies the
combined export. No numeric personality settings or native AI files changed.
Historical phases remain research; runtime switching needs a verified M2EX
mechanism. Edition source qualification does not establish native gameplay.

## Coordinated registry/personality research

The delivered research packet reports combined scope; this hub has not independently
read that live assignment. Follow [the coordinated research scope](../docs/FACTION_REGISTRY_PERSONALITY_WORKSTREAM.md)
for the joint evidence queue and separate research/profile/native contracts.
The existing Map, Personalities and Faction Registry owner registrations remain;
no new combined chat, automatic synchronization or dispatch is implied.
