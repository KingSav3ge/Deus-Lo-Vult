# Fix: both DLVA script modules failed to compile in the 2026-12-02 playtest

system.log.txt (08:20:09):
- `dlva_ai_reigns.nut:22055:4: expected 'IDENTIFIER'` → MOD FAILED
- `dlva_local_names.nut:234:18: expected 'IDENTIFIER'` → MOD FAILED

Cause: `base` is a reserved word in Squirrel/Quirrel. Both files used it as a name
(a table slot `base = {}`, `DATA.base`, `c.base`, and a foreach variable in local names).
M2EX's loader (script/main.nut) does find and require every file in script/modules;
registration was fine.

Fixed files (install to <Medieval II Total War>\script\modules\):
- dlva_ai_reigns.nut: renamed to bias0 / base_vec / base_w; `clock()` now looked up via getroottable().
  Built by design-1180-v7/build_reigns_v7.py from the live descr_strat 4cd5726e.
- dlva_local_names.nut: the foreach variable `base` renamed `base_name` (lines 233-240 only).
  Its generator (owned by the local-names work) needs the same rename.

Static checks: no other reserved word used as a name, no use before definition, no unknown free
functions. Still no real compiler here, so a later compile error is possible; the log line will name it.
