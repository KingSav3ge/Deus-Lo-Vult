# Historical castles for 1180 (staged 2026-12-09)

This stage turns 54 historically fortified seats into castles. The live file has only Karak and Ras, so the total becomes 56. The list, with a reason and the before and after buildings for each seat, is in `castles.csv`.

- **Base:** live descr_strat 2dcfc954 and EDB 61b29261. Only descr_strat changes (stage hash 8eaefa27).
- **Buildings:** each converted seat gets castle-valid starting buildings, mapped from its city buildings:
  - walls become the castle core of the same level;
  - city watch becomes castle barracks;
  - roads, smiths, ports and mines move to their castle trees;
  - churches and mosques become chapels and castle masjids;
  - stables are added at town level and above.
  - City-only buildings (town hall, markets, wells) are dropped, as castles can't hold them.
  - Checked: every building in all 56 castle blocks is valid for castles under the EDB's settlement types.
- **Rebuild:** `py -3.13 castles.py LIVE_STRAT LIVE_EDB stage/data/world/maps/campaign/imperial_campaign/descr_strat.txt castles.csv`. Rebuild if Factions changes descr_strat first.
- **Install (game closed, after Ian's typed approval):** `python install_stage.py stage/data stage/BASE.json`
- **Skipped on purpose:**
  - Single-settlement realms such as Antioch, Aleppo and Burgundy, because a castle capital would cut their income. Cilicia is the one exception, as a realm built on castles.
  - Mercantile republics (Venice, Genoa, Pisa, the Lombard League), steppe peoples, Arabia, Africa and the Americas.
