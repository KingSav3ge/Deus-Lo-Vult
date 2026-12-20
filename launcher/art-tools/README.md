# Launcher art

The launcher's art is DLVA's own Religious War panel art, redone on a gold ramp.

- `make_art_gold.py` is `snapshots/20261212/work/claude-panels-20261205/tools/make_art.py` with a gold ramp, a lighter
  panel field, gold plaque tones and two large gold plaques. It also keeps each 9-slice sheet whole (the launcher cuts them itself).
- `make_extras.py` draws the embossed title lettering, the halo of light and the lit background (DLVA's world map review image
  `regional-maps/world-redraw-review/world-preview-full.png` in the front end's sepia palette, warmed toward gold).

Both import `rw_faiths.py` (from `snapshots/20261212/work/claude-panels-20261205/tools/`) and `make_extras.py` imports
`fepalette.py` (`snapshots/20261212/work/fe-palette-20261205/palette.py` saved under that name). Copy those two next to the
scripts, then run `python make_art_gold.py` and `python make_extras.py <world-preview-full.png>`; the PNGs land in `gen_gold/`.
Copy the ones the launcher uses into `../art/`.
