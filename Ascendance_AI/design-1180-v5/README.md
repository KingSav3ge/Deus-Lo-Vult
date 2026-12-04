# DLVA AI v5: reigns (leader-driven personalities)

Each faction keeps its v4 behaviour type (the decision tree in its `asc_*` AI label). Each **ruler** adds one of 16
temperaments (`temperaments.py`): conqueror, tyrant, chivalric king, zealot, devout, statesman, merchant prince, builder,
cautious, schemer, young hothead, avenger, seafarer, reformer, weak ruler, glory seeker.

When a leader takes the throne (`BecomesFactionLeader`), the M2EX script module `dlva_ai_reigns.nut` scores him on command,
chivalry or dread, piety, authority, management, loyalty, age and sea access, adds the base type's leanings and a
deterministic roll, then penalises what other living factions already hold:

- at most about one sixteenth of living factions plus one (minimum 3) per temperament;
- at most 4 per economic/military persona pair, and at most 2 per full personality (temperament plus pair).

Simulation (`simulate_v5.py`, 70 living factions, 400 turns, 5 seeds, worst case): at most 5 factions shared a temperament,
4 a persona pair and 2 a full personality. There were always at least 45 distinct full personalities, and all 16 temperaments were in use.

The temperament drives the following through M2EX:

- the building and troop production personas (`aiBuildingPersona` and `aiTroopPersona`);
- the betrayal disposition, by shifting the v4 tag (`set_ai_personality` via `runScriptCommand`);
- agent and region-mix production biases, set in the `aiTurn` hook;
- stances towards every faction, set in the `calculateLtgd` hook: invasion priority multiplier, holy-war, vengeance and
  strike-the-distracted bonuses, wants peace, alliance and protection, defensive posture, and raids.

Choices persist in event counters `dlva_reign_<faction>`. Troop persona indices are calibrated on a fresh campaign
from the descr_strat header words, because the engine's index order is undocumented. The 14 extra troop personas stay off
(`USE_EXTRA_TROOP_PERSONAS`) until `sq ::dlva_reigns_probe(i)` confirms them.

Build: `python -I -B Ascendance_AI/design-1180-v5/build_v5.py --runtime-strat <installed descr_strat> --output <new dir>`.
Install target: `<Medieval II Total War>\script\modules\dlva_ai_reigns.nut`. This is a new file. Delete it to undo.

Not verified: Quirrel compile, engine load, event payload field names, persona and attitude writes, counter persistence, play behaviour.
Check `system.log.txt` for `[REIGN]` lines.
