# Layered peoples

Staged, not installed. **Never run in the game.**

Each region keeps its first people, its shifting cultures and its faiths. After ten years a town slowly takes up the culture of its ruler's capital. Past half, the region's culture tags switch, and its building effects and regiment with them.

This folder holds only the added code and the builder. The script it builds on, with DLVA's own people data, is in [regional-cultures-v1](../regional-cultures-v1/README.md). Build it on that, or on whatever is live:

    py -3.13 -I tools/build_layers.py <dlva_culture_depth.nut> <output.nut>

On 22 December 2026 it built on `62056476` (the new data) to `b50dbd8e`, compiled, and passed the mock test in [module-tests-v1](../module-tests-v1/README.md). The console command `dlva_layers_probe` was out of the console's reach and is fixed here.

## Before installing

- To see in the game: whether `Region.setHiddenResource` really changes what a town can build and recruit. The whole idea rests on that.
- Install it only together with the buildings file and region file from the same data. With those, the script's tags match the map in all 907 regions. The three that used to differ (Khantau, Qayaliq and Bakanas) are now `turkmen` in both.
