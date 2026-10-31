# Deus Lo Vult: Ascendance — Source Edition 2026.10.30.3

> **Unreleased source integration candidate.** This branch combines accepted dependency and campaign work for review. The `.3` build metadata and download remain the inherited baseline distribution. See [candidate scope, exact pins and qualification limits](integration/coordinator/SOURCE-CANDIDATE-20261031.md). Native readiness remains blocked.

**`main` is the authoritative combined source.** The former `dlva/current` reference is obsolete: its consolidated content is present in the baseline `e47832befd58fa5f21b938829d6bb6ac248d935d`, and the branch is absent from the verified remote refs. Owner branches are reviewed inputs to combined editions, not alternative installation roots.

**[Download the current combined DLVA ZIP](https://github.com/KingSav3ge/Deus-Lo-Vult/blob/main/downloads/dlv-ascendance-current.zip?raw=true)** · [SHA-256](downloads/dlv-ascendance-current.zip.sha256) · [Editor instructions](OPEN-IN-EDITOR.txt) · [M2EX target](INSTALL-M2EX.txt)

This edition is prepared as a **source/editor checkpoint** (`source_editor_checkpoint`). Candidate preparation, qualification and publication are separate; the actual outcomes are recorded in [CURRENT-BUILD.json](CURRENT-BUILD.json) and the [coordination record](config/dlva-coordination.json). Read the matching archive receipt and validation report before using a downloaded build; a branch name alone does not identify tested bytes. See the [combined build policy](docs/BUILD_VERSION_POLICY.md).

The ZIP extracts into `dlv_ascendance/` and contains native files. Open its `data/` folder in Campaign Editor and select `Ascendance_Editing`. GitHub's generic Code → Download ZIP can contain LFS pointers for loose TGA/HGT files; use the named current ZIP or hydrate the checkout. An editor opening or portable validation pass does not establish gameplay readiness.

The current source includes a separately audited one-pixel river-source repair after the original runtime map corrections. **No native editor/game test has run on this successor.** The predecessor compiled a map cache and reached faction selection, then crashed on Castile campaign start in `WORLD::determine_faction_status`. Those observations belong to the predecessor. Campaign start, battle, movement, end-turn and save/reload gates remain open. The provisional [runtime overlay](runtime-overlay/README.md) remains separate from the canonical editor fixture; no runnable 1.0 or certified historical bookmark is claimed.

| Current content | Count |
| --- | ---: |
| Region canvas | 4080 × 2040 |
| Native data files | 391 |
| Region definitions / visible IDs | 1874 / 1848 |
| Town markers / assigned towns | 1844 / 547 |
| Physical port markers | 625 |
| Faction entries, including rebels | 93 |
| AI profiles | 109 |
| Registered religions | 12 |
| Guilds / accepted guild triggers | 19 / 310 |
| Geographic catalogue rows | 551 |
| Historical research records / formation designs | 366 / 33 |
| Historical behavioural phases / sources | 42 / 110 |

## Included owner deliveries

- Map commit `44f92c752120861f9bbd288d551dd012f3271d72`: a white river-source marker for the disconnected 42-pixel component, exact reversible successor proof, and terrain/passage audits. The original routing fixes, 625 ports, physical-access mask, region identities and 547 assignments remain intact. See [map handoff](docs/MAP_REFINEMENT_HANDOFF.md).
- Registry commit `cef2bb9f8f4bbf00bd6f99474f18adadba3f08dd`: registry **0.3.0**, 366 research records, 42 contextual phases, 33 formation designs and 110 sources. The added communities and institutions are research identities, not automatic engine factions, ownership assignments or implemented AI behaviour.
- Personalities commit `6e8fdf2c19b95cc04fa11e03b5b51ffd356e601d`: current-source matrix generation and reconciliation. The combined matrix is regenerated against the integrated registry; its receipt identifies actual inputs. Existing 109 personality profiles and native AI behaviour remain unchanged. Workbook edits are not imported as game behaviour.
- Systems/QA: combined metadata, workstream coordination, package qualification and the bounded faction-status investigation. [Coordinator instructions](docs/COORDINATOR.md) and [machine-readable state](config/dlva-coordination.json) record exact accepted inputs, current checks and remaining gates.

Edition **2026.10.30.3** integrates two reviewed evidence deliveries from the
published `72bd500173a0ba7ca828a62d027c1e27ee9acbf6` baseline:

- Personalities audit `e16ed496a463e29e4d52300af93864e04ae24d8a`: a 93-actor lifecycle/leadership inventory, audit tools and regressions. The provisional scenario has 65 named starting leaders and zero explicit heirs. Forty-six existing canonical-to-overlay differences remove `spawned_on_event`; this edition does not introduce or reverse those differences. Neither observation identifies the campaign-start crash cause.
- Registry/personality research `777d7b329a28422d88441251d47478ea250bd281`: fifteen correspondence rows across thirteen empty actors, followed by five field-scoped Kyiv/Armenia claims and five packet-local `DIR` sources. The Kyiv chronology contradiction and Armenian narrative/access limits remain unresolved. Packet sources are not additions to the canonical 110-source registry.

Current audit and dependent matrix exports are regenerated against the combined
source, with input fingerprints and historical owner evidence retained. Final
portable/package results belong to the [qualification receipt](reports/coordinator/qualification.json),
not this preparation summary. All 391 native files, 109 profiles, canonical
registry 0.3.0 and the 41-file default overlay remain unchanged. The existing
runtime preflight, installation identity collector and external 27-actor
dormant-declaration experiment remain diagnostic tools, not native fixes. See
the [native test handoff](docs/FACTION_STATUS_TEST_HANDOFF.md).

The new delivery reports combined registry/personality responsibility. This hub
has not independently read that live chat assignment; the three existing owner
registrations remain in place. [Coordinated research scope](docs/FACTION_REGISTRY_PERSONALITY_WORKSTREAM.md)
describes the evidence queue without inventing a new owner chat. The separate
WorldWard Studio documentation-only commit `12cf0d8217a851d5da715f80b6c6c0a5d8e4fb8e`
is not selected for this DLVA edition; its branch and plugin work are preserved.

Native religion/guild integration from `a8edf36e4d43105b7ed0c7ecd5c18440bd3407c8` is already included: twelve religions, seven generated icons, 42 approved proportional normalizations, nineteen guilds and 310 accepted triggers. Do not rerun an older V8 migration over the current map. Conflicting donor definitions, unported scripts and unresolved assets remain explicit integration work.

[Original branch reconciliation](reports/consolidation/branch-audit.json) retains the earlier eight-branch audit with its historical names and hashes. It is not a current remote-branch inventory. Earlier native-source and package receipts retain their original test identities.

## Windows M2EX target

The user-designated installation is `C:\Users\ian_c\Desktop\Build M2EX DLVA\Medieval II Total War EX\mods\dlv_ascendance`.

The predecessor's Rocc structural scaffold was replaced locally with a reversible backup; its gameplay and art were not adopted. The inspected Oct 5 2026 M2EX build compiled the predecessor map and reached faction selection before the faction-status crash. The original executable and the separately approved stack-reserve copy are not redistributed. See [runtime evidence](docs/RUNTIME_VALIDATION.md). A cache rebuilt from the exact successor rasters and new native evidence are required; an old `.rwm` does not qualify this edition.

## Source layout and verification

- `data/`: the one canonical native editor source tree, sealed by [CURRENT-BUILD.json](CURRENT-BUILD.json).
- `historical-registry/`, `Ascendance_AI/`: research, personality source and matrix outputs.
- `downloads/dlv-ascendance-current.zip`: one current combined distributable, with external integrity sidecars.
- `runtime-overlay/`: declared provisional runtime adapters and donor-input hashes; separate from the editor fixture.
- `validation/runtime-map-compatibility/`: original reversible routing and marker corrections.
- `validation/map-refinement-v1/`: successor source-marker proof and physical/passage audit inputs.
- `reference-only/`, `regional-maps/`, `integration/`, `reports/`: scoped historical evidence, attribution and integration work; previews are not native map input.

For an editable clone:

```sh
git lfs install
git clone --branch main https://github.com/KingSav3ge/Deus-Lo-Vult.git
cd Deus-Lo-Vult
git lfs pull
python -m pip install -r requirements-current.txt
python -B tools/verify_current.py --archive
```

For an extracted named current ZIP, run `python -B tools/verify_current.py` without `--archive`. Other documented portable checks are:

```sh
python -B tools/verify_runtime_map.py
python -B tools/audit_physical_refinement.py
python -B tools/verify_map_refinement.py
python -B tools/verify_runtime_source.py
python -B tools/verify_ai_lifecycle.py
python -B tools/verify_research_packets.py
python -B verify_download.py --candidate .
```

These commands do not launch an editor or the game. [Current validation](reports/current-build-validation.json) records the executed package checks; historical reports are not substitute passes for changed source. Repack with `python -B tools/package_current.py` in an isolated candidate root, retaining the previous usable ZIP until its replacement qualifies. Extract the replacement into a clean temporary directory and run the nonarchive verifier there before publication.

## Campaign scope and workstreams

Summer 1180 remains an editing fixture. Playable bookmarks are provisional and require researched starting conditions, not relabelled placement data. Major content support runs through 1780 and minimal event support through January 1, 1800; intended continuation and the distant technical endpoint are not verified unlimited calendar behaviour.

See [project handoff](docs/DLVA_PROJECT_HANDOFF.md), [development status](docs/DEVELOPMENT_STATUS.md), [bookmark policy](config/campaign-bookmarks.json), [remaining work](REMAINING-WORK.md), [geographic credits](GEOGRAPHIC-DATA-CREDITS.md) and [source limitations](GEOGRAPHY-SOURCES.md). Workstream chats exchange exact commits or versioned handoffs; they do not automatically synchronize.
