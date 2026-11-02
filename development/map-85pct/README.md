Latest dated placement review: **R9**, [1180 capital amendment](placements-1180/README.md), with actual editor load and corrected Palermo/Constantinople capital fields. Open the isolated `Placement-Review-R9/Deus_Lo_Vult_Ascendance/data` folder on MSI; the R8 geography parent and active Main/Steam data stay preserved. This is a source/editor review checkpoint; native runtime remains unrun.

# 85% map development checkpoint - R8

Revision `85pct-r8-density105-geo10` is a qualified offline source/editor trial. Main's active `data/` and the Steam deployment remain unchanged; this trial is not a complete playable runtime.

The selected folder is `C:\Users\ian_c\Documents\DLVA\Map-Review-R8\Deus_Lo_Vult_Ascendance`. Manifest `d17fa8c016da9c4f0616c450527d99cf52f4ad20e6d1d0f132b48e41e8d28fcd` pins all 391 real assets. Its source/template seed is `df4dc14ae6ed8f5c5d776c469e0fb3e9d609ce40`; source-only integration is against `2c7d5ea82321fcb7c7fc2d300f5cd0794e0bbf7b`. These are separate roles.

The geographic extent remains unchanged: 3468 x 1734 cells and 6937 x 3469 physical nodes. Active regions are 1848 -> 1743, towns 1844 -> 1739 and ports 625 -> 576. Britain remains 30 -> 22 mainland regions. The 105 retirements are progress toward intermediate density, not whole-map completion.

This increment folds Crocodilopolis684 into Fayyum573, Lycopolis700 into Asyut568 and Athribis860 into Cairo566. Fayyum retains its exact canonical settlement payload and adopts the existing684 town/port pair. Its displaced old573 site, both retired town/port records and all historical payloads remain recoverable. No population/building aggregation or invented campaign-date ownership is performed. Tanis/Mansura, Taranto/Brindisi and the full Calabria union remain held. Western Sicily is not included in R8.

All terrain/physical bytes are exact R7 copies, including platforms at now-secondary sites. No new terrain generation, coast, water, feature or crossing change occurs. The active573 profile is rebound to the existing684 site; all old profiles remain archived. Height encoding is verified by the prior full decode plus exact byte identity. That establishes source consistency, not engine navigation.

Apply the cumulative recipe only once to its pinned ORIGINAL native baseline. Never stack it onto an already merged/scaled candidate. Greek body replacements remain simultaneous rules; source573's site reassociation is explicit. Preserved locality aliases do not assert a precise medieval administrative frontier.

Qualification includes 391 hashes, 89 fully decoded TGAs, zero LFS pointers, 31 coordinate files, 342 explicit migration/evidence entries, three automatic secondary ledgers and 302 complete recovery payloads. Metadata QA passed 78 checks; assembled QA passed 13; the scoped name/launcher/placeholder/overlay contract passed 19. All 65 actors, 71 unit records, 27 corrected reserve flags and 179 review records remain preserved.

After saving existing editor work, use the trial's `Open-DLVA-Editor.cmd`, select its `data`, choose `Ascendance_Editing` and Load. Ian confirmed the editor saved and closed, then authorized testing. Actual R8 loading, English faction display, 2D map/terrain/rivers/coast/heights and the sampled Fayyum/Nile sites passed in editor0.35.4. The 3D preview opened but reported missing aerial/template resources and showed water striping; its quality is unqualified. Screenshots were captured inline; no standalone PNG export is claimed. Campaign compilation/start, movement/end-turn, save/reload and battle tests remain UNRUN. See `EDITOR-VALIDATION-20261102.json` for exact scope and evidence.

The global text-consumer inventory was rejected as "blocked by policy" and remains stopped. Nominated scenario/metadata checks establish no global closure. Nine intended starts remain authoring placeholders with 54 unknown official starting fields. Quarterly source tooling does not activate native calendar/loader/save behavior. R7 remains frozen and recoverable.
