# Royal families and notables, Spring 1180

Historical ruling families for the 65 playable factions of the 1180 imperial campaign, and the tool that writes them into `descr_strat.txt`, `descr_names.txt` and `names.txt`.

## Why

Before this, every playable faction in both the installed and the source `descr_strat.txt` had exactly one named character and no `character_record` or `relative` lines. When a ruler dies, the engine logs `could not appoint a new leader` and destroys the faction. Byzantium was the first to show it because Manuel I starts at 61, but the open "Byzantium disbands when Manuel dies" item (`systems-1180-byzantine-succession-20261128`) applies to every faction. Only Manuel, Henry II and Louis VII had real names; the rest were placeholders such as "Adam, age 35".

## What it writes

The engine rules come from CA's own Kingdoms campaigns on the same install (`mods/crusades` and `mods/british_isles`):

- Under-16 children and all women are `character_record ... alive, never_a_leader` lines (off map).
- Dead ancestors are `character_record ... dead N` lines. They are only there to link siblings, for example Louis VII and his brothers through Louis VI.
- An unlinked `named character` is an adopted family member. Crusades uses this for Raymond of Tripoli, Balian of Ibelin and others. Here it is used for notables such as William Marshal or Andronikos Kontostephanos.
- Each `relative` line reads: father, wife, children..., end.

Per faction, the tool:

- renames the leader and sets his age, keeping his position and army;
- promotes placeholder `general` lines to family members or notables, keeping their position and army, with the leader's bodyguard unit copied in as the first unit;
- adds new members to the leader's settlement when no placeholder general is left, or to the settlement in the data's `city` field when the leader is in the field;
- appends `character_record` and `relative` lines at the end of the faction block.

- moves a leader to another of his faction's settlements when the data has `leader_xy`. Scotland, Ireland, Flanders and Lithuania use this so the regions pass can hand Lerwick, Dublin, Liege and Wizna to their 1180 holders;
- creates a leader for a dormant slot when the data has `new_leader` (Kyiv, Vladimir-Suzdal, Armenian Cilicia, Khwarezm). Those leaders are valid only once the regions pass gives the slot its settlement in the same `descr_strat.txt`. Until then, run the tool with `--skip kyiv vladimir cilicia khwarezm`.

To correct factions that are already installed, run the apply tool with `--refresh`. It rewrites each faction's `character_record` and `relative` lines from the data and updates the name and age of on-map members (matched by name, or by a member's `was` name). It never adds or moves a map character. A member who is now an off-map child but still stands on the map (data field `general_name`) has his character turned back into a plain general with that name, keeping the army.

It leaves settlements, ownership, other units and the faction header alone, so it can be re-run on top of other threads' `descr_strat.txt` changes. It refuses an existing output directory and refuses a faction that already has family lines.

42 factions have documented families, 4 of them dormant slots. 27 have no documented 1180 ruler in this data: Lithuania, the Italian communes, the Mayans and the American communities. Those keep their current leader and get a generic adult kinsman, wife and child, named from their own `descr_names` list. Four factions still have a single adult because none is documented: Bosnia, Georgia, Antioch and the Abbasids. All four rulers are young, except George III of Georgia.

## Files

| File | Role |
| --- | --- |
| `build_families.py` | The data (ages, roles, sources in notes, confidence) and the builder for `FAMILIES.json` and `REVIEW.md`. |
| `FAMILIES.json` | Generated input for the apply tool. |
| `REVIEW.md` | Readable list for Ian's review. |
| `apply_royal_families.py` | Writes patched copies into a new output directory, with `RECEIPT.json`. |
| `validate_output.py` | Offline checks: leaders, relative links, name keys in `descr_names` and every `names.txt`, settlement tiles. |
| `test_royal_families.py` | Unit tests on synthetic fixtures. |

## Usage

```sh
python build_families.py --descr-names <installed>/data/descr_names.txt \
  --strat <installed>/.../imperial_campaign/descr_strat.txt --out FAMILIES.json --review REVIEW.md
python apply_royal_families.py --families FAMILIES.json \
  --strat <installed>/.../imperial_campaign/descr_strat.txt \
  --descr-names <installed>/data/descr_names.txt \
  --names-txt <installed>/data/text/names.txt --names-txt <installed>/data/text/english/names.txt \
  --out <new dir>
python validate_output.py <new dir> --families FAMILIES.json --map-regions <installed>/data/world/maps/base/map_regions.tga \
  --descr-regions <installed>/data/world/maps/base/descr_regions.txt
```

Both `text/names.txt` and `text/english/names.txt` are extended because the installed copies differ and the effective provider is not yet confirmed.

## Not verified

Everything here is offline. Campaign load, the family tree display, succession on a ruler's death, coming of age and save/reload have not been observed in the game. The first native check should start a campaign as Byzantium and confirm the family tree, then run turns until Manuel dies (or kill him from the console) and confirm that Renier succeeds and the faction survives.
