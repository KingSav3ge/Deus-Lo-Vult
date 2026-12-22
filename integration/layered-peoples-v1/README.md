# Layered peoples

Staged, not installed. **Never run in the game.**

Each region keeps its first people, its shifting cultures and its faiths. After ten years a town slowly takes up the culture of its ruler's capital. Past half, the region's culture tags switch, and its building effects and regiment with them.

This folder holds only the added code and the builder. The full script is not here, because `dlva_culture_depth.nut` carries ethos and tradition data taken from Crusader Kings III. Build it on whatever is live:

    py -3.13 -I tools/build_layers.py <live dlva_culture_depth.nut> <output.nut>

On 22 December 2026 it built on live `7f67ed41` to `daeb3b34`, compiled, and passed the mock test in [module-tests-v1](../module-tests-v1/README.md). The console command `dlva_layers_probe` was out of the console's reach and is fixed here.

## Before installing

- To see in the game: whether `Region.setHiddenResource` really changes what a town can build and recruit. The whole idea rests on that.
- The tags match the live map in 904 of 907 regions compared. Three differ (script says `turkmen`, map says `kipchak`): `DLVA8_Columbia_Uplands_West_District_Region`, `DLVA8_EA_Angola_Zambia_05_Region` and `DLVA8_EA_Angola_Zambia_14_Region`. All three are steppe regions in Central Asia (Khantau, Qayaliq and Bakanas); the names in the keys are placeholders. Decide which of the two tags is right before installing.
