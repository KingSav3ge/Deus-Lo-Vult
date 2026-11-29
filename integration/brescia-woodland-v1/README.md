# Brescia foothill woodland, Spring 1180

Adds Sparse Forest on the northwest approach to Brescia while retaining open ground around the groves. The patch changes 61 ground-type bytes around 17 logical tile centres, with no changes to elevations, region ownership, settlements, ports, waterways, trade routes, or the separate Vertes candidate. It uses the existing DLVA terrain palette and assets.

The published Rodengo register of instruments includes a wooded plot at Polaveno (February 1116), property in hills and plain at Rodengo and Musignano (March 1118), and mixed land uses including woodland (November 1122). These dated regesta support the regional mix of groves and open land; they are not evidence for exact 1180 canopy boundaries or individual game tiles. [Published Rodengo register](https://www.ateneo.brescia.it/controlpanel/uploads/monumenta/Fontes-XV-1993.pdf).

Use the exact already accepted Savernake ground raster as the input. This sparse component does not replace the authoring raster. The preview tools do not write:

    python -B replay.py path/to/map_ground_types.tga
    python -B replay.py path/to/map_ground_types.tga --inverse
    python -B -m unittest -v

A71 control and B76 candidate both loaded fresh Lombard League campaigns. Signore Adelmo completed all eight matched movement orders in the opening turn, ending at (2501, 1022). Engine cache inspection confirmed exactly the 61 intended class changes in its matched terrain body; a separate visual pass on the same candidate confirmed groves in the campaign view. The protected saves, preferences, both height providers, and other checked map layers were unchanged. This is a route and terrain check, not qualification for battles, end turns, or save/reload.

The ledger is retained byte-for-byte from staging to preserve its provenance. See the separate native return-pair receipt for the later evidence. No engine caches, game binaries, runtime logs, or user files are distributed here.
