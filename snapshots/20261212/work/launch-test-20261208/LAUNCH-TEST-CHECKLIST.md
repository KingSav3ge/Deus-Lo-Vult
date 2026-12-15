# DLVA 5-turn confirmation run (fresh 1180 campaign), updated 2026-12-09

The 8 December launch proved the mod loads and plays two turns. This run checks the fixes made afterwards: grain, realm crises, vassal treasuries, young rulers and the building-reserve cleanup. It also covers the first field battle and siege with the 705-unit roster, and gives the AI army-templates thread the five turns of logs it needs before it can go live.

It takes about 30 to 40 minutes. Afterwards, one command reads the log.

## Before launching
- [ ] Every fix thread has reported its install done. If the economy balance stage (`claude-econ-balance-20261209`) is still only staged, note that, because it changes what to expect from England's income.
- [ ] Run the lint: `python dlva_logcheck.py`, then read the "Pre-launch lint" line. It must say `none`.
- [ ] Steam is running.
- [ ] Launch from the desktop shortcut (DLVA.bat). It copies the previous log to `logs\DLVA`. That folder does not exist yet, so the 8 December run was not started from the shortcut.

## In game
1. **New campaign, 1180, as England.** Start a fresh campaign, not a save, because grain and the realm grace period count from turn 1.
   - [ ] Write down England's treasury on turn 1. Read it from the top bar or the finance scroll.
2. **Turn 1, before ending it**
   - [ ] Open the family tree. Knud Estridsen (Denmark), Renier Monferratos (Byzantium, Maria Porphyrogenita's husband) and as-Salih Ismail (Zengids of Aleppo) should appear. All three are now age 18; on 8 December they were skipped as too young.
   - [ ] If a ruler under 16 shows a guardian (regency), note who it is.
3. **End turns 1 to 5**, accepting or declining events as they come.
   - [ ] **Grain:** no "Grain is rationed" cards or chronicle entries during 1180 (turns 1 to 4). On 8 December, 204 towns rationed by turn 2. From spring 1181, a few towns a season is fine.
   - [ ] **Realm crises:** no "Markets / Mines / Harbours / Farms / Roads are in crisis" or "flourishing" messages during the run. They are held back for 8 turns; on 8 December there were three crises in three turns.
   - [ ] **Treasury:** write down England's treasury on turns 3 and 5. There should be no "Money floods the realm" (inflation) message. On 8 December it fired after two turns, at over 50,000.
   - [ ] **Vassal treasuries:** on the finance scroll, tribute from England's vassals should be small, a few thousand at most. On 8 December Ireland alone paid 7,681 on turn 1.
   - [ ] The AI turns finish without a hang. On 8 December each took 10 to 12 seconds.
4. **Field battle (turn 2 or later).** Attack or defend in the open and fight it, not auto-resolve.
   - [ ] The battle loads, both armies have their units, models and cards, and the battle music plays.
   - [ ] Finish the battle and return to the campaign map.
5. **Siege.** Besiege a settlement and assault it (fight it), or fight off an assault on one of yours. Canterbury or Kerak is best: the building-reserve pilot only acts there and logs a line when it does.
   - [ ] The siege map loads, with walls, gates and siege equipment working.
   - [ ] Return to the campaign map.
6. **Optional, for the AI army-templates thread** (console, any turn):
   - `sq ::dlva_armies_show("france")` shows France's type, temperament and templates with weights.
   - `sq local p=::Campaign.current().factionByName("france").productionAi; for(local k=0;k<11;k++) print(k+" "+p.recruitBias(k))` prints 11 numbers.
7. Quit to the desktop normally, so the log ends cleanly. Do not load a save in the same session, so the log holds one campaign.

## Read the log
```
cd "$env:USERPROFILE\Documents\DLVA\work\launch-test-20261208"
python dlva_logcheck.py
```
It writes `LOG-REPORT-<time>.md` and `ARMIES-<time>.tsv` here. Besides the earlier sections (milestones, modules, crashes, missing files, per-install sections), it now has:
- **5-turn run table:** for each end-turn, the date and counts of grain rationing, famines, grain contracts, realm sector events, inflation warnings, tribute paid, AI army lines, reserve lines and pre-battle pictures. It counts only the last fresh campaign in the log.
- **Fixes to confirm**, each marked PASS, CHECK or FAIL against the 8 December numbers, with the owning thread:
  - Grain v4: no rationing in 1180 and no famine.
  - Realm crises: no sector events in the first 8 turns.
  - Treasury and inflation: no inflation warning, plus England's estimated income and upkeep by turn (35,040 / 10,179 on 8 December).
  - Vassal treasuries: tribute received by each overlord, and any payment over 4,000.
  - Young rulers and heirs: no "too young" skips, plus duplicate-name and child-link skips (the 7 priests are still open).
  - Building reserves: no "cleanup failed" lines (113 on 8 December), plus any pilot report from a siege at Canterbury or Kerak.
  - Tech diffusion: the latest [TECH] lines. This is a held item; on 8 December no faction had a tech.
  - Field battle and siege: battle phases seen in the log and errors after the first battle. The log may not prove a battle, so say in the thread which ones you fought.
- **AI army templates:**
  - DRY "would queue" counts per turn and the factions behind them
  - queue costs
  - the templates behind the picks, including quick relief, defence and raid templates
  - factions that picked a core template but never queued
  - every warning the module raised (recruitBias, setRecruitBias, money, queue)
  - `ARMIES-<time>.tsv`, all [ARMIES] lines with their turn, for that thread to decide on going live.

Run against the 8 December log, it marks grain, realm crises, inflation, young rulers and reserves as FAIL. That's expected, because the fixes came after that log; the run you play now should turn them to PASS.

Post the report in the project chat. Each fix line names its owner thread.

## Still open, not regressions
- 7 priests skipped for sharing a general's name, the Gertrud orphan record, 25 heirs outside their family trees, and a timber resource on an invalid tile (Factions / Map).
- Tech diffusion idle, and the unit registry is not found (Victory/tech).
- The AI army templates log only (dry run on) until this run's logs are read.
- `LabelsRedone fault (frame skipped)` lines about `labelBorderCityEnd`.
