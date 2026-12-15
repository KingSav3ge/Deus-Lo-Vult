# Donor AI ideas: BCBuff 3.0 and Tsardoms 3.0.15 (read-only study, 2026-12-09)

Nothing here is staged or installed. Both donors run on other engines: BCBuff is vanilla campaign_script, and Tsardoms is Lua on M2TWEOP. I take only the ideas. Every M2EX member named below was checked against `work/m2ex-capabilities/api.d.nut.20261031` (`api_compact.txt`); I give the line numbers where they help.

Sources read:
- BCBuff 3.0 variant B: `Sources/data (1)/data/world/maps/campaign/imperial_campaign/campaign_script.txt`, sections 2, 5 and 7, plus its `export_descr_unit.txt`.
- Tsardoms: `Sources/Tsardoms-3.0.15/Tsardoms-3.0/eopData/eopScripts/` `StratAIConfig.lua`, `AIArtilleryAssistance.lua`, `ShieldBearersAIEnhancement.lua` and `luaPluginScript.lua` (the wiring).

## Ranked list

| # | Idea | Source | Home | Worth it? |
|---|---|---|---|---|
| 1 | Siege-kit rescue for stalled AI besiegers | Tsardoms artillery assistance | dlva_ai_armies | Yes. Cheap, fixes a known AI weakness |
| 2 | Siege template trigger from the AI's own invasion plan | Tsardoms artillery + DLVA templates | dlva_ai_armies | Yes. Uses data we already ship |
| 3 | Coalition against runaway realms, not cash | BCBuff "nerf factions" | dlva_ai_reigns (calculateLtgd) | Yes. A fair rubber band |
| 4 | Underdog purse, scaled by difficulty | BCBuff "buff Egypt" + money AI | dlva_ai_reigns or the economy thread | Maybe. Only small, capped and tied to difficulty |
| 5 | War upkeep for armies in enemy land | BCBuff warcost | Economy / Mod Features | Maybe. Applies to everyone; check against the -25% income pass |
| 6 | Prize settlements per faction | Tsardoms historic goals | dlva_ai_reigns | Partly done already; small extension |
| 7 | Recruit priority offsets per role | BCBuff EDU | EDU (Builds) | Low. M2EX's lever is global per unit type; per-faction steering already exists |
| 8 | Mercenary desertion when broke | BCBuff section 2 | Economy | Low |
| - | Start-of-game AI cash lump | BCBuff money AI | - | No. DLVA sets denari per faction in descr_strat, and the 12-09 tribute flood shows cash lumps distort |
| - | Coordinated offensive ("shield bearers") | Tsardoms | - | No. Tsardoms disabled it; it kills garrison units and overrides engine moves |
| - | Easy-mode player purse | BCBuff difficulty | - | No. The engine already scales by difficulty |

Found while checking (an existing bug, not a donor idea): dlva_ai_reigns writes agent biases (`spyBias`, `priestBias`, ...) on `FactionProductionAi`. M2EX has those only on `RegionProductionAi` (api lines 2146-2184). The faction-wide calls are `agentBias(agentType)` and `setAgentBias(agentType, value)` (lines 1676-1700). The 12-09 launch log shows the result: "priestBias not readable" and the same for merchant, diplomat, spy, assassin and admiral. So the personality agent mix never applies. The fix is small (use setAgentBias with `::Enum.CharacterType` values) and belongs in the next reigns build. The same function also writes `militaryRegionCount` and the other region counts, which the API marks read-only; check that it doesn't silently do nothing.

## 1. Siege-kit rescue (Tsardoms `AIArtilleryAssistance.lua`)

**What it does:** on `onStartSiege`, if the besieger is AI, has a unit with the `artillery` attribute, and the target is a player settlement, it adds +2 rams and +2 ladders. The point is that the AI parks artillery stacks outside walls and never builds kit.

**M2EX mapping:**
- Hook: `startSiege` (an engine hook taking the map coordinates, M2EX-CAPABILITIES §3), or a `FactionTurnStart` sweep over the faction's armies.
- Read: `Army.siege` (non-null while besieging), `Army.siegeTurns`, `Army.siegeQueueCount`, `Army.besiegedSettlement`, `Army.ramsBuilt`, `Army.laddersBuilt`, `Army.towersBuilt` (all read/write, api lines 19-75), and `UnitType.hasAttribute`.
- Write: `ramsBuilt` / `laddersBuilt` (+1 ram, +2 ladders).

**DLVA version (fairer than the donor's):** apply to any AI besieger, whatever the target, but only when it has stalled: `siegeTurns >= 2`, `siegeQueueCount == 0`, and no rams, ladders or towers. Once per siege. Log `[ARMIES] SIEGEKIT`. That way it helps AI-vs-AI wars progress too, rather than only targeting the player.

**Worth it:** yes. It's about 30 lines in dlva_ai_armies, plus a `siege_kit` setting with a console toggle. Test it with a scripted siege in the 5-turn follow-up.

## 2. Siege template trigger

**What it does (DLVA idea, prompted by the donor):** while the AI plans an invasion, it should field a siege-capable army instead of rolling siege templates at random.

**M2EX mapping:**
- In `calculateLtgd`, read `FactionLtgd.policy` (0 intense war, 1 normal war), `attitudeTowards(id).invadePriority` / `.invasionType`, and `invasionTargetPriority(regionId)` (lines 1642-1663).
- If the top target's settlements have walls (`Settlement` level / `towerLevel`), set a per-faction flag that dlva_ai_armies reads. The flag raises the `siege` purpose weight (×1.6) and the `siege` role bias for the next 8 turns.
- dlva_ai_armies already has `W_*` purpose weights, `pick_core`, and `steer_bias` through `setRecruitBias`. This only adds one more weight source.

**Worth it:** yes. It also fixes a sim oddity, where siege cores came up in peace. Small: it adds a shared root-table flag `dlva_war_plan[nm]` written by reigns, or computed in armies from the ltgd it already receives.

## 3. Coalition, not cash (BCBuff "NERF FACTIONS")

**What it does:** if France holds 10 or more settlements by turn 30, its king's purse drops by 5,000 and Egypt and the Timurids get 25,000 each. Poland, Yemen and the Saxons get the same treatment. It's hard-coded per faction and gives free money.

**M2EX mapping:**
- In `calculateLtgd`, for each AI faction, look at neighbours whose settlement count passes about 2.5 times their start count (reigns already tracks `regionsAtStart` / `settlementCount`).
- Raise `FactionAttitude.allianceAgainstPoints` and `desirePoints` towards that faction, and lower `wantsPeace`.
- Use `FactionPairAiStats.isStrongestNeighbour` (lines 1665-1675) to keep it local.
- No money moves.

**Worth it:** yes. It fits the reigns "fear" mood and works the same whether the runaway is the player or an AI. It needs a cap so the player isn't dog-piled on every difficulty: scale it by `campaignDifficultyOf(localFactionId)` (line 484), off on easy.

## 4. Underdog purse (BCBuff "BUFF EGYPT AI" + "MONEY AI SCRIPT")

**What it does:**
- Ayyubid AI cash: +10,000 at 8 or fewer settlements, +20,000 at 5 or fewer, +30,000 at 3 or fewer.
- Per-faction one-off AI lumps (10,000-47,000).
- A one-off per-faction AI king's purse raise (`increment_kings_purse`, +1,000 to +5,500, applied once).

**M2EX mapping:**
- `Faction.kingsPurse` (read/write, the fixed per-turn royal income, line 1483), `Faction.money`, `netIncome`, `economyAt(n)`.
- Difficulty: `campaignDifficultyOf(id)`.
- The engine's own AI help is in `::difficulty` (`incomeModifierAi`, `incomeBonusAi`, lines 3021-3050). It's read-only (re-derived each turn), so read it and don't stack on top of it.

**DLVA version:** AI only, and only when a realm is collapsing: fewer than half its start regions, and the treasury below a recruit floor. Set `kingsPurse` to a stored baseline plus a temporary bonus of up to 25% of baseline × a difficulty factor (0 on easy and normal, 1 on hard, 1.5 on very hard), and remove it once it recovers. Never a lump. The baseline is kept in counters so a reload doesn't stack it.

**Worth it:** maybe. The 12-09 economy pass just cut income 25% and the tribute fix removed cash floods, so watch the 5-turn test treasuries first. If AI realms go broke and stop recruiting, do this; if not, skip it.

## 5. War upkeep (BCBuff "Warcost")

**What it does:** every general who ends a turn in enemy land, outside a settlement and not besieging, costs 100. A besieger costs 250 for 2 factions but *gains* 250 for 26. That looks like a sign slip in BCBuff rather than a design choice.

**M2EX mapping:** at `FactionTurnEnd` (or `CharacterTurnEnd`), walk `Faction.army(i)`. Get the tile region with `game.tileRegionId(x, y)` and its owner with `game.regionOwner`. Check the war state via `Campaign.diplomacyWith(a, b).state == 600`, the same fix as verify bug 3. Then subtract from `Faction.money`.

**Worth it:** maybe, as an economy feature for everyone, player included. It adds a cost to long campaigns and makes AI raid stacks pricier. Owner: economy / Mod Features, not AI. Check it against the -25% income pass.

## 6. Prize settlements (Tsardoms `StratAIConfig.lua`)

**What it does:** sets EOP global AI factors (`nonBorderFactor 0.1`, `moveCostFactor 2`). Per faction it sets target factions ×2.0, aid factions ×2.5 and named prize settlements ×2.2, plus a vassal mode that protects the player overlord.

**M2EX mapping:** reigns already does the faction half. Ambitions with named targets, rivals/partners, holy war, feuds and kin all feed `FactionAttitude.invadePriority` / `wantsAlliance` in `calculateLtgd` (reigns7_template.nut lines 838-915). M2EX has no per-settlement factor. The nearest levers:
- Raise `invadePriority` towards the owner of a prize settlement while that faction holds it.
- `FactionLtgd.navalTargetRegionId` for overseas prizes.
- `RegionProductionAi.setHint` for the defending side.

The global factors have no M2EX equivalent.

**Worth it:** partly. Add a `prizes` list per faction to the reigns DATA (Jerusalem for crusaders and Ayyubids, Constantinople, Rome, Baghdad, ...) and a +100 to +200 invade bonus towards whoever holds one. Small and historical. The Factions/EU5 references can supply the lists.

## 7. Recruit priority offsets (BCBuff EDU)

**What it does:** variant A sets every unit's `recruit_priority_offset` to 1. Variant B grades it: 0 for missile and light units, 3 for spears and heavies, 6 for cheap tribal units, 9-15 for elite and bodyguard cavalry, and 18 for ships and some levies.

**M2EX mapping:** `UnitType.recruitPriorityOffset` is read/write (line 2748), but it lives on the unit TYPE, is shared by every faction, and isn't saved. So it can't express per-faction templates. Per-faction steering is already `FactionProductionAi.setRecruitBias(category)` (used by `steer_bias`) plus direct queueing. The live EDU already has graded offsets (10 / 20 / 0 / 15 / 30 / -5).

**Worth it:** low. At most, a one-off EDU tune by Builds and Units if the 5-turn log shows the engine AI over-buying one class, such as ships.

## 8. Mercenary desertion (BCBuff section 2)

**What it does:** at a treasury below -10,000, there's a 20% chance per turn that all of the faction's mercenaries are disbanded.

**M2EX mapping:** at `FactionTurnStart`, check `Faction.money < -10000`. Then walk the armies and disband units whose type is mercenary. Unit removal members need checking before any build.

**Worth it:** low. It's a debt brake for everyone; leave it to the economy thread if debt shows up in testing.

## Not worth taking

- **Start cash lumps:** they duplicate descr_strat denari and recreate the 12-09 cash-flood problem.
- **ShieldBearersAIEnhancement:**
  - Tsardoms requires it only in its BACKUP and test plugin scripts, so the live plugin never loads it.
  - It deletes garrison units above 4 in interior cities, merges stacks, and force-moves generals.
  - That overrides the engine's planner with its own; M2EX's design favours biasing attitudes and policy.
  - Its region-scoring idea is the only keeper: enemy regions bordered by many of ours, core lands, under AI control. It's already approximated by `invasionTargetPriority`.
- **Easy-mode purse:** the engine already applies `::difficulty`. Adding more would double up.

## Suggested order after the 5-turn test

1. The reigns agent-bias fix (existing bug).
2. Siege-kit rescue (#1) and the war-plan siege trigger (#2), together in one armies build.
3. Coalition (#3).
4. Prize settlements (#6).
5. Underdog purse (#4), only if test treasuries show broke AIs.
