# EBII units for minor peoples: STAGED 12-09 (not installed)

**Private use only.** All EB art here needs the EB team's permission before a public release; see `../CREDITS-EBII.md`.

## Base and stage hashes
| File | Live base | Stage |
|---|---|---|
| EDU | d5568dc2 | 705 → 722 types |
| EDB | 96f7785c | +34 pools |
| modeldb | 5246bb8d | 996 → 1015 models |
| descr_mount | d4a77ce6 | +1 mount |
| export_units text | cbec4498 | +51 keys |

## What's in it
**17 new units.** Each one is written on DLVA's own stat scale: a DLVA donor of the same role, with small tweaks so no two units share a stat set. All are inside the role median ±20% (79 to 119%); see `PARITY.csv`.
- **Arabs:** Bedouin Camel Archers, Bedouin Horsemen, Bedouin Archers, Bedouin Axemen.
- **Yemen:** Yemeni Highlanders, Yemeni Archers.
- **Nubia and Ethiopia:** Habesha Archers, Habesha Spearmen, Highland Javelinmen.
- **Sahara and Berbers:** Saharan Horsemen, Saharan Javelinmen, Zenata Horsemen, Berber Javelinmen.
- **Caucasus and steppe:** Alan Horse Archers, Kipchak Tribal Horse Archers, Turkmen Tribesmen, Circassian Foot.

**One art swap.** "DLVA hadramawt Yemani Javelinmen" now uses the EB Yemeni levy model. Its stats and owners are unchanged.

**Dropped:** the slinger (DLVA has no slinger animation).

**Recruitment.** Each unit has one pool, limited to its named minor peoples, at the first level of the standard chains:
- foot at barracks/town_watch (city) and castle_barracks/mustering_hall (castle);
- horse at equestrian/stables and urban_equestrian/racing_track (castle chains, keeping DLV's city/castle split).

All rcg_ lines are kept. The full list is in `POOLS.txt`.

**Models.** The models are renamed `ebii_*`. Every EB skeleton is remapped to a vanilla one (MTW2_*, fs_camel), so no EB animations are used. The camel rider is mount type Horse, as in vanilla. Each owning faction, plus slave and merc, gets one texture entry.

**Camel mount.** "north arabian camel" uses the EB camel mesh with DLVA's camel stats and rider offsets.

**Text, cards and info pictures.** Text is in `data/text/english/export_units.txt`. Cards and info pictures come from EB, one copy for each owner plus mercs.

## Checks
- **Battle-side checker** (claude-battle-check-20261209 with `--extra-data stage/data`): 722 records and 1015 models, 0 parse failures, 0 findings on the new units. The overall look-only counts are the same as live (164 faction textures, 92 sprites).
- **In game, still to check:**
  - The EB camel mesh on the fs_camel skeleton. If it deforms, change the camel archers' `mount` line to `camel`.
  - That weapons sit in the hand with the remapped skeletons.

## Commands
- `py -3.13 -B ../install.py --check`
- `py -3.13 -B ../install.py` (needs the game closed and a clean system.log)
- `py -3.13 -B ../install.py --rollback`

The installer rebuilds on the live files every run, so it doesn't matter which order it goes in with the early-recruit installer.
