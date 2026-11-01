# Deus Lo Vult: Ascendance — coherent map source candidate 2026.11.01.1

This review branch contains actual map corrections from exact owner `84c87b9cbfe206e95dd3ffd777f56fb6fdd7b347`, based on protected Main `b3b84e4b88bbbea56fdfe12614a154b691132b3d`. It changes 3,134 region-color cells across Taif, Bolu/Tios, northern Russia and Nusaybin, plus six European river-route cells recomputed together from b3. The 389 other native files remain exact b3. Heights, coast, ground, climate, marker pixels and coordinates, native IDs and faction assignments stay fixed.

Ian's answered provisional Tios association is included: the unchanged coastal port at image `[3417,790]` / game `[3417,1249]` associates with Tios822. This is a testing fixture association; its historical harbor identity and final location remain provisional. Nayin's passable pocket is retained. No old full-raster packet is stacked.

The d5 Linux baseline passed616root tests and25source gates with SciPy imports blocked. Its Windows run passed25source/6preflight and110of111focused tests; the sole hold was cold matrix receipt-key formatting. This successor fixes the two keys and passes the extended cold-export regression plus16strict matrix checks. [Narrow successor scope](downloads/coherent-map-20261101/matrix-posix-successor.json). Exact successor Windows requalification and changed-map editor opening remain pending. Main/desktop/launcher remain b3 until a separately qualified successor is accepted. [Current scope](docs/MAP-COMPLETION-CANDIDATE.md) and [owner recipe](validation/old-world-map-v1/README.md). This is a bounded correction, not completion of the Old World map or certification of native navigation/gameplay.

Review the pinned candidate independently and preserve unsaved or dirty work:

```sh
git clone --branch dlva/integration/map-completion-20261101 https://github.com/KingSav3ge/Deus-Lo-Vult.git
cd Deus-Lo-Vult
git lfs pull --exclude="downloads/**,**/*.zip"
```

The strict b3 rollback restores exact predecessor region/feature TGA bytes, the CRLF crosswalk and the prior port fixture before replaying historical naming, river and Suez proofs. Current manifests describe the changed native bytes. Frozen9bcc/0ecaa, original map proofs and failed historical reports remain unchanged.

Kızılırmak's unrepresented mainstem reach remains a material feature gate. A schematic feature-only experiment belongs to the existing map owner; it must preserve qualified heights/coast/markers and avoid invented crossings or reservoir geometry. Geography and coherent regions precede qualified local towns/ports, then faction territories. Current testing markers do not establish historical sites. Engine tests and the existing runtime pause remain separate.

The preceding accepted entrypoints are preserved under `reports/coordinator/history/b3-map-control/`. No new ZIP, installation, source-library transaction, executable/cache/Steam action, force push or PR approval is part of this candidate.
