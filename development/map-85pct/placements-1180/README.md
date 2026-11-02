# 1180 capital placement amendment — R9

The latest isolated placement review is `85pct-r9-density105-capitals1180-v1`, manifest `0c71020d949f4a769cbb376ee664ba55fc3cf2cd11e55b62228b267830c581dd`. It uses unchanged R8 geometry and moves two already-owned complete settlement blocks to the first position: Byzantium from Skopje286 to Constantinople284, and Sicily from Reggio140 to Palermo133. Ownership, every actor/unit/coordinate, all other faction bytes and rasters remain unchanged. This is the 1180 summer fixture; it does not implement nine playable bookmarks.

The existing editor0.35.4 loaded the actual R9 trial and displayed both corrected capitals. All391 native files remained exact after UI checks. Independent assembled QA passed39 checks. The 3D resource fallback/water striping and native campaign, navigation, turn-cycle, save/reload and battle gates remain unqualified. HRE and Ayyubid capital conventions remain held. [Current qualification](CURRENT-QUALIFICATION.json), [observed editor evidence](EDITOR-VALIDATION.json), and [historical decisions](history/DECISIONS.json) distinguish these outcomes.

On Ian's MSI, open `C:\Users\ian_c\Documents\DLVA\Placement-Review-R9\Deus_Lo_Vult_Ascendance\data` with campaign `Ascendance_Editing`. R8 and the existing Steam build are preserved. Main's active native data is unchanged by this source-only package.

## Reproduce the small amendment

The portable replayer requires the exact R8 parent manifest `d17fa8c016da9c4f0616c450527d99cf52f4ad20e6d1d0f132b48e41e8d28fcd` and three scene preimages. It validates every input, full-block permutation, exact output and inverse before optional writes. Default operation writes nothing; optional output must be a new, disjoint folder and contains only three derived scenes. It is not a full candidate builder, in-place installer or game launcher.

```text
python -B replay_capital_order.py --parent-root <exact-R8-folder>
python -B replay_capital_order.py --parent-root <exact-R8-folder> --output-root <new-sibling-folder>
```

For the complete25-test scoped replay, set `DLVA_R8_PARENT_ROOT` to that exact parent and `DLVA_R9_REFERENCE_ROOT` to the frozen R9 folder, then run the supplied test file. Without the real parent, the integration class is explicitly skipped; nine synthetic tests alone are not the complete qualification. The final staged code passed all25 tests with zero skips. [File index](FILES.json) binds the exact staged bytes; JSON evidence is stored without newline normalization so frozen hashes remain valid. Historical conditional/pending statuses in frozen constructor records are preserved; the separate current qualification records later admission and actual observations.
