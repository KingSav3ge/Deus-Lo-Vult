# DLVA AI v6: living personalities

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
