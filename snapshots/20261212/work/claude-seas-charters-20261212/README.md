# Known seas, early charters, medallion bar (12-12). STAGED

Found from Ian's two screenshots (12-12 20:04 local) and system.log of the same session.

**Cause.** The 12-10 globe map moved every coordinate, but three things still used the old map:
- **Charters:** `dlva_ventures` took everything west of x = 1956 as the Americas. Western Europe now lies there, so 15 realms chartered "ventures" at home in 1180-Q1 (England at Carrickfergus in Q4).
- **Known seas:** the 16,000-line reveal block in campaign_script used old sea coordinates, which left the Channel black.
- **Technology:** `dlva_tech` had old contact, ocean-storm, region-position and border tables.

**Changes (5 files, all built on the live versions)**
- `campaign_script.txt` cc4ec23c → 5d2c8901: reveal block only, rebuilt for 159 realms. New rule: a realm knows a whole sea when its own coast lies on it, or when the 30-tile coast rule already shows 25% of it. Catholic realms also know the sea road to Jerusalem; Orthodox realms know the Aegean and Eastern Mediterranean.
- `dlva_ventures.nut` 4afd973f → 29a81592: the Americas are decided by region name. A charter needs a town taken during the campaign. Bogus ventures in old saves are forgotten.
- `dlva_tech.nut` 6f220564 → 8660477b: GEO, ADJ, COAST, RTILE and OCEAN regenerated; new `::dlvaIsAmericas(name)`.
- `dlva_00_ui_compat.nut` a6047a54 → 6d5ca591: the bar hides while a large game scroll is open; a panel without a subtitle no longer fails.
- `dlva_culture_depth.nut` 483ed2cb → f32bf54d: the Peoples panel has a short name and a subtitle (the missing subtitle stopped it opening).

**Checks.** Lint, forward-use and script-structure checks are clean; dry run passes. Not run in game. The scroll names for the bar come from the exe's strings, so look for `[DLVAUI] bar hidden under ...` in the log.

The sea reveal runs once, on the first turn, so it needs a new campaign.

Build: `tools/build_reveal.py`, `tools/apply_reveal.py stage <live campaign_script> out/stage-cs`, `tools/build_modules.py`.
Install with the game closed: `py -3.13 tools/install_seas.py [--dry]`, rollback `--rollback <backup>`.
