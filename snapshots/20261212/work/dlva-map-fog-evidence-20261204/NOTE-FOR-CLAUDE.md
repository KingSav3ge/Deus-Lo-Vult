# DLVA 1180 campaign evidence for Claude

## Castile map fog

Ian captured this view on December 4, 2026 at 8:50:46 p.m. Atlantic (December 5 at 00:50:46 UTC), looking south across Toledo and Calatrava toward the Strait of Gibraltar.

In the screenshot, Toledo and Calatrava remain clear. Across the surrounding Iberian terrain, large flat grey-beige patches have hard, grid-aligned edges, with irregular strips of dark ground between them. Rivers, trees, mountains and settlement models remain visible through parts of the affected area. The image shows where the rendering breaks up. The explored state of each tile and the rendering cause are unknown.

The matching Steam run used M2EX development x64 `7c1e582c8` and `Deus_Lo_Vult_Ascendance_Beta_1180`. The log confirms the engine read `fog_of_war_shroud = cloudy` from `data/descr_caps_ex.txt`, rebuilt `map.rwm` before the front end, and then loaded that cache for the campaign. The screenshot was captured about 43 seconds after campaign module initialization. [Preserved log excerpt](M2EX-run-excerpt.txt)

To compare, open the 1180 Imperial campaign as Castile, frame Toledo and Calatrava with the southern coast in view, and capture the same zoom under the current shroud setting. Check tiles known to be unexplored and tiles explored but out of sight separately. Mark any follow-up screenshot with the engine build and the effective shroud value from its own log.

The [original PNG copy](DLVA-map-fog-Castile-2026-12-04.png) matches `Screenshot (109).png` byte for byte. SHA-256 `2a33daa0735898432ae696364d58f62b5dc2c534692c1727f597e07a726d805c`.

## Constantinople fog and recruitment

These three screenshots were captured later in the same M2EX process, after the Byzantine campaign opened. Times are Atlantic on December 4, 2026. The PNG copies match the originals byte for byte.

| Original | Time | What the screenshot shows |
|---|---|---|
| [Screenshot (110)](DLVA-Constantinople-fog-2026-12-04.png) | 8:57:18 p.m. | The view across the Bosporus shows a broad, soft fog transition over water, a stepped edge along the coast at upper right, and green trade-route lines extending into the shroud. Castile was captured with a different faction, location and camera view, so this is a visual comparison. |
| [Screenshot (111)](DLVA-Constantinople-recruitment-advisor-2026-12-04.png) | 8:57:32 p.m. | Constantinople's Recruitment tab shows three adjacent cards with the same helmeted portrait. The Cities advisor popup is open. |
| [Screenshot (112)](DLVA-Constantinople-diplomat-portrait-2026-12-04.png) | 8:57:37 p.m. | Hovering over one of those cards identifies it as **Diplomat**, at 250 florins. The identities of the other two cards remain unconfirmed. The panel shows Despotes Renier as overseer, age 17, with Blood of Montferrat in his retinue. |

To check the portraits, open Constantinople's Recruitment tab in a fresh Byzantine 1180 campaign and hover over all three matching cards. Record each tooltip and the portrait it displays.

## Save-load failures in the same session

The log records Castile campaign saves across spring, summer and autumn. A load at 8:54 p.m. dropped banked units for unknown unit names including `Coca (Cog)` and hit `Invalid unit description in settlement recruitment load`. The Byzantine campaign then opened. Its local unit names module reported 29 types at 8:55 p.m. Shortly after the Constantinople screenshots, a load at 8:58 p.m. reported unknown `Toxotai tou Kastrou (Toxotai Militia)` and `Athanatoi (Bodyguard)`, then hit a fatal resource-ID assertion. The filenames selected for the two loads are unknown. The log records these failures during save loading. The cause of the repeated recruitment portraits remains unverified. [Preserved Constantinople session excerpt](M2EX-Constantinople-run-excerpt.txt)
