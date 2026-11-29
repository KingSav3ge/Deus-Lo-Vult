# Pays d’Ouche woodland

Adds sparse woodland to a dry shoulder south of Rouen. The [Normandy regional landscape atlas](https://www.normandie.developpement-durable.gouv.fr/les-pays-de-l-ouest-de-l-eure-a1920.html) supports the character of woods and clearings, not the date or exact footprint of any medieval grove.

`OUCHE-LEDGER.json` contains the exact reversible patch to `data/world/maps/base/map_ground_types.tga`. It changes 70 connected ground-class samples (118 bytes, 22 gameplay centres) within raw southwest bounds [4710,2161,4719,2173]. The signed and legacy height providers, Brescia and Comminges woodland, settlement markers, authored routes and other terrain providers are protected. `python -B replay.py "<mod-root>"` checks the exact post-Comminges baseline and computes both endpoint hashes without writing a raster. The author ledger predates native testing; use the acceptance receipt for its production disposition.

The M2EX cache changed exactly the 70 expected ground classes; virtual reversal recovers its full original interleaved terrain body. The woodland was visible in the matched normal campaign view; the nearby quiet centre remained unchanged. In both standard, fresh England campaigns, the same first Rouen Peasants company completed the ordinary move from (2358,1091) to (2359,1091). The game generated a different captain in each arm; this is not a claim about the named authoring general or equivalent numeric movement costs. This route is outside the woodland; on-footprint movement, end turns, battles, and save/reload were not qualified by this patch.

The candidate was restored exactly before permanent application to the existing playable install. All five saves and the existing height providers were verified unchanged. No new version is claimed.
