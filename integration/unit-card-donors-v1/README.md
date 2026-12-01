# Unit card donors v1

Claude, 2026-12-01, baseline `1bce76fa19d85157ad148284a803ee1ee5e90bb1`. Add-only packet; no selected source file changes.

## Problem

New DLVA factions have no base-game card fallback, and their folders under `data/ui/units` and `data/ui/unit_info` lack cards for units they can recruit or start with. Original M2TW ids (england, france, venice and so on) are left alone because the base game supplies their own cards.

## Method

`plan_cards.py` lists every missing `#<dict>.tga` card and `<dict>_info.tga` for recruitable or starting units. Recruitable means named in an EDB recruit_pool by faction or culture, and owned in EDU. It picks a donor file that already exists in the same mod: first the faction's legacy folder (castile←spain, georgia←timurids, novgorod←russia…), then the first other folder alphabetically. Nothing outside the mod's own `data/ui` is used. `apply_cards.py plan|apply|rollback` copies only into empty slots, checks donor hashes, refuses while the game runs, and writes a receipt. Rollback deletes exactly the receipted files if they are unchanged.

```
py -3 -I -B plan_cards.py --mod <mod> --output-new <new dir>
py -3 -I -B apply_cards.py plan --mod <mod> --plan <new dir>/PLAN.json
py -3 -I -B apply_cards.py apply --mod <mod> --plan <new dir>/PLAN.json
py -3 -I -B apply_cards.py rollback --mod <mod> --plan <new dir>/PLAN.json
```

## 1.16 install plan (staged, not applied)

188 fills; `plan` check passes (no target present, all donor hashes match). By faction: Castile 61, Almohads 24, Lombard League 22, HRE 15, Ayyubids 14, Rum 12, Novgorod 9, Georgia 6, Cilicia 4, plus one or two each for the Italian republics, Leon, Navarre and others. Plan at `Documents/DLVA/work/claude-1-16-fixes-staged-20261201/unit-cards/PLAN.json`.

## Limits

- A donor from another faction's folder carries that faction's colours. It is an interim fill, not final art.
- 88 slots have no mod-local card anywhere, so they stay empty: Rum 25 (Turkish line), Almohads 19, Ayyubids 15 (Mamluks), Castile 12 (Santiago, Almughavars, Conquistadores, Tercios), Hejaz 11 info cards, and a few more. These exist only in base-game packs. DLVA policy forbids base-pack fallback, so they need sanctioned mod-local art.
- Not observed in game. Whether M2EX shows a blank or crashes on a missing card was not tested.
