New map: maps up to 4,095 a side, 12x faster, ports on coast land

- **Large maps:** New map and campaign takes sides 24 to 4,095 and up to 4,096 provinces (dialog, New mod's starter map, engine), warning past the sizes known to run in game (DLVA: 4,080 a side, 1,874 provinces).
- **Speed:** exact grid-bucketed nearest/farthest searches, bincount k-means, one-sort tile grouping, lookup-table painting. Output is identical to main's for the same seed (compared on three sizes). DLVA size (3,400 x 1,540, 1,900 provinces): 704 s -> 38 s build, 19 s save, 1.4 s Check map.
- **Ports:** generated ports went on water, so every one was fatal under Check map's marker.sea rule (302 at DLVA size). Each now goes on the province's own land tile beside open sea, nearest the settlement, never one whose removal would split the province - as DLVA's 625 ports are placed. DLVA-size result: 302 ports, 0 fatal, 0 warnings.
- test_island_campaign now checks fatal findings (it filtered "error", which Check map never reports) and coast-land ports.

**Verification:** full suite 318 tests, only the known baseline (3 SciPy errors, 3 DlvaFixture Steam-hash failures). Not tried in game.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
