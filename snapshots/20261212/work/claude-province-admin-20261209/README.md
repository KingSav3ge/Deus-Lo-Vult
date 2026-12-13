# Province administration (EBII idea, rebuilt for DLVA). STAGED, install after Ian's test

Every settlement is held under one form of rule. It is a building the player can't build by hand: the script places it.

| Rule | Effect |
|---|---|
| Native Rule | +1 law, +1 happiness, extra levies of the region's own units (DLVA's existing rcg/rcs regional pools, 0.05 a turn, max 1) |
| Settlers | +1 growth, +1 farming. The script turns 2% of the people to the ruler's faith each quarter |
| Royal Governor | +2 law, +1 trade |

- **Start:** a settlement whose people mostly share the ruler's faith gets a governor if it is level 3 or above, and settlers if smaller. Otherwise it gets native rule. Rebel towns get native rule.
- **Conquest:** the old rule is removed. The AI picks by the same rule. The player gets native rule at once, then a card: "Send settlers?". If declined, a second card: "Appoint a royal governor?". If that is declined too, native rule stays, so an unanswered card leaves native rule.
- **Conversion:** after a city/castle conversion, the building is put back the next quarter.

v1 limits:
- Settlers and governors don't remove the regional units that core buildings already give. Native rule only adds extra levies on top.
- Making rule decide recruitment outright needs the core-building regional pools gated by the admin building, plus EDU ownership for foreign levies. That is a follow-up with Builds and Units.
- The player can't change the rule later except through the console (`sq ::dlva_province_set(regionId, "settlers")`).

Files: EDB (two chains, 210 city / 202 castle levy lines), building text, 132 pictures copied from base-game art, and the new `dlva_province.nut`. It was built on EDB bc4e9cfa and text 547129fd. The Squirrel checkers report no problems (api, freevar, lint and forward checks clean).

- Build: `py -3.13 tools/build_admin.py`
- Install (game closed): `py -3.13 tools/install_admin.py [--dry]`
- Check in game: `sq ::dlva_province_probe()` and `[PROVINCE]` lines in system.log.
