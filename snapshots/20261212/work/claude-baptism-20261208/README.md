# Krewo compact: Lithuania's baptism offer (12-08, Mod Features)

FEATURE-GAPS row 34, next slice after the Fourth Crusade: the Kingdoms Teutonic campaign's Lithuanian conversion offer, rebuilt as a historical window on dlva_01_incidents.

- New module: script/modules/dlva_baptism.nut (no other file touched).
- Window 1380-Q3 to 1387-Q3 (guaranteed offer by 1387-Q1). Needs pagan Lithuania, plus a Catholic Poland not at war with it.
- Poland proposes (player card, or the AI always proposes). Lithuania answers (player card, or the AI accepts 2 in 3).
- Accepted: Lithuania turns Catholic (set_religion), 75% of its pagans convert (change_population_religion, falling back to per-settlement shares), Poland and Lithuania ally, standing +0.3 both ways, counter dlva_lithuania_baptised = 1.
- Refused: Poland may still take an arms-only alliance. A second offer comes 3 years later, until 1400-Q4. A second refusal locks "separate".
- Outcomes are locked once in ::persistent (store "baptism").
- Console: `sq ::dlva_baptism_probe()`, `sq ::dlva_baptism_force()` then `sq ::dlva_inc_tick()`.

Install (game closed, Ian's typed approval): `py -3.13 tools/install_baptism.py [--dry]`
