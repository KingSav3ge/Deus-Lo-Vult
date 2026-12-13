# DLVA loading screens (2026-12-05)

DLVA already shows DLV 6.0's 42 loading screens (byte-identical). This package adds, without replacing anything:

- `loading_screen_43` to `84`: DLV BB 4.36's 42 loading screens (illustrated plates on an open atlas), so DLVA rotates through both DLV sets (84 total). The engine picks `loading_screen_%d` by number; ROCSS ships 223 this way.
- `loading_logo.tga`: DLV's "Deus lo Vult" wordmark (from DLV BB 4.36) with "TOTAL WAR" replaced by "ASCENDANCE" in the same gold-and-black lettering. DLVA currently has no loading logo, so the vanilla Medieval II logo shows.

Title rebrand (Ian, 2026-12-05: "Deus Lo Vult: Ascendance" replaces DLV's wording, as in the logo preview):
- `menu/splash.tga` (replaces DLV 6.0's): the red "6.2 Repman Authentic" seal now holds a gold Jerusalem cross, and the "Infamous Modification for Total War Kingdoms" tagline is now ASCENDANCE in gold. The credit line stays.
- `menu/textures/fe_texture1.TGA` (replaces DLV 6.0's main-menu title): "6.2" removed and "KINGDOMS TOTAL WAR" replaced by ASCENDANCE in the title's bronze. Same pixel layout, alpha kept.
These two replace files only if the live copy is still the DLV original; originals go to backup-<time>/.
Checked and left alone: loading screens 1-84 and the 134 staged event/building pictures carry no DLV title.
Unused copies in menu/ (Kopie von..., Deus-lo-Vult-SPLASH-*, splash.jpg/.bmp, dlv.jpg) are not loaded by the game.
The light campaign bar's engraved "Deus lo Vult" is M2EX Capabilities' (wordmark sent in work\m2ex-update-20261204\dlva-wordmark).

Install (game closed): `python apply.py install`. Rollback: `python apply.py rollback installed-<time>.json`.
Previews: `preview_logo_on_screen.jpg`, `preview_new_screens_43-84.jpg`.
To check in game: that screens above 42 appear, and where the logo sits.
