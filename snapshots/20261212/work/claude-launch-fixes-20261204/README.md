# Launch fixes 2026-12-04 (labels, armies on settlements, unexplored fog)

Diagnosed from system.log.txt of Ian's 2026-12-04 launch (08:52-09:04 local, clean exit) and the live files.

## Armies on top of settlements (stacks)
Cause: the engine fits one army in a settlement. Each further army whose character stands on the settlement tile
logs `trying to place an army ... into an already garrisoned settlement` and stays on top of the town.
On live strat 3ac4077e: 705 extra armies on 427 settlement tiles (596 unnamed garrison captains left by the
region merge, 109 named relatives from the families batches). Also one rebel captain (Amira) on Almohad Kerkennah.
Fix (tools/fix_stacks.py, recomputed on the live strat at every stage/install): per tile the owner's
leader > heir > named > captain stays inside; same-faction captains fold their units into it (cap 20) and are
removed; named relatives step to the nearest valid free tile of the same region (99, all within 1-2 tiles);
foreign leftover captains removed. Result: 0 stacked tiles. Report: stage/stacks/FIX-STACKS.json.
Note: the 13 restored regions have no garrison of their own.

## Unexplored map shows terrain (fog)
The mod ships no data/descr_caps_ex.txt (log: "descr_caps_ex.txt not in mod - using defaults"), so the
engine's fog_of_war_shroud default applies. Stage adds a one-key mod file: `fog_of_war_shroud cloudy`
(grey haze hiding terrain). Alternative: black. Explored-but-not-in-sight land (the known-world reveal) is
drawn as normal remembered fog either way.

## Labels inconsistent
HD UI and Labels Redone did run (fonts loaded, "UiHost: scene running", no "STOOD DOWN"). Likely contributors:
the stacked armies drew character labels on top of settlement labels; the DLVA zoom filters (below zoom 0.12
only own settlements + capitals, below 0.30 only own characters); labels in the bottom 20% of the screen are
culled (upstream). Labels Redone swallowed mid-frame faults silently; stage-labels logs each distinct fault once
("LabelsRedone fault") so the next launch shows if labels drop out.

## Install (game closed)
    python tools/apply.py install            # all three parts; or: install stacks fog labels
    python tools/apply.py rollback <backup dir printed by install>
