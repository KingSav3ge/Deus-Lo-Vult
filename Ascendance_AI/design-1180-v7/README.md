# DLVA AI personalities v7 (staged 2026-12-02, not installed)

v7 gives real personalities to the eight 1180 factions that start dead and are being woken
(Makuria, Cumans, Hejaz, Persians, Berbers, Utes, Apacheans, Chichimecs). Until now they carried
generic placeholder profiles with no rivals or partners and the `balanced smith` header.
It also adds two rules to the living-personality script.

## What changes

| Faction (profile key) | Header pair | Style | Rivals | Partners |
|---|---|---|---|---|
| makuria | religious mao | defensive | Ayyubids | Byzantium |
| cumans | balanced genghis | frontier | Kyiv, Byzantium, Hungary | Bulgaria, Georgia |
| hejaz (hedjaz) | religious smith | defensive | Jerusalem | Ayyubids, Abbasids |
| persians | bureaucrat genghis | pragmatic | Khwarezm, Georgia, Abbasids | Rum |
| berbers (Banu Ghaniya) | sailor genghis | regional | Almohads | Abbasids, Ayyubids |
| utes | balanced mao | defensive | Ancestral Pueblo | none |
| apachean | balanced mao | frontier | Ancestral Pueblo, Northern Plains | none |
| chichimeca | balanced mao | frontier | Tarascans, Tlaxcalans, Mexica | none |

The reasoning for each is in `design-wake.json` (`why`). It is a design summary from general
historical knowledge, not cited research.

Behaviour-type moves (`type-assignments-v7.json`): Hejaz leaves steppe_raider for client_survivor,
Berbers for successor_remnant, Utes for highland_defender. As a result, their M2EX betrayal tags
become loyal, loyal and steadfast (they were treacherous).

Script rules (`reigns7_template.nut`, a copy of v6.2 with 4 small edits):
- **No horses in the Americas.** Mesoamerican and nativeindian factions (28 of them) never take a
  cavalry troop persona (genghis, henry, subotai, saladin, arslan, wyvadslaw). Their cavalry knob is
  capped at 0, and they never become a steppe horde when they grow.
- **Landlocked factions never go naval.** If `hasSeaAccess` reads false, the sailor economic persona and
  the doge, knud and roger troop personas are skipped.

## Staged files (in project files under personalities-1180-v7/runtime)

| Install path | Change from live |
|---|---|
| `mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\descr_campaign_ai_db_ex.xml` | Only the 8 asc_ labels differ. All 143 labels are present, including the 30 asc_type_ labels. |
| `...\imperial_campaign\campaign_script.txt` | 3 betrayal tags (berbers, hejaz, utes) |
| `...\imperial_campaign\descr_strat.txt` | 8 faction header lines only |
| `script\modules\dlva_ai_reigns.nut` | v7 data + the two rules |

descr_strat was staged against live cc9b7fb6. Other threads are editing it, so at install time
re-run `tools/apply_native_ai_types.py --design Ascendance_AI/design-1180-v7/design-wake.json` on
whatever is live then. The tool only touches the header lines.

## Rebuild

    python -I -B Ascendance_AI/design-1180-v7/build_v7.py --runtime-db <live db> --runtime-script <live campaign_script> --output OUT
    python -I -B tools/apply_native_ai_types.py --strat <live descr_strat> --output OUT/runtime/data/world/maps/campaign/imperial_campaign/descr_strat.txt --design Ascendance_AI/design-1180-v7/design-wake.json
    python -I -B Ascendance_AI/design-1180-v7/build_reigns_v7.py --v7 OUT --runtime-strat OUT/runtime/.../descr_strat.txt --traits <live traits> --ancillaries <live ancillaries> --sm-factions <live descr_sm_factions> --output OUT2
    python -B Ascendance_AI/design-1180-v7/simulate_v7.py OUT2/runtime/script/modules/dlva_ai_reigns.nut 20

## Checks

- Rebuilding the database reproduces live e104d814 everywhere except the 8 changed labels (compared label by label).
- Simulation (`SIMULATION.json`, 20 campaigns × 400 turns each, with 70, 78 and 92 factions alive):
  - At most 4 factions share a temperament, ambition or persona pair, and at most 2 share a full behaviour signature.
  - With 78 alive, there are at least 77 distinct behaviours at once.
  - No American faction ended a campaign with a cavalry persona.
- Not verified: Quirrel compile (building it was not allowed here), engine load, hasSeaAccess, campaign
  start, AI behaviour, end turn, save/reload.
