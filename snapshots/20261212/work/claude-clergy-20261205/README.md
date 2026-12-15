# Starting clergy + agent limits (2026-12-05)

Ian: "Raise agent limits for factions. Each major settlement should have a religious figure present, the capital or a held holy site being the seat of their senior religious official at game start." End date stays 9999 (play on); content support runs through 1699 (Ian 18:29Z: DLV already went to 1630).

Supersedes claude-wincond-20261203/stage-cardinals (its 48 Catholic cardinals are the Catholic seniors here).

- `tools/build_clergy.py` -> `stage/` (descr_strat + export_descr_buildings), `BASE.json`, `REPORT.txt` (one line per faction).
- Priests: every landed faction (not rebels) gets one in each city / large city / huge city and its capital: 241 in all. The senior sits in the first held seat or holy city of its faith (lists read from live dlva_faiths.nut), else the capital (nearest settlement to the faction leader).
- Senior traits: NaturalPriestSkill 2, StrongFaith 2, plus the faith's rank: Catholic PriestLevel 2 (Cardinal) + PriestCatholicDoctrine, Orthodox PriestLevel 1 + PriestOrthodoxDoctrine, Oriental PriestLevel 1, Muslim PriestIslamicDoctrine, Baltic PaganPriest 2, Sun MesoPriestLevel, Spirit NativePriestLevel. Others: StrongFaith 1 (+ Bishop for Catholics, PaganPriest 1 for Baltic). All CharacterAges 1, PriestTurnsAlive 2.
- Agent limits: all 117 agent_limit values in the EDB doubled (FACTOR in the script).
- Install: `py -3.13 tools/install_clergy.py [--dry]`, rollback `--rollback backup-clergy-…`. Shares the EDB with the BB realm stage: whichever installs second must be rebuilt first (the hash guard refuses otherwise).
