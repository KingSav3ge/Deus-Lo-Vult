# DLVA launch crash, 2026-12-03 00:02 and 00:03

- Both dumps (M2EX.exe.33744.dmp, M2EX.exe.11732.dmp in %LOCALAPPDATA%\CrashDumps) are the same crash:
  access violation writing 0x60fd8 with rsp 0x60fe0, the main thread's 1 MB stack
  (0x61000-0x160000, PE SizeOfStackReserve 0x100000) is exhausted. Stack overflow.
- The stack holds 3,553 nested calls of one recursive tile walk (M2EX.exe+0x194e8f0, return sites
  +0x194eabf/ae6/b0a/b30). It walks 4 neighbours of a 3400x1540 tile grid, marks tiles visited,
  and only enters tiles carrying a flag. Every coordinate on the stack is a river tile in map_features.tga
  (north Russia, around x 2790-2826, y 1379-1389, SW origin).
- system.log ends at "map.rwm out of date - rebuilding before front end", so this is the map.rwm build
  before the main menu. The faction, text, win-condition and building installs are not reached yet.
- The rivers rebuild (map_features d6964d2b -> b8c3cb8e -> fe0308ff, 2026-12-02 10:50) has never been
  through a launch: the last map.rwm (in rivers-b8c3cb8e\backup-before-install) was built with the old rivers,
  which have no river at the crash tiles. The new rivers cover 62,797 tiles (old 28,607); the longest
  4-connected system is 3,735 tiles (old 2,779). The in-game walk reached 3,553 deep on a system that is
  1,083 tiles by that count, so the engine joins more than the river pixels (probably the lakes they run into).

## Fix staged (not applied)
stack_patch.py raises SizeOfStackReserve 1 MB -> 16 MB. 8 header bytes, no code bytes. Backup + rollback.
Fallback if the exe should not be touched: restore map_features d6964d2b from
claude-map-dressing-20261201\rivers-b8c3cb8e\backup-before-install (loses the new rivers; against the
live regions 10 of its river tiles sit on settlement/port markers and 70 on sea).
