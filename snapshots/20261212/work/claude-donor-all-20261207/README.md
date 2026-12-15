# DLVA donor mechanics: all buildable mechanics (2026-12-07)

Thread "Build donor campaign mechanics". Replaces the slice 2 stage. Install only on Ian's typed approval, game closed.
Seven files go to `<Medieval II Total War>\script\modules`; six are new, `dlva_grain.nut` replaces the live v1 (backed up to `backup\` at install). Hashes: SHA256SUMS. Rollback: `rollback.bat`.

Each module fails alone if it has an error (main.nut loads each in its own try). Every effect is written with a receipt, so a reload never applies it twice. One player card at a time, at most one new card per season; unanswered cards take their default.

## What is built (25 of 31)
| File | Mechanics |
| --- | --- |
| dlva_01_incidents.nut | core: clock, receipts, card queue; 5 news by audience, 6 chronicle, 10 promises |
| dlva_grain.nut (v3) | 4 crisis stages, 11 governor-paid relief, 15 seasonal stores, 16 famine and displacement; every town, 1699-Q4 cutoff |
| dlva_shocks.nut | 3 localized disasters: Levant earthquake May 1202 |
| dlva_settlements.nut | 17 market reopening, 19 winter billets, 21 after a siege, 23 lasting damage, 25 revolt stages |
| dlva_crown.nut | 7 regency, 8 commander rewards, 9 estates and charters, 12 local worship, 27 patrons |
| dlva_trade_war.nut | 18 convoys, 20 mercenary arrears, 26 frontier incidents, 28 port rights after a change of ruler |
| dlva_history.nut | 1 historical windows, 2 follow-ups, 24 Fourth Crusade route and Egyptian harbour charter |

## Not built yet
- 13 adoption of inventions: needs a hook into dlva_tech.nut (Mod Features thread owns it).
- 14 political emergence: already covered by dlva_formables and dlva_breakaways.
- 22 custody and ransom: the engine's own ransom screen handles it; the event payload fields are unproven.
- 29 overseas charters, 30 hosting (famine displacement covers part), 31 delegations: need expedition and character-travel tests first.

## Launch test (new 1180 campaign)
1. system.log: "[INC] loaded" and each module "registered". Any "MOD FAILED [dlva_...]" line names the file and error.
2. End two turns. "[INC] card raised" lines appear when a card is due; "sq ::dlva_inc_probe()" lists the chronicle and promises.
3. Grain: sq ::dlva_grain_force("<your capital>_Province"), sq ::dlva_inc_tick(). Accept, save, sq ::dlva_grain_force_result("<region>", "partial"), sq ::dlva_inc_tick(); reload and repeat: one effect only.
4. Earthquake: sq ::dlva_shocks_force("levant_1202"), sq ::dlva_shocks_tick().
5. Capture any town: the "town after its capture" and "reopen the market" cards follow (one per season).
6. Fourth Crusade: on a throwaway save, sq ::Campaign.current().year = 1202, sq ::dlva_history_force("egypt"), sq ::dlva_inc_tick(); sq ::dlva_history_probe().
Note: sq ::dlva_inc_tick() re-runs the current season for testing, so grain records that season's harvest twice.
