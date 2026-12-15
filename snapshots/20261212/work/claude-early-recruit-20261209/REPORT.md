# Early recruitment at the 1180 start (12-09): STAGED, not installed

This changes only the EDB. It adds 126 recruit_pool lines, each gated by `factions { x, }` and each preceded by a `; DLVA early-recruit 12-09` comment line. No existing line is changed or removed, and all rcg_/rcs_ lines are kept.

| | Value |
|---|---|
| Base: EDB | 96f7785c |
| Base: EDU | d5568dc2 |
| Base: strat | live |
| Stage | `stage/export_descr_buildings.txt` (36aff3f3) |

**Commands:**
- `py -3.13 -B install.py --check` rebuilds on the live files and verifies.
- `py -3.13 -B install.py` installs. It needs the game closed and system.log ending in `sprites_close()`, and it takes a backup first.
- `py -3.13 -B install.py --rollback` restores that backup.

**Files:** `sim.py` (simulator), `build.py` (rules), `ADDED.csv` (each line and why), `NUMBERS.csv` (before and after for each faction), `WHY.csv` (what is still out of reach).

## Step 1: the six factions with no land recruits

| Faction | Land units at start (before → after) | Early-core share by turn 6 (before → after) |
|---|---|---|
| Ahlatshahs | 0 → 4 | 0% → 40% |
| Antioch | 0 → 3 | 0% → 33% |
| Bosnia | 0 → 4 | 0% → 57% |
| Norse Greenland | 0 → 3 | 0% → 33% |
| Tripoli | 0 → 3 | 0% → 33% |
| Zengids of Aleppo | 0 → 4 | 0% → 40% |

**Why they had none:**
- Their home regions fail the pools' own gates. Antioch, Tripoli and Bosnia need catholic 60, but their regions are 7–34% catholic.
- Aleppo and Van need islam 60, but are 53% and 45%.
- Their rcg_ culture pools point at other rcg/rcs pairs.

**Fix:**
- Each failing pool at their own starting levels, for units in their early-core templates, got a copy gated only by `factions { x, }`.
- Greenland has villages only, so it also got Peasant Spearmen and Norse Archers at its core_building level (pool 1, 0.3, 2).

## Step 2: all factions, early-core share by turn 6

| Measure | Before | After |
|---|---|---|
| Mean share | 31% | 38% |
| Median share | 20% | 33% |
| Factions at 50% or more | 42 | 60 |
| Factions under 70% | 160 | 159 |

66 factions were raised.

**Rule used:** a missing unit gets a copy of a pool line that names the faction and fails *only* on the faction's own religion at 60%. The copy is gated `factions { x, } and region_religion <own> 20`. It goes at the same level if the faction reaches that level by turn 6. Otherwise it goes at the lowest level of that chain the faction starts with, and only for early-tier units (one of the chain's first three levels). Never copied:
- rcg_/rcs_ culture pools;
- another religion's gate (flavour);
- other hidden resources;
- event counters.

**Why 70% isn't reached under these rules** (`WHY.csv`, 991 faction-unit gaps):

| Reason | Gaps |
|---|---|
| The unit's pool sits in a chain the faction doesn't start with | 908 |
| No recruit line names the faction at all (mostly Dismounted Knights Hospitaller and orders) | 68 |
| Another religion's flavour gate | 15 |

In the first group, the chain is mostly a castle chain (castle_barracks, equestrian) while the faction starts with a city, or a stable or archery range it doesn't have. One cheap build by turn 6 adds only one chain. Getting to 70% would mean putting castle-chain and stable units into city barracks, which breaks DLV's city/castle split. **Recommendation:** don't. Treat the turn-6 share as a template issue instead: the AI templates should take the faction's starting settlement type into account. That's for Builds and Units.

## Data note for the Map thread
Greenland's regions (DLVA8_*) have religion `spirit 100`. Norse Greenland was catholic (the Gardar bishopric). With this set, every catholic-gated pool fails there.


## Update 12-09 (later)
Jerusalem has been added to step 1. It had no land units at the start because its pools need catholic 20-60% and its regions are 14-18% catholic. It now has 4. The stage is c2194b20 with 128 lines (27 in step 1, 101 in step 2), and `install.py --check` passes.
