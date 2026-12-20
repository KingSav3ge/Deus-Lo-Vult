# DLVA campaign simulation baselines on TWEX 0.8.2 (20 December 2026)

**Use this set.** TWEX 0.8.2 is the version to work with. Its default campaign AI reading (`cai`) asks
each faction's label every turn what it decides in the simulated situation, which follows the engine's
rules more closely than 0.8.1's scaled reading (kept in 0.8.2 as `cai_scale`; that set is one folder up).

## How these were made
- **Tool:** TWEX 0.8.2, default parts (`twex sim run MOD --turns T --seed N`).
- **Mod:** DLVA `snapshots/20261215` with the TWEX pass fixes; one copy per preset.
- **Runs:** seeds 1 to 6, 60 turns (summer 1180 to winter 1209) for every preset; the base preset also at
  20 turns (`own_t20`, to winter 1189). 72 runs, including the two holy war versions.
- **Presets:** as one folder up. `holy_war` is the retuned preset now in the pass; `holy_war_v1` is the
  first version, kept for comparison.

## The world after 60 turns (medians of 6 runs)
| Preset | Wars | Peace | Alliances | Conquests | Revolts | Eliminated | Alive | Leader |
|---|---|---|---|---|---|---|---|---|
| orig (no fixes) | 63 | 41.5 | 116 | 831.5 | 216 | 33.5 | 128 | Almohads |
| own_prebalance | 62 | 38 | 117.5 | 821.5 | 227 | 35 | 128 | Almohads |
| **own (installed)** | 57.5 | 34.5 | 110.5 | 882 | 225 | 38.5 | 127.5 | Almohads |
| relaxed | 49.5 | 36 | 117.5 | 799.5 | 202.5 | 33 | 131.5 | Byzantine Empire |
| hardened | 59 | 37 | 111 | 800 | 215 | 33 | 129.5 | Almohads |
| warring | 72 | 42 | 112 | 909.5 | 225.5 | 39.5 | 123 | Almohads |
| peaceful | 33.5 | 22.5 | 124.5 | 652.5 | 198 | 26.5 | 138 | Almohads |
| **holy_war (retuned)** | 65 | 44.5 | 122 | 891 | 222 | 32.5 | 130.5 | Almohads |
| holy_war_v1 (first version) | 80.5 | 61 | 115 | 938 | 236.5 | 37.5 | 126.5 | Almohads |
| safe_realm | same as own (only changes how realms treat a human) |||||||
| own at turn 20 | 26 | 7.5 | 9 | 398 | 83 | 14.5 | 145.5 | Byzantine Empire |

## What changed from the 0.8.1 set
- **Fewer wars everywhere** (own: 89 to 57.5) and many more alliances (76.5 to 110.5). The per-turn reading
  only starts a war when a label's rule matches the situation, so DLVA's realms are pickier than the
  scaled reading made them.
- **The presets still go the way their names say.** Against `own`: `warring` +25% wars, `peaceful` -42%,
  `relaxed` -14% with fewer conquests. `hardened` now differs from `own` too, because its shorter truces
  apply between computer realms and this reading follows ceasefire clocks.
- **One preset needed retuning: Holy wars.** Under 0.8.2 the first version did aim at other faiths, but it
  added wars instead of moving them: 80.5 wars, more than `warring`, and same-faith wars didn't drop. The
  retuned version plans a war on another faith on a slightly larger edge (90% of the realm's own edge, not
  80%), gives it less extra priority (+150, and +50 on the planned war), and pushes harder against
  fellow believers (-300). Result:

  | | Wars | Across faiths | Within a faith | Share across faiths |
  |---|---|---|---|---|
  | own | 57.5 | 36 | 21.5 | 63% |
  | holy_war_v1 | 80.5 | 57 | 23 | 71% |
  | **holy_war (retuned)** | 65 | 49.5 | 15 | 76% |
  | warring | 72 | 36 | 38.5 | 50% |

  Holy wars is now about faith rather than about more war, and Age of war stays the most warlike preset.
  The 0.8.1 scaled reading barely shows faith targeting at all (about 45 to 50% across faiths for every
  preset), so judge this preset on 0.8.2.
- **The unit repricing still works the same way.** The 35 Americas factions with four or more repriced
  units field more units (median 49 to 67.5), hold less unspent money (2,553 to 1,473) and survive as often
  (alive share 0.96 both ways).
- `orig` and `own_prebalance` should match, as they did on 0.8.1; here they differ by a war or two and
  ten conquests, which is inside the spread of six seeds.

## Files
Same layout as one folder up: `medians_<preset>.csv`, `medians.json`, `ingame_comparison.csv` (this set's
numbers for turns 20 and 60, with blank columns for the game), `reprice_effect.csv`, and `runs/` (in the project files only).

## Known limits
As one folder up (money hoarding, excommunication, early revolts, the stand-in map, scripts not run, no
human player, no tactical battles, six seeds). Hoarding is stronger here: the Almohads end with a median of
1.3 million and the Holy Roman Empire 366,000. Expect far less money in the game.
