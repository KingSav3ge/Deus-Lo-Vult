> Historical integration baseline. The accepted native module is included in the current combined V3-successor data on `main`. Historical reproduction below retains its original branch and baseline scope. Use [the current download](../../downloads/dlv-ascendance-current.zip?raw=true). Reproduction below requires its pinned V8 source; do not apply it over the current map.

# DLVA systems integration — first native candidate

This starts the broader systems integration requested by the user. It builds a separate, complete editor folder from the approved V8 map and the pinned DLV/BB reconciliation collection. The default native `data/` tree in this branch remains the V8 editor baseline; the systems changes are in the separate candidate ZIP.

[Download the systems candidate](../../downloads/ascendance-systems-integration-v1.zip?raw=true). Extract into a new folder, open its `data` folder in Campaign Editor and select `Ascendance_Editing`. No patch script or previous installation is needed to open the candidate.

## Implemented in the candidate

- Three new smithing chains: axesmiths, spearsmiths and macesmiths. All original building bytes are retained; 27 English localization keys are added.
- Nineteen native guild definitions and 310 trigger programs whose unit, building, guild, faction and culture references resolve against the retained V8 definitions. Fourteen programs remain quarantined with their exact source text and missing references.
- Six native religion additions: `shia`, `oriental`, `tengriism`, `spirit`, `sun` and `protestant`. The six existing religion indices stay in their original order. The twelve-entry lookup, localization, descriptor blocks and every base/campaign region religion line agree.
- Seven generated 16×16, RGB, 24-bit uncompressed TGA pips: the six additions plus the previously missing custom Judaism symbol. Master artwork, individual transparent PNGs and checksums are in `religion-art/`. No CK3 icon assets are copied.
- The donor Mongol temple chain now references the registered `tengriism` identity. Its existing localization remains available. The `00_tengrism.txt` upload is CK3-style design evidence; its doctrine programs are not executed or installed in M2TW.
- Forty-two inherited 95% religion distributions are normalized to integer percentages totalling 100, using largest-remainder rounding with source-order tie breaking. Before/after records and explicit approval are preserved. This is an arithmetic repair, not independent historical certification.

The candidate contains 386 native files and 120 building chains. Map geometry, 1,803 region identities, original city/port locations, all 93 faction identities, all 547 scenario ownership assignments, character/scenario payloads and installed AI XML are preserved. Region-definition changes are limited to missing zero-share entries and the 42 approved arithmetic repairs. Existing faction religions remain unchanged. Existing nonzero spirit/sun values are retained; adding a religion does not schedule a historical conversion.

The legacy `spirit` and `sun` identifiers are technical groupings, not claims of one universal Indigenous religion or polity. Their dated historical interpretation still needs the registry/map workstreams.

## Validation and runtime boundary

31 regression/import tests and 30 independent native candidate checks pass. The released Campaign Editor 0.35.4 reader loads the map, 93 actors, 547 assignments, 120 building chains and all twelve religion names. Every generated pip has the required true-colour TGA header and a matching descriptor path. All 1,803 region religion totals now equal 100. The package builder verifies archive CRC and the bytes of every member.

**This twelve-religion candidate requires M2EX with expanded religion-slot support.** The original executable's documented limit is nine. The exact installed M2EX build, Windows editor UI, pip display, guild offers, recruitment, campaign start, end turns and save/reload still need runtime validation. Remaining inherited demographics are editing data, not certified starting conditions. No source ZIP, executable or uploaded script is executed.

## Wider integration queues

`reports/definition-deltas.csv` and JSON catalogue exact record identities, new entries and conflicting alternatives. V8 wins shared-record conflicts in this first pass. Pending additions include 21 units, 52 mounts, 137 traits and one ancillary. Additional trait/ancillary triggers are inventoried separately; repeated baseline identities are explicitly retained.

The copied donor dependency/audio reports describe the donor's flat merged collection, not unresolved counts in this candidate. That collection reports 1,652 unresolved reference occurrences across 265 identities, 38 overlapping sound-selector pairs and 202 selected-record alternatives. Its selected campaign script omits 1,591 of 2,361 distinct source programs. These require semantic/counter, asset-path and namespace work; they are not appended to the V8 campaign script.

The donor campaign's 55 actors and 1,423 assignments cannot replace V8's 93-actor world. Five donor actor tokens need explicit identity mapping (`jerusalem`, `kievan_rus`, `lithuania`, `novgorod`, `teutonic_order`), and 935 of its assigned region IDs are outside the current V8 definition set. No geographical alias is inferred from a shared name or coordinate.

## Map-fix coordination

The user-designated active map-fix conversation is https://chatgpt.com/s/cx_6ae3b0dd70f48191b70e004bf2c117e0. No conversation content is imported or synchronized automatically. The candidate is pinned to V8 commit `13669aebd7b99c87789ab490dc3feceaf7f2c20b`.

A later map handoff needs native rasters, definitions, old/new region IDs and its baseline commit. The builder intentionally rejects a changed baseline. Integrate its geometry first, then review the baseline seal and rerun the religion migration against those definitions. Apply normalization only to still-incomplete inherited distributions; do not overwrite corrected populations or force 42 repairs onto a new map.

## Reproduce

The donor is the **data-and-reports** ZIP at [reconciliation commit 958aa017](https://github.com/KingSav3ge/Deus-Lo-Vult/tree/958aa017420c0b2eb6f09efd16f93a75dfc554f4/reference-only/reconciliation-v2). SHA256: `d840344da25c0c184df19519989e719d369e082bfb3bc2fe2aedfb95dea011d7`. Its checksum and CRC were independently verified here. The two larger binary/source ZIPs were not downloaded in this pass.

Supply a clean extracted copy of the current V8 baseline, the donor ZIP and the user-supplied `00_tengrism.txt`. Use a new output path:

```sh
python tools/build_systems_candidate.py --baseline /path/to/V8 --donor /path/to/M2EX_DLVA_data_and_reports_v2.zip --tengrism-reference /path/to/00_tengrism.txt --output /path/to/ascendance-systems-integration-v1
python /path/to/ascendance-systems-integration-v1/verify_candidate.py
python tools/package_systems_candidate.py /path/to/ascendance-systems-integration-v1 downloads/ascendance-systems-integration-v1.zip
```

The builders and standalone verifier use Python's standard library; the already-compiled generated TGA assets are inputs. `INTEGRATION-MANIFEST.json`, the reports and the source/art receipts record the exact changes. Do not install the donor's flat `merged/` folder.
