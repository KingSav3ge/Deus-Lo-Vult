# Structural seat census

Source review on Alpha 1.14 commit `a75606ad37b6bacf5382d691c06d0d5a9691d5fb`, tree `2b2ea2e9473003699ca5ab83058390ebf110feec`. [CENSUS.csv](CENSUS.csv) contains one row for each of the 1,618 active stable IDs, ordered numerically. Of 1,879 crosswalk rows, 261 are inactive and excluded. The five active rows with a `wasteland` seat placeholder remain in the census under distinct region keys.

| Mechanical class | Rows | Source-review handling |
| --- | ---: | --- |
| Present in both scenes, agreeing explicit carriers | 459 | No structural follow-up from this census |
| Imperial explicit `slave`, crosswalk unset, Editing absent | 1,152 | Keep this structural pattern out of the exception queue |
| Named owner and Imperial seat, Editing absent | 2 | Check intentional Editing coverage for 620 (Kairouan) and 622 (Tunis) before any subsequent proposal |
| Active wasteland record, absent in both scenes | 5 | Keep the stable IDs. The repeated seat placeholder is expected |

Imperial contains 1,613 settlement blocks and Editing contains 459. There are zero pairwise conflicts between explicit owner carriers. The census uses `ABSENT` for no parsed settlement block, `UNSET` for an empty crosswalk owner, `EXPLICIT_SLAVE` for the literal `slave`, and `NAMED_OWNER` for other literal tokens. Empty owner columns require reading the state column. `owner_conflicts` compares only the explicit tokens present in each pair. A missing scene block or unset crosswalk carrier is handled by the separate coverage or binding priority.

The join uses the exact crosswalk region key because each scene settlement records a region rather than an independent seat identifier. The seat key comes from the crosswalk. The pinned parser masks semicolon comments, recognizes balanced city/castle settlement blocks with bare region, level and population fields, and reads the preceding faction section. The census separately validates scene identity, faction headers, unique stable IDs and region keys, and active seat keys. It refuses unresolved scene regions, duplicate or case-aliased identities, and unsupported faction headers that could otherwise inherit a previous owner. These checks describe the two pinned source scenes. They do not establish runtime loading, historical authority, geography, or the intent behind an Editing omission.

The row set is operational triage across the full active crosswalk. Existing historical dockets are outside this count. No scenario correction or owner proposal is made. Native status is `NOT_RUN`.

Run from a receiver containing the pinned baseline and the five-file add-only proposal. Python standard library and Git suffice.

```sh
d=reports/dlva-cycle15/systems-seat-census-v1
python3 -I -S -B "$d/census.py" --repo . --check
python3 -I -S -B -m unittest discover -s "$d" -p test_census.py -v
```

The verifier reads six pinned source objects and compares them to working bytes, verifies the three selected provider routes, and reproduces both output files. The standalone inverse removes only the five proposed files.
