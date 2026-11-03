# Ometepe and Rincón cropped-map component

This is a deterministic source component for the 3400 x 1540 cropped map. It
restores seven Ometepe island cells and refines seven surrounding Rincón relief
nodes. It does not install a complete mod or change Main's active `data/` tree.

`development/map-85pct/components/ometepe-rincon-v1.json` contains six bounded
byte ledgers and the single crosswalk-field operation. The portable consumer is
`tools/build_ometepe_rincon_component.py`. It accepts only the pinned `r13-source`
or `runtime47` receiver. The latter composes the terrain change while preserving
the five tested town repairs and all 2,247 current town/port platforms.

Main's active grid is still 4080 x 2040, with 8161 x 4081 height nodes. This
component requires 3400 x 1540, with 6801 x 3081 nodes. Main's carrier 1254 has
214 cells, whereas the component requires 156 before its single-field change to
163. These are rejection conditions; do not resample the patch or copy its old
whole-file postimages into Main.

Default execution verifies exact selected inputs and composed hashes without
creating native files. Replace the example paths with the intended pinned
receiver and an unused directory outside that receiver:

```text
python -B tools/build_ometepe_rincon_component.py --source C:/path/to/pinned-runtime --profile runtime47
python -B tools/build_ometepe_rincon_component.py --source C:/path/to/pinned-runtime --profile runtime47 --output-new C:/path/to/new-component
python -B -m unittest discover -s tests -p test_ometepe_rincon_component.py
```

Use `--profile r13-source` for the exact original cropped-source receiver.
Materialization rehashes all seven actual output files. It must target a new
isolated directory; there is no in-place installation or executable-launch
mode. Its seven outputs are six map layers plus the field-edited crosswalk,
not a runnable game. Late failures leave partial output for inspection and
return failure; do not reuse that directory. Later edits to either receiver
must be reconciled and repinned before use.

The native deltas are seven region cells, 26 ground nodes, 26 climate nodes,
33 paired HGT/height-image nodes and 36 roughness samples. Only carrier 1254's
`candidate_tiles` value changes in the crosswalk; all other bytes remain exact.
The 66-pixel Guanacaste optimization, town retirements, resource proposals and
other environment batches are excluded.

Ometepe's outline comes from the pinned Natural Earth 1:10m Lake Nicaragua hole.
Six cell centres lie inside it; a seventh connector has 41.796875 percent polygon
coverage at independent 16 x 16 sampling. The resulting island is connected and
does not create a mainland bridge. Public Terrarium heights are generalized
modern geographic evidence, not exact 1180 shoreline, canopy or eruption data.
Rincón's existing town platform is preserved; the changes surround it.

Carrier 1254 (`Tepan_Milli_province`) is a technical geography association. Its
inherited name, dated island affiliation, native lake access, rendering and
movement remain unqualified. Source admission does not clear the proven runtime's
existing duplicate-port/internal-border assertions or certify gameplay.

The independent review verified all six postimages, exact streaming inverses,
all 161 ledger spans and complete local roughness support. Its 33 admission
checks include composition with the tested Runtime47 repairs. No editor/game
test or live runtime change was performed for this component.

The receiving check then passed 23 regressions, both real receiver preflights,
and one actual seven-file materialization with independent full output readback.
The first raw-source preflight correctly rejected an erroneous expected
crosswalk hash before creating output. Its corrected pin was independently
computed from the exact single-field token replacement; the failure is preserved
in [the admission record](../reports/coordinator/ometepe-rincon-20261103/ADMISSION.json).

Sources and required attribution:

- [Natural Earth lakes](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-lakes/)
  and the [pinned vector source](https://raw.githubusercontent.com/nvkelso/natural-earth-vector/693f11422f4e08d2da4566b854dda53eb7c39fb3/geojson/ne_10m_lakes.geojson).
- [Terrain Tiles source and attribution](https://registry.opendata.aws/terrain-tiles/).
- [IUGS Ometepe geology](https://iugs-geoheritage.org/geoheritage_sites/isla-de-ometepe-quaternary-volcanoes-in-the-lake-nicaragua-sedimentary-basin/)
  and [UNESCO habitat context](https://www.unesco.org/en/mab/ometepe-island/).
- [Smithsonian Rincón de la Vieja](https://volcano.si.edu/volcano.cfm?vn=345020).

Global GMTED2010 and SRTM terrain data are courtesy of the U.S. Geological Survey.
The existing [provider notices](../GEOGRAPHY-SOURCES.md) remain part of the source
distribution. No external media or terrain payload download is needed by this
consumer.

The reviewed terrain work and native-test profile remain separate. The creator
repair is implemented by `tools/build_runtime_region_creators.py`; its real replay
reproduces all 489 corrected creator tokens. The five town moves and 22 paired
height repairs are published as small reversible ledgers under
`reports/coordinator/runtime-native-r13-20261102/`. Those repaired native files
remain in the separately tested Runtime47, not Main's active map. There is not
yet a complete portable builder that promotes the full R13 map and runtime into
Main. This component deliberately does not manufacture that broader admission.
