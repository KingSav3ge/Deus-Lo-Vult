# Win conditions for Factions' globefac (12-10). STAGED

- Built with tools/build_wincond.py on live data plus the overlay stage-globefac strat (6c794f6a).
- 195 blocks, one for every non-slave faction in that strat.
- Every hold region exists in descr_regions and every outlive target is a strat faction. No faction block sits after the diplomacy section.
- The six dormant factions (wanka, upemba, upper_xingu, haida, mowachaht, musqueam) start with no land. Their holds are their former homelands, so a revival has a goal. These are new rows in wincond-1180.txt; the backup is wincond-1180.txt.bak-20261210.
- Kilwa and Northern Plains are rebuilt automatically from their new homes.
- build_wincond.py now falls back to text\english for the region names file.
- Install it together with or straight after Factions' globefac strat, with the game closed: `py -3.13 tools/install_globefac_win.py [--dry]`. It is hash-guarded on live win file 3e106f43.
- Do not install this on the old strat: it holds the six dormant factions to regions they won't own.
