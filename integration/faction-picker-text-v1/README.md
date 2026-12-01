# Faction picker text v1

Claude, 2026-12-01, baseline `1bce76fa19d85157ad148284a803ee1ee5e90bb1`. Add-only packet; no selected source file changes.

## Problem

In the 1.16 install, 52 of 65 playable factions have no `{ID_STRENGTH}` / `{ID_WEAKNESS}` and 51 no `{ID_UNIT}` row in `text/expanded.txt`. 41 have no `{IMPERIAL_CAMPAIGN_ID_TITLE}` / `_DESCR` in `text/campaign_descriptions.txt`. The Imperial picker shows blanks. M2EX logs `menu_components.cpp(462)` "Could not retrieve faction strength/weakness" and `(516) special_unit_name` asserts on each hover (Nov 29 system.log: HRE, Castile, Lombard League, Novgorod, Rum, Ayyubids, Almohads).

## What it adds

- `picker-text.json`: strength, weakness and special-unit lines written by Claude. Factions with a real roster in the install are described from it. The 41 listed under `roster_pending` are written from their 1180 military character, as targets for the roster work. Until those rosters exist, their named special unit is not recruitable.
- Descriptions: the reviewed third-person v3 bodies from `campaigns/research/1180-playable-descriptions-20261113/v3/DESCRIPTIONS-V3.json`. They are bound to the current native ids through `config/faction-native-standard-v2.json` (legacy id to standard id). Titles use `display_name` from `config/faction-display-names.json`, folded to ASCII. Paragraph breaks are written as the native literal `\n`.

`replay.py` appends only absent keys at the file tail, so existing rows (including the Ayyubid Ghulams row) are untouched. It writes to a new directory. `--inverse` removes exactly the appended tail. Both install mirrors (`data/text` and `data/text/english`) need the same replay.

```
py -3 -I -B replay.py --text-dir <mod>/data/text --scene <mod>/data/world/maps/campaign/imperial_campaign/descr_strat.txt --output-new <new dir>
py -3 -I -B replay.py --text-dir <new dir> --scene <same scene> --output-new <another new dir> --inverse
py -3 -B test_replay.py
```

## 1.16 install receipt (staged, not applied)

| File | Before SHA-256 | After SHA-256 | Rows |
| --- | --- | --- | --- |
| data/text/expanded.txt | b6d16afbf9e867a8c0e989238685afbca863a528e29c75bd801994b2d36e4757 | dce0a4d58bb786cf442d0a6efc48627be9d88cac168476e101931e34c6a6893b | 155 |
| data/text/english/expanded.txt | d294cf347daec869aee13dc0657a7b66f3780f9a8f2a6249de634ca54ca8b4f8 | 0c87f388d85ddc812a4e2d7ab64b34c5db6c0a37b732790d1eb20b1901f10f8e | 155 |
| data/text/campaign_descriptions.txt (both mirrors) | 24f47faf5e0fa7d658aa76d983c056b7e9330b8161f3efbf64120a2a4ce64e87 | 671c58fe64cd7eb859c85577318c105b635eca844702d7e809f8f4baff9728e8 | 82 |

Staged outputs and byte copies of the originals: `Documents/DLVA/work/claude-1-16-fixes-staged-20261201/`.

## Not verified

Offline only. No picker display, campaign start or text-cache rebuild observed. The engine's effective English provider between the two mirrors is not established; both are patched. The descriptions still carry the open items in the descriptions packet README (sources not reopened, Novgorod/Mosul leaders unnamed).
