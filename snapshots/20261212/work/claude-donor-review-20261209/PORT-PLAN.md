# Tsardoms 3.0.15 + BCBuff 3.0: Mod Features port plan (12-09, read only)

Sources read:
- `Sources/Tsardoms-3.0.15/Tsardoms-3.0/eopData/eopScripts` (M2TWEOP Lua)
- the BCBuff 3.0 `campaign_script.txt`. Variants A and B (`data`, `data (1)`) carry the same scripts.

Nothing is staged. Staging waits for Ian's 5-turn test. Each port is a fresh Squirrel module on `::dlvaInc` / `::dlvaUI.kit`, not a translation. Credit: Tsardoms team (decisions, titles, garrisons), vsivak and WeekendGeneral (BCBuff).

## Already covered in DLVA (no port)

| Donor feature | DLVA today |
|---|---|
| Tsardoms bank loans (Florentine, Jewish families) | dlva_realm loans: 10,000 each at an economy-based rate, a 10% repayment fee, and up to 10 loans |
| BCBuff capital-move fee | dlva_realm |
| Siege militia | dlva_realm `militiaStep` (capital and home towns under siege) |
| Settlement and ruler titles | dlva_titles: 1,047 lordships plus ruler and heir titles by culture and faith |
| Religion-change decisions | dlva_faiths, faith ways, Krewo baptism |
| BCBuff "select heir king" cheat prevention | Not needed. It strips an `inherit`-type `heir_crown` ancillary from the leader, and DLVA's only inherit ancillary (`heir_orb`) is commented out, so the exploit does not exist |
| Tsardoms "expanded diplomacy" | Its only action is the army lease, which is folded into decision 3c below |

## Worth porting, in recommended order

### 1. Realm ranks: county, duchy, kingdom, empire (Tsardoms Factional_Titles)
- **What the donor does:** each turn every faction gets a rank from its settlement count, with key-city overrides. Serbia at 10+ towns becomes "Kingdom of Serbia"; holding Constantinople makes it "Tsardom of Serbs and Romans". The faction's displayed name and the leader and heir title strings change to match, by culture: Zupan, Knez, Kral, Tsar; Bey, Sultan; Noyan, Khan, Khagan.
- **DLVA gap:** ruler titles are fixed (always "King of England"), and the realm name never changes.
- **Port:** extend dlva_titles with a rank tier from `f.settlementCount` plus a short table of seat overrides. It writes `Faction.displayName` (read/write in M2EX) and renames the `dlva_ruler_*` / `dlva_heir_*` records, which dlva_titles already does.
- **Coordination:** the culture word lists come from the TITLE-NAMES.csv groups. Coordinate with Factions (names) and dlva_formables, which must win when a formable is founded.
- **Size:** medium. Risk: low; names only, re-applied on load.

### 2. Decisions panel (Tsardoms Decisions)
A generic list of decisions. Each has a condition, an effect with a tooltip, and a revoke option, and they are shown in a new ::dlvaUI.kit panel ("Decisions"). The donor families, mapped to 1180:
- **a. Merchant-republic privileges.** Venice, Genoa or Pisa: an alliance and standing gain, about 40% less trade income while it lasts, and the rival republics sour. Revoking reverses it. The income cut goes through a per-turn treasury correction, the same way the donor's ExpandedEconomy settles the difference.
- **b. Grant a vassal state.** Gift one of your regions and one of your generals to recreate a dead faction as your protectorate (`changeOwner`, `switchFaction`, `setStance` protectorate). This fits DLVA's 187+ slots, breakaways and formables very well. A region gate (hidden-resource or culture match) decides who can be restored where.
- **c. Lease an army.** A vassal or ally with standing above 0.5 lends one of its armies, which shadows one of yours for N turns, at a standing cost of 0.2.
- **d. Unique 1180 decisions.** These use the donor patterns, but the content is new: rebuild a fort at a historical chokepoint (`createFort`-style; Hexamilion or the Iron Gates), buy over a warlord (Momchil becomes, say, Ivan Asen or Isaac Komnenos of Cyprus), and declare a ghazi or holy war.
- **Size:** large (framework plus content). Risk: medium; the vassal-state flow touches ownership and characters, so it needs a console test (T-series) before install.

### 3. Peace-time town garrisons (Tsardoms Garrisons)
- **What the donor does:** at the owner's turn end it spawns 4 free garrison units by settlement tier and faction (large town through citadel; capital always), only when the settlement holds fewer than 4 to 8 units. It deletes them at the owner's turn start, so they cost no upkeep and can't march. Wounded garrison units are remembered and heal 10% a turn.
- **DLVA gap:** militia appears only under siege, and only at capitals and home towns.
- **Port:** a `garrisonStep` in dlva_realm using the settlement's own garrison unit types (`garrisonTypes`) and a tier table.
- **Coordination:** Codex's 12-07 world-garrisons work and Builds (unit choice). On 950+ settlements, gate it to towns of large-town level and up, and cap it per turn.
- **Size:** medium. Risk: medium (save state, unit count, AI behaviour), so test on one faction first.

### 4. BCBuff governor and captain house rules (opt-in, player only)
- **Governor:** while a governor is in residence, the player cannot manage that settlement (`filter_settlement_commands`); the governor's assistant runs it. This is offered once as a yes/no card. Port: `autoManage*` exists only per faction in M2EX, so the per-settlement lock needs a check that the script command works through `runScriptCommand`. Small.
- **Captain:** an army led by a non-family captain automatically withdraws from sieges and pitched battles the player starts, so only family generals can lead attacks. It is opt-in. Port: hook the pre-battle and siege scroll events, or refuse the attack order. Small to medium, depending on which M2EX events exist.

### 5. Itemised finance screen (Tsardoms ExpandedEconomy)
- The finance tab lists each income and expense line with named modifiers (loans, privileges, events).
- Port as a section of the Realm panel's Treasury tab, using the M2EX faction economy fields (`tributesIncome`, `tributesExpense` and the rest).
- Size: small. Useful once decisions add modifiers.

## Not for Mod Features (flagged for other threads)
- **BCBuff 1180 narrative events:** Andronikos' coup (turns 10 to 18), Isaac Komnenos and Cyprus, the Bulgarian revolt of 1185 (Ivan Asen), the Ghorid invasion, Khitan conversion and Prester John, Rus unification, Greater Armenia and the Zengid dream. These are the same start year as DLVA and strong content. The relevant threads are cultures and religions and the historic events work. They are script-language ports and need faction remapping, since BC reuses vanilla faction names.
- **BCBuff money-AI and difficulty modifiers:** AI Personalities.
- **Tsardoms bodyguard ranks** (leader, heir and nobles get upgraded bodyguards on coming of age, marriage or becoming heir): Builds, Ancillaries and careers.

## Addendum (12-09 16:40Z): EBII 2.4a regional recruitment and government buildings (ideas only)

BCBuff paths moved to `Sources/BCBuff/data/data` and `Sources/BCBuff/data (1)`. Nothing above changes.

### What EBII does
- **Government buildings are the only source of troops.**
  - 30 `gov*` chains, one per faction (govrome, govcarthage, govsaka …), plus `govallied` and `govslave`, hold all 28,392 of EBII's recruit pools.
  - 27,645 of those pools are gated by hidden-resource region tags (`punic`, `libya`, `numidia`, `greek1`, `hr_a` to `hr_j` and others) and by reform event counters.
- **One government per region, chosen by the player.** From a precursor level (`carthageprec`) the player picks one exclusive branch:
  - Native Administration: the local troops of that region at low rates (0.03 to 0.09 a turn), plus law.
  - Colony / kleruchy: the faction's own core troops, plus culture shift.
  - Governor / allied polis: taxes and order, few troops.
  - Council or royal capital: for core regions (`hidden_resource royal_core`).
  
  `govallied` and `govslave` block the rest. The choice is the region's political settlement, and it decides both who you can raise there and how fast the region assimilates.
- **descr_recruitment.xml** is only the base-game slot file. EBII makes retraining cost 5 slots and makes capture harsher on pools (lost / occupy / sack / exterminate: 25 / 50 / 75 / 100%). DLVA already sets the same knobs in descr_campaign_db: 2 recruit slots, 3 retraining, 10 / 20 / 45 / 100.

### What DLVA has
DLVA already gates 1,636 of its 7,378 recruit pools by hidden resources (the 12-04 regional tags and the 12-07 culture-units). What it lacks is the choice: regional troops come with ordinary military buildings, regardless of how the province is ruled.

### Port idea (Mod Features, with Builds and Units owning the EDB)
- **6. Province administration.** Add one small EDB chain per culture group, not per faction, with 3 or 4 mutually exclusive branches. Each is built once per settlement from a precursor:
  - Native rule: local regional pools from the existing tags, +law, slower culture conversion.
  - Settlement / colonists: the owner's core pools, faster conversion, −law for a while.
  - Royal governor: +tax and +order, no extra pools.
  - Capital council: home regions only.

  A Squirrel helper does three things: it explains the choice on conquest, it remembers the branch across ownership changes (a captured province keeps native rule but loses colonists), and it lets the AI pick a branch by personality, since the AI ignores exclusive-branch logic otherwise.
- **Cost:** medium-large. Most of it is EDB content, about 4 chains × 15 culture groups, so it should follow the roster-parity rule (equal count and ability).
- **Risk:**
  - EDB size and level-count limits: check the M2EX caps before building.
  - AI recruitment depends on the helper, so test with one culture group first.
- **Optional quick win:** raise `percentage_pool_reduction_*` towards EBII's 25 / 50 / 75 so conquest bites harder. One campaign_db edit, best after the 5-turn test confirms pools behave.
