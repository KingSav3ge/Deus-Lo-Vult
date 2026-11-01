# Historical registry 0.3.0

The current workbook is **`DLVA_Historical_Registry_v0.3.0.xlsx`**. It has 366 research records, retaining all 351 IDs from 0.2.0 and the original 330 legacy rows. Scope remains worldwide political history, 1000–1799. Prior workbook binaries remain in Git history and the frozen handoff archives.

| Research table | Records |
| --- | ---: |
| Master registry / each January 1 snapshot | 366 |
| Behavioural phases / political episodes | 42 / 8 |
| Formation designs | 33 |
| Dissolution references, including unresolved placeholders | 367 |
| Territorial references / relationships | 62 / 28 |
| Sources / amendments | 110 / 40 |
| Open research issues | 331 |

**Review scope:** 81 entries have some reviewed claims; 285 remain entirely inherited. Zero whole entries are certified. All 316 earlier issues remain, with 15 new issues. A narrow field review does not close a full-entry issue. Legacy temperament text remains unverified.

The [batch report](research/BATCH_REPORT.md) explains the fifteen additions and evidence limits. Thirteen placed community actors receive qualified research references. The Lombard League and Commune of Milan receive separate IDs while the later Duchy of Milan link remains. These links do not certify local governments, ethnic owner mappings or summer-1180 borders. The eight unplaced/unlinked nontechnical actors remain open tasks.

## Data and evidence

`faction-registry.json` combines the master with many-to-many references to the 93-entry editor roster. `registry-datasets.json` and `tables/` contain the normalized research tables. Root `HISTORICAL-FACTION-REGISTRY.csv` and `FORMATION-EVENTS.csv` export the master and formations. All four snapshots include every ID with explicit status. An undated community reference can remain uncertain at every snapshot.

Arrays are native arrays in JSON and JSON-encoded cells in CSV/workbook. Older amendment list payloads now retain JSON instead of semicolon display text. Unknown years remain null/blank. Historical dates are source-calendar strings; year-only milestones do not become January 1 events. The workbook has 19 sheets, 18 sortable/filterable tables, frozen headers and static overview counts, with no formulas or external links.

`research/curation.json` preserves previous curation plus this batch. `research/legacy/` holds preserved CSV text extracts and provenance, not claimed original binary downloads. `research/source-access.json` records access limits and response hashes for S090–S110. Marajoara evidence was read only as a dissertation abstract and chapter introduction; phase dates remain open. Full source texts are not redistributed.

## Reproduce and validate

Install `requirements-dev.txt`, then build into a new empty directory outside the checkout:

```sh
python tools/build_registry_release.py --output /new/empty/release
python tools/validate_registry_release.py --release /new/empty/release
python -m unittest discover -s tests -p test_registry_import.py -v
```

The builder preserves stable IDs, original formation designs and prior issues. The independent validator reconciles CSV/JSON/workbook data cells and checks joins, snapshots, date precision, unknown community bounds and lack of whole-entry certification.

For a later reviewed workbook:

```sh
python tools/import_registry.py --workbook /path/to/new-workbook.xlsx --editor-links /path/to/reviewed-reference-links.json
```

The optional links must name existing historical IDs, editor slots and consulted sources, and explicitly deny automatic ownership/summer-1180 certification. Existing mappings are retained. The importer supports the consolidated `CURRENT-BUILD.json` native manifest and the pinned V8 format. It rejects broken joins/data formulas and checks that native data and personality profiles remain unchanged.

Refresh the current package with `python tools/package_current.py`, then run `python tools/verify_current.py --archive`. Do not use the historical V8 repacker on this V3 source. Structural/archive passes are not historical certificates or game-runtime tests.

## Baseline and handoff

`research/BASELINE_AUDIT.json` pins live `main` at `e47832b` and resolves the absent `dlva/current` reference. The V3 native build is preserved. The designated older V8 ZIP was independently checked for size, SHA-256 and CRC. All 93 actors and 547 unique assignments agree with its placement fixture, without historical certification. `editor-baseline/` remains the unchanged dated V8 supplement; its original task/unmapped counts are historical evidence, not current totals.

`integration-review.json` preserves the prior original-workbook/legacy comparison. RQ-0013 remains historical queue text and does not invalidate that later audit. `import-receipt.json` records this release's import.

For **Map**, new undated locators are research leads. Existing owners, slots, RGB values and coordinates are preserved. Caddo/Wichita labels and the Timucua–Mayaimi association need local review. For **Personalities**, nine new phases describe particular contexts; local political actors and dated rulers still need research before implementation. Blank fields are unknown. No AI profiles, algorithms, runtime scripts or game-runtime tests are included.

Summer 1180 remains an editor fixture. The four January 1 dates are research views, not locked campaign starts. Content/event support policy is separate from the 1000–1799 registry interval; see `config/campaign-bookmarks.json`. Formation and dissolution are never forced by a date. Chats do not synchronize automatically; transfer the branch/PR or versioned exports explicitly.

## Coordinated registry/personality research

The delivered research packet reports combined scope; this hub has not independently
read that live assignment. Follow [the coordinated research scope](../docs/FACTION_REGISTRY_PERSONALITY_WORKSTREAM.md)
for the joint evidence queue and separate research/profile/native contracts.
The existing Map, Personalities and Faction Registry owner registrations remain;
no new combined chat, automatic synchronization or dispatch is implied.

## English display view in the naming candidate

`faction-display-view.json` is a separate presentation layer with 366 stable research IDs and attributed editor links. Reviewed basic/formal English values are scoped to the existing editing fixture, not all historical starts. The canonical research datasets, historical alternate names, source references and dated classifications remain unchanged. Legacy native/roster display text is retained as explicitly unverified search compatibility in `config/faction-display-names.json`, not historical official-name evidence. See `docs/FACTION-NAMING-REVIEW.md` and the unresolved-title review CSV.
