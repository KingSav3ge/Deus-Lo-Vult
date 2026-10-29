# V8 personalities

Current content: 109 custom profiles, including 17 era variants, supporting 93 campaign entries with the native rebel profile. The active profile definitions and AI XML are exact copies of the validated V8 dataset. Existing profiles are not changed by this repository cleanup.

`personalities.json` holds profile definitions; `canonical_mapping.json` and `canonical_personality_registry.csv` describe mappings and coverage. `canonical-faction-roster.csv` is the current editor roster with V8 ownership counts. The 309-row personality research table remains separate from the 351-row historical master.

The active database is `../data/descr_campaign_ai_db_ex.xml`; `data/descr_campaign_ai_db_ex.xml` is its identical personality-pack copy. `source/descr_campaign_ai_db_ex.xml` is the required builder input, not an alternative mod installation. `build.py` writes to a separate staging directory and requires an actual scenario path. `validate.py` performs offline structure and decision checks:

```sh
python Ascendance_AI/validate.py
```

The campaign begins in summer 1180. Major-content cutoff: 1780. Limited event-support scope: January 1, 1800. The distant engine end date does not implement runtime era switching, formation, revival, vassalage or contact events. The supplied global force-peace/attack override remains disabled. Gameplay loading and balance remain untested.

Personality design belongs to [the designated personality conversation](https://chatgpt.com/s/cx_6ae34f9af4148191ae4aab3ecc821b57). Hand off versioned profiles and canonical mappings for integration; numeric preferences must not become forced historical conquests.

Current behavioural research: `../historical-registry/tables/behaviour.csv` (33 phases from registry 0.2.0). Use its source/interpretation fields when developing personality revisions; the present 109 profiles have not been rewritten from these research rows.

## Personality review matrix

Open [the V8 matrix workbook](matrix/Ascendance_V8_Personality_Matrix.xlsx). Its ten sheets and equivalent CSV files cover 93 actors, 109 profiles, 547 holdings, 8,556 directed preferences, 33 historical phases and 89 source records. All exported settings and holdings were independently checked. Workbook numeric formatting and formula-safe text quoting are preserved.

This is the received export of the pinned `37f4e4a` V8 baseline. The current Ife/Benin map update preserves every actor assignment and installed profile, so the matrix remains applicable. Spreadsheet edits do not import into game files. Era changes, internal politics and geographic goals remain research/design data where runtime support is absent.
