# DLVA 1180 region ownership pass
6 December 2026 | Existing MSI Imperial sandbox | Read-only on the playable install

## Ownership coverage
- 950 opening settlements; all 950 have exactly one opening owner, one recognized region definition and one city marker. All opening owner IDs exist in the 187-ID faction registry.
- 585 settlements are held by 156 named factions; 365 are held by Independents (38.4%). Independents are an explicit owner, not missing data.
- Of 1,053 region definitions, 98 have no pixels in the active 3,400 x 1,540 ownership raster, and five are coloured, intentionally cityless backdrop regions. Neither group contains an opening settlement. Do not assign these by interpreting missing colour as a political decision.
- The palette has no duplicate region colours or unaccounted land colours; 950 black city and 540 white port pixels each touch exactly one declared map region by four-way adjacency. This is a structural check, not validation of passability, routing, or border history.
- Use the live English labels, not internal tokens, to identify places. For example, Riga_Province is Drohiczyn/Podlasie, not Baltic Riga. Maine_Province is Nantes/Nantais, while Suidinum_Province is Le Mans/Maine. No transfer on the basis of the misleading tokens.

## Review decisions
| Case | Decision | Why or next gate |
|---|---|---|
| Jiroft | Stage Hormuz to Kerman Seljuks, not installed | Historical evidence distinguishes Kerman's inland Jiroft from the Hormuz trading port. The separate candidate moves the intact settlement and relocates only its existing non-leader Hormuzi general to an empty sampled friendly tile at 3294,702. Preserve both capital orders. Need a historically appropriate Kerman-side starting garrison, the source owner's claim, and fresh Kerman/Hormuz runtime checks before joining. |
| Trieste | Flag Venetian direct rule; hold | Charters and later pact point to local episcopal authority, not direct Venetian rule in 1180. Venice's opening doge and senior cleric share the city marker, and a Venetian heir sits next to it. Resolve actor placement and the choice of local proxy before any transfer. |
| Narragansett and Mahican | Flag separate local identities; hold | Currently an explicit Abenaki gameplay grouping, not a missing owner. Separate local communities are supported by tribal sources, but the opening has no matching standalone native owners. Both tiles also have Abenaki placeholder commanders; changing the owner alone would strand them. Decide local proxy versus distinct factions, then reconcile leaders and territory goals. |
| Butana and Wad Medani | Keep Independents | Earlier Makuria proposals were superseded by Claude's later map review assigning the historical question to Alodia rather than Makuria. Do not reapply the old transfers in the absence of an admitted Alodia owner. |
| Maris and Potano | Hold old transfers | Two earlier placements reference region IDs absent from this receiver. Resolve old-to-current geography rather than resurrecting or guessing equivalent IDs. |
| Shetland and 9 prior later map-pass transfers | Keep current | Shetland already opens under Norway. All nine later owner-map moves match the current setup. |
| Balkh and Koknese | Keep current for now | Existing models use named overlord proxies; distinguish tributary relationships from direct crown administration in later design. |

Sources for review: [Kerman political chronology](https://www.iranicaonline.org/articles/kerman-05-islamic-conquest/), [Jiroft and Malik Dinar chronology](https://www.iranicaonline.org/articles/dinar-malek/), [Hormuz political history](https://www.iranicaonline.org/articles/hormuz-ii/), [Trieste charter-based research](https://kronika.zzds.si/index.php/kronika/en/article/view/721), [Narragansett Indian Tribe](https://narragansettindiannation.org/), [Mohican Nation territory sheet](https://mohican-nsn.gov/wp-content/uploads/2025/07/smc_infosheet.pdf).

## Contents and acceptance gates
- REGION-OWNERSHIP.csv: all 1,053 native region definitions, exact keys, English display names, owners, pixel/marker counts and coordinates.
- OWNERSHIP-BASELINE.json: checks, source fingerprints, counts and precise exceptions.
- CLAUDE-OWNERSHIP-COMPARISON.csv: earlier movement evidence, with repeated staging receipts recorded separately.
- JIROFT-OWNERSHIP-REVIEW.diff and JIROFT-CANDIDATE-RECEIPT.json: exact bounded, reversible review only; not a patch to apply unattended.

Live campaign fingerprint f3a1e185fab0fd033c24f569c2db98e578a6220c9a4583aad9f0bf61e5f4178d. Local GitHub Main checkpoint 1bce76fa19d85157ad148284a803ee1ee5e90bb1 is a separate authoring source, not the live scenario. Nothing was installed or published. No map paint, terrain, port, save, version, cutline, or gameplay runtime change. Fresh runtime qualification and a deeper historical review of the Independents queue remain open.
