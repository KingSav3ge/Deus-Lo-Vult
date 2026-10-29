# Historical registry 0.2.0 — V8 integration

The current source is **`DLVA_Historical_Registry_v0.2.0.xlsx`**, preserved byte for byte. It has 351 research records, retaining all 330 previous IDs and adding `DLVA-0331` through `DLVA-0351`. The older workbook is retained in Git history; only the latest workbook is in the current tree.

| Current research table | Records |
| --- | ---: |
| Master registry | 351 |
| Each January 1 snapshot: 1000, 1180, 1320, 1548 | 351 |
| Behavioural phases | 33 |
| Political episodes | 8 |
| Formation designs | 33 |
| Dissolution references | 352 |
| Territorial references | 49 |
| Relationships | 27 |
| Sources | 89 |
| Amendments | 37 |
| Source research-queue issues | 316 |

**Review scope:** the workbook marks 64 entries as partially reviewed and 287 as unreviewed inherited records. No whole entry is certified as fully verified. Source citations and field-level review claims are imported as supplied; the structural importer does not independently recertify historical claims. `legacy_temperament_unverified` remains an inherited claim rather than a new personality instruction.

`faction-registry.json` combines the current master with explicit links to the 93-entry editor roster. `registry-datasets.json` contains normalized research tables, and `tables/` provides the additional CSV exports. The root `HISTORICAL-FACTION-REGISTRY.csv` exports the workbook's current Master registry sheet; `FORMATION-EVENTS.csv` exports its current Formations sheet. The snapshot CSVs now include every record and its reviewed, provisional, uncertain, reference-only or absent status. They are research views, not four playable campaigns.

The current registry schema uses `id` and `canonical_name` in place of the legacy master CSV's `ID` and `Polity`. The crosswalk uses `entity_id` and JSON-encoded `editor_faction_ids`. Arrays are native JSON arrays in JSON and JSON-encoded CSV cells. Unknown bounds remain null in JSON and blank in CSV. The received workbook retains the old 330-row registry and 33 formation rows in its explicitly labelled Legacy sheets.

`formation-event-designs.json` retains 33 design records with the new historical precision and explicit runtime limitations. Four supplied milestones have day-level dates; other `eligibility_date` values remain null. `reported_legacy_date` preserves older January 1 conventions as legacy data. A year, attested-by milestone or shared ruler does not automatically establish a founding date, annexation or state extinction.

V8's 377 active data files, 93 faction entries, 547 placements and 109 personality profiles are unchanged. Existing editor links are carried forward by stable registry ID; the 21 added research identities receive no automatic engine slot. Later title phases and broad research references linked to existing actors are listed for review in `import-receipt.json`, rather than used to erase starting placements. The 33 behavioural phases are references for the personality workstream, not numeric AI settings or installed behavior changes.

Import integrity and crosswalk review are in `import-receipt.json`. `integration-review.json` records the binary/legacy comparison resolving the old workbook-access question for this workspace while preserving the received research queue unchanged.

The active campaign starts in summer 1180. Major-content cutoff is 1780; limited event support is scoped through January 1, 1800; play is intended to continue. Technical `end_date 9999 winter` is not proof of unbounded engine behavior.

Hawaii has seven geographic districts, with Niihau associated with Kauai and Kahoolawe with Maui. A unified Hawaiian kingdom is not installed in 1180. Cook's 1778 contact is noted rather than scripted. Hawaiian, Alaskan/Arctic and Norse Greenland political assignments require dated research. A culture tag or editing centre does not establish a sovereign medieval state or capital.

Registry design belongs to [the faction-registry conversation](https://chatgpt.com/share/6ae35068-be4c-83e9-a516-ea6891a90785). Keep canonical IDs, aliases, dated phases and succession separate from engine slots and starting ownership.

To import a later agreed workbook, install `requirements-dev.txt` and run `python tools/import_registry.py --workbook /path/to/workbook.xlsx`. The importer rejects duplicate/missing IDs, unresolved entity/source references, incomplete snapshots and formulas in data tables. It retains source calendar/precision and never runs workbook formulas or changes `data/` or `Ascendance_AI/personalities.json`. Run `python tools/repack_v8.py` to refresh the package inventory and current standalone download after an agreed update; the repository verifier detects stale exports or packaging.

The four January 1 dates are provisional research snapshots, not fixed campaign-start requirements. Significant events will anchor future bookmarks; their exact dates and before/after political situations remain undecided. See `../config/campaign-bookmarks.json`. The source workbook is unchanged even where its Overview labels these dates as campaign starts.

## V8 editor-identity supplement

`editor-baseline/` contains the received version 0.1.0 editor alignment supplement, pinned to repository commit `37f4e4a` and the pre-split V8 archive. It is not a downgrade of historical registry 0.2.0. All 351 research IDs remain. The supplement covers 93 editor actors, 104 supplied historical links, 21 unmapped nontechnical actors and 33 research tasks. Thirteen unmapped actors already hold 15 regions; absent research links do not remove those communities or imply an invented unified state.

The current Ife/Benin update changes unassigned geographic districts only. The supplement's 547 ownership assignments and actor identities still match. Its source hashes describe the pinned baseline; current integration evidence is in `../validation/workstream-handoffs-integration.json`. League/commune/duchy distinctions, legacy engine aliases, aggregate references and January/summer chronology gaps remain explicit research work.
