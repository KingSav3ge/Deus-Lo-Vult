# DLVA AI v6: living personalities

> **Superseded by design-1180-v7.** The v6 template uses `base` (a Squirrel reserved word) and does not compile in M2EX. Build the module with design-1180-v7/build_reigns_v7.py.

v6 is built so that every campaign plays out differently. Each faction's behaviour is the sum of six layers. Every layer is a vector over 30 knobs, all defined in `personality_data.py`:

| Layer | Count | When it changes |
|---|---|---|
| Base type (v4 decision tree) | 30 | never |
| World era | 12 | campaign start, then every 60 turns |
| National ambition | 36 (9 aimed at a named rival or partner) | campaign start; shifts after heavy losses, big conquests or excommunication (at most every 20 turns) |
| Ruler temperament | 44 | every succession, from the leader's attributes, traits, base type and a per-campaign roll |
| Quirks | 121 real DLVA traits, plus Hates/Fears toward 25 realms and the faiths | every succession |
| Mood | 8 (triumphant, humiliated, expanding, shrinking, excommunicated, rich, bankrupt, beleaguered) | every turn, measured against the reign's start |

That gives 570,240 combinations of type, era, ambition and temperament before traits, moods and personas are counted.

The sum of the layers drives:

- the building and troop personas;
- the betrayal tag;
- the agent and region biases, set in `aiTurn`;
- per-faction invasion priority, peace, alliance, protection, defensive posture and raids, set in `calculateLtgd`;
- extra targeting from ambition targets, hated and feared realms, hated faiths and the last foe.

**Variety.** Ambitions and temperaments that other living factions already hold score lower, with hard caps of about n/36 + 2 and n/44 + 2. Persona pairs are capped at 4.

**Messages.** The player gets a scroll (`showHistoricEvent`) for:

- a succession or ambition change in their own faction or a neighbour;
- a new era;
- a "world in this age" summary at campaign start.

**Simulation.** `simulate_v6.py` ran 20 campaigns of 400 turns with 70 living factions. In the worst case, at most 3 factions shared a temperament or an ambition, and at most 2 shared a behaviour signature. At least 69 of the 70 factions behaved distinctly at any time. Each faction started with 16 to 20 different personalities across the 20 campaigns (the median was 20). The full results are in `SIMULATION.json`.

**Build.** `python -I -B build_v6.py --runtime-strat <installed descr_strat> --traits <installed export_descr_character_traits.txt> --output <new dir>`

**Install.** It replaces `<game>\script\modules\dlva_ai_reigns.nut` (v5). A copy of v5 is in `personalities-1180-v6/backup-v5`.

**Not verified.** None of this has been checked in the engine yet:

- Quirrel compile and engine load;
- the event payload names and trait iteration;
- the persona and attitude writes;
- the `showHistoricEvent` argument order;
- counter persistence;
- how the AI actually plays.

Check `system.log.txt` for `[REIGN]` lines.

## v6.1: every leader trait, retinue and relationship

v6.1 reads every leader trait and retinue member, not just a hand-picked list:

- **Traits:** all 468 family traits (1,073 levels) count, not just 121. Each level's in-game effects (Command, Piety, Chivalry or dread, Trading, Subterfuge, Law and 40 more) become knob values through `EFFECT_KNOBS`. The hand-tuned `TRAITS` flavour is added on top.
- **Retinue:** all 695 ancillaries with effects count, plus a small pull from the ancillary's type (relic, military, academic, court, money, naval and so on).

**Relationships with named realms.** 221 traits and 8 ancillaries now create relationships, read from `Combat_V_Faction_*` effects and trait names. Between them they name 30 realms:

| Kind | Traits | Source |
|---|---|---|
| Hate | 32 | Hates* |
| Fear | 31 | Fears*, or a negative combat effect |
| Blood feud | 26 | Vendetta* |
| Contempt | 57 | Vanquisher*, SonVanquisher*, or a positive combat effect |
| Kinship | 75 | Royal_Blood_*, Royal_Relation_*, Wifeis* |

The effect of each relationship on how the AI treats that realm:

- **Hate:** a stronger push to invade, and no alliance.
- **Blood feud:** a much stronger push to invade, never seeks peace, and no alliance.
- **Contempt:** a mild push to invade.
- **Fear:** a weaker push to invade, and it seeks peace.
- **Kinship:** a weaker push to invade, seeks an alliance, seeks peace when the tie is strong, and accepts protection.

**Living memory, which covers all 92 factions:**

- **The ruler's wife's homeland** counts as kinship.
- **The realm's battle record against each faction** (`battleStatsVs`) outlives any one ruler. Repeated victories breed contempt. Repeated defeats breed a grudge in an aggressive reign and fear in a timid one.

**Succession message.** The scroll now names up to three of the ruler's relationships, for example "He is in blood feud with Venice and is kin to Hungary".

The quirk weight drops from 0.35 to 0.25, because far more traits now count. The simulation is unchanged: at most 3 factions share a temperament or an ambition, and at least 69 of 70 behave differently at any time.
