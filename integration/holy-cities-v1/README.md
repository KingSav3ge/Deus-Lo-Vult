# Holy cities

Staged, not installed. **Never run in the game.** Checked on 22 December 2026 with the real Quirrel 4.41.0 compiler and a mock campaign ([module-tests-v1](../module-tests-v1/README.md)). No changes were needed.

When a holy city changes hands, the ruler who took it for his faith gains piety, the lost town grows restless, and the player may be called to win it back.

Needs `dlva_01_incidents` and the installed `dlva_faiths` (`4f20708b`), which provides `::dlvaFaithsApi.onHolyCity`. The test used a stand-in for that call, not the real faiths script.

It has an option id, `holy_cities`, but no row on the Options page, so the player cannot switch it off yet.

Copy to the mod's own `script/modules`. The old installer in the work folder still points at the game's root `script` folder.
