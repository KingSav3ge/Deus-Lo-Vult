# Deus Lo Vult: Ascendance — V8

This branch contains the current **V8 editor checkpoint**. Earlier source-archive parts and the separate AI overlay have been removed from the current tree; Git history retains the previous layout.

**[Download the editor-ready V8 ZIP](https://github.com/KingSav3ge/Deus-Lo-Vult/blob/main/downloads/ascendance-geography-factions-v8.zip?raw=true)** · [SHA-256](downloads/ascendance-geography-factions-v8.zip.sha256) · [Opening instructions](OPEN-IN-EDITOR.txt)

Download the ZIP using the link above, extract it into a new folder, browse to its `data` folder in Campaign Editor 0.35.4, and select `Ascendance_Editing`. No updater or old mod folder is required. The editable files are also available in a Git LFS checkout of this repository's `data/` directory.

**Use the named standalone ZIP above.** The green Code → Download ZIP source archive can contain Git LFS text placeholders where map images should be. The editor reports these as `unsupported TGA (type 114, 103 bpp)`. The standalone ZIP contains the actual images and is stored as a regular Git file, so downloading it needs no Git LFS installation or scripts. A newly downloaded source archive also includes this real ZIP in `downloads/`; extract that ZIP into a separate folder and open its `data` directory. Older source archives may contain a placeholder for the ZIP too, so use a fresh download.

This is an editor placement dataset. A complete playable campaign, Windows/M2EX loading and movement balance still need runtime testing.

| Current V8 content | Count |
| --- | ---: |
| Canvas | 2762 × 1520 |
| Faction entries, including the technical rebel entry | 93 |
| Custom personality profiles | 109 |
| Region definitions | 1803 |
| City markers | 1781 |
| Assigned regions | 547 |
| Physical ports | 608 |
| Geographic districts in the new catalogue | 482 |

Hawaii, restored northern North America/Alaska and Greenland, California/Baja coast repairs, coastal water-depth bands, and elevation/climate guidance are included. All 121 supplied Europe/Africa districts provide part of the boundary foundation. Most new geographic districts still await researched political assignments. The default map now includes two unassigned Ife/Benin cores within the existing Gold Coast/Bight 07 district; all 547 scenario assignments and every original town/port affiliation are preserved.

## Systems integration candidate

The `integration/reconciliation-v2` branch also supplies a [separate systems candidate](downloads/ascendance-systems-integration-v1.zip?raw=true): native guild integration, twelve registered religions and seven generated 24-bit TGA symbols. Its six added religions preserve V8's original slot order. Forty-two inherited 95% population distributions were normalized to 100% with user approval.

The candidate retains the approved map geometry, all 93 faction identities, 547 ownership assignments and installed personalities. Its 12-religion setup requires M2EX; Windows/game runtime and UI capacity tests remain outstanding. The default `data/` tree and V8 download on `main` remain the published editor checkpoint. See [integration details and reproduction](integration/reconciliation-v2/README.md).

## Calendar and development scope

The current editor fixture starts in summer 1180; final playable campaign bookmarks remain provisional. Major content work runs through **1780**, with minimal event support scoped through **January 1, 1800**. Play is intended to continue beyond those dates. `end_date 9999 winter` is a distant technical placeholder, not verified unlimited engine behavior. The support policy does not mean every historical event is already implemented.

The registry dates 1000/1180/1320/1548 are research snapshots, not fixed starts. Candidate event anchors include the Norman invasion, First Crusade, Western Schism and Fall of Constantinople; none is selected yet. See [bookmark policy](config/campaign-bookmarks.json).

See [campaign policy](CAMPAIGN-SUPPORT-POLICY.json), [V8 changes](CHANGES-v8.md), [remaining work](REMAINING-WORK.md), and [current systems handoff](docs/DLVA_PROJECT_HANDOFF.md).

## Where current files live

- `data/`: active V8 editor/mod data; current files from the validated V8 Ife/Benin core revision.
- `Ascendance_AI/`: current personality definitions, mappings, builder and offline validator.
- `historical-registry/`: current registry JSON, crosswalk, research snapshots, workbook and formation designs.
- `FACTION-ROSTER.csv`, `FACTION-ROSTER-WITH-HISTORY.csv`, `NEW-GEOGRAPHIC-REGIONS.csv`: current editor catalogues.
- `HISTORICAL-FACTION-REGISTRY.csv`, `FORMATION-EVENTS.csv`: 351 research entries and 33 formation designs; these are not implemented faction/event counts.
- `reference-only/current-v8/`: current geography ledgers, references and previews.
- `validation/` and `reports/`: validation evidence, with the original source-package archive check explicitly named.
- `downloads/`: one current standalone V8 package and its integrity metadata.

## Historical registry 0.2.0

The latest [registry workbook](historical-registry/DLVA_Historical_Registry_v0.2.0.xlsx) and exports contain 351 research records, 33 behavioural phases and 89 sources. All 330 prior IDs are retained. Sixty-four records have partial field review; no whole entry is certified as fully verified. These research updates leave V8 placements and personalities unchanged. See [registry scope and formats](historical-registry/README.md).

## Integrated V8 workstream handoffs

- [Editor identity baseline](historical-registry/editor-baseline/README.txt): 93 actors, 104 historical links, 21 unmapped nontechnical actors and 33 research tasks. The worldwide historical registry remains at version 0.2.0 with all 351 IDs.
- [Personality matrix workbook](Ascendance_AI/matrix/Ascendance_V8_Personality_Matrix.xlsx): 93 actor entries, 109 profiles, current holdings and 8,556 directed preferences. These are existing settings and research exports; spreadsheet edits do not change gameplay.
- [Ife/Benin map integration](reference-only/current-v8/ducal-core-review/README.md): two unassigned editing districts, 1,358 changed pixels, physical terrain and ownership preserved. These internal geographic lines are provisional, not certified historical borders.

All three packets were checked against the same pinned V8 baseline. The user selected the verified core proposal as the default map. [Independent integration audit](validation/workstream-handoffs-integration.json): 58 checks passed.

## Development workstreams

| Workstream | Design conversation |
| --- | --- |
| AI personalities | [Personality development](https://chatgpt.com/s/cx_6ae34f9af4148191ae4aab3ecc821b57) |
| Map regions | [Region development](https://chatgpt.com/s/cx_6ae34faf93588191bea0348703c9f68e) |
| Faction registry | [Registry development](https://chatgpt.com/share/6ae35068-be4c-83e9-a516-ea6891a90785) |

Systems implementation, integration and QA use the contracts in [the project handoff](docs/DLVA_PROJECT_HANDOFF.md). Conversations exchange versioned files or commits; they do not automatically synchronize. `support` remains the reference-source branch; the current editable checkpoint is on `main`.

## Clone and verify

Map layers use Git LFS; the standalone download is a regular ZIP file. For an editable clone:

```sh
git lfs install
git clone https://github.com/KingSav3ge/Deus-Lo-Vult.git
cd Deus-Lo-Vult
git lfs pull
python tools/verify_v8.py
```

Use the standalone package above when opening a downloaded folder directly. A source archive or checkout containing LFS pointers is not an editor-ready set of map images.

The original source V8 dataset passed 40 offline data checks and its original package passed 16 archive checks; those reports describe the pre-split baseline. The current map revision and reference handoffs passed 58 independent integration checks. The repository verifier checks the current file inventory, active-data hashes, catalogues, personalities, policy and current standalone package. Offline results do not establish game-engine compatibility. Geography attribution and limitations are in [GEOGRAPHY-SOURCES.md](GEOGRAPHY-SOURCES.md).
