# DLVA donor mechanics, part 2 (2026-12-07)

Thread "Build donor campaign mechanics". The last five mechanics. Builds on the installed part 1 (dlva_01_incidents etc.).

| File (<game>\script\modules) | Change |
| --- | --- |
| dlva_ventures.nut | NEW: 13 adoption of known techniques town by town (windmills, printing press, stern-post rudder), 22 ransoms in the chronicle, 29 overseas charters and a demarcation line, 30 refugees and hosting, 31 travelling envoys under safe conduct |
| dlva_trade_war.nut | escorts cost half in ports that adopted the stern-post rudder (live copy backed up to backup\ at install) |

14 (new states forming) stays with dlva_formables and dlva_breakaways. Hashes: SHA256SUMS. Rollback: rollback.bat. Static Quirrel check: 0 findings.

## Launch test
1. "[VENTURE] loaded" and "registered" in system.log.
2. sq ::dlva_tech_grant("<your faction>", "tech_vertical_windmills"), sq ::dlva_inc_tick(): an adoption card for your largest town of 6,000+ (one card per season, so it may queue).
3. sq ::dlva_ventures_probe() lists adoptions, ventures and envoys.
4. Ransom a captured general on the engine's screen; sq ::dlva_inc_probe() shows the chronicle line.
