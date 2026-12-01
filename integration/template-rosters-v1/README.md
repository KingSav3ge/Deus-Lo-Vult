# Template rosters v1

Claude, 2026-12-01, baseline `1bce76fa19d85157ad148284a803ee1ee5e90bb1`. Add-only packet.

## Problem

20 playable Old World factions recruit only mercenaries, plus peasant levies for Aragon, Leon, Navarre and Sweden. This is flagged `no_ordinary_regular_land_definitions` in `historical-registry/acceptance/1180-beta-v1/ROSTER.md`.

## What it does

`templates.json` gives each faction a culturally close template and drops the template's identity units:

- Aragon, Leon, Navarre ← Castile
- Brittany, Toulouse ← France
- Antioch, Tripoli ← Jerusalem
- Bohemia ← HRE, without the Teutonic and Imperial units
- Florence, Siena, Pisa, Genoa ← Lombard League
- Sweden, Iceland ← Norway (Iceland without knights)
- Wales ← England, without the English identity units
- Bosnia, Serbia ← Hungary, without the Magyar units
- Both Zengids ← Rum, without the Ottoman units
- Abbasids ← Ayyubids

General bodyguard units are never added. Ships are kept only where they fit.

`build.py` reads the installed mod and writes new copies of three files:

- `export_descr_buildings.txt`: adds the faction beside its template in each matching recruit_pool. 657 lines change.
- `export_descr_unit.txt`: appends the faction to each selected unit's ownership line. 164 lines change.
- `battle_models.modeldb`: copies the template's texture set for the faction on every model that has the template's texture set and lacks the faction's. Without that, its soldiers render as bare skeletons. It uses M2EX Studio's `m2studio/formats/modeldb.py` unmodified, read from the local Studio checkout.

It also writes `CARDS.json`, 1,203 card and info-card fills from the template's folders. Apply those with `../unit-card-donors-v1/apply_cards.py`. Running the build again on its own output changes nothing.

Units per faction: Aragon 38, Leon 40, Navarre 34, Brittany 44, Toulouse 44, Antioch 30, Tripoli 30, Bohemia 35, Florence 40, Siena 40, Pisa 43, Genoa 43, Sweden 41, Iceland 28, Wales 32, Bosnia 30, Serbia 32, Zengids 28 each, Abbasids 26.

## 1.16 install (staged, not applied)

| File | Before SHA-256 | After SHA-256 |
| --- | --- | --- |
| data/export_descr_buildings.txt | 9f885b1a2091be687b8800080e8208dec7a4d37e28a1cea769045d737683fe2f | 84e4b822a303fd24b79bd73cd478ada2ca1514eb061d9b355fd3af7eff40a3bb |
| data/export_descr_unit.txt | b25671361fb1ce4e47ab93911b29a0ea512747f135a1a64585f23ecccf188c16 | a0ffc89262736b5a417add0c600545de376bd6a5f924c97cc4055d0fac6f3a30 |
| data/unit_models/battle_models.modeldb | 143765468341615b9aea0f7ce56d1284a98afa9b3dbeb71cc4cf7ae8e32fa693 | e9823fe20ab789fabd54c0a363eb196a4a39c4093809c64809b66182cb83c7a7 |

Outputs and original copies: `Documents/DLVA/work/claude-template-rosters-staged-20261201/`. The card plan check passes: 1,203 rows, 0 problems.

## Limits

- A first pass by analogy, not a historical roster. Units keep the template's names and art, so Wales fields "Longbowmen" from English art and Aragon uses Castilian units. Local names and art come in the per-faction refinement.
- The picker special-unit lines from faction-picker-text-v1 name local units (for example "Bohemian Knights") that still do not exist.
- Strat-map EDU `era` lines (custom battle lists) are unchanged.
- Not observed in game: no recruitment panel, battle render or AI recruitment has been checked. The modeldb grows from 2.3 MB to 3.3 MB.
- The 21 Americas factions are not covered. They need their own unit definitions.
