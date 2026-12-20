# Rise of Quetzal units for DLVA (23 unit types)

Ian chose this on 2026-12-19: bring the Rise of Quetzal (RoQ) units that
A World in Total War (AWiTW) uses and DLVA lacks, as 23 unit types. Seven
shared records cover 22 northern desert units (Guachichil, Zacatecos, Guamare
and Pame), with each owner wearing its own look where RoQ's meshes allow.

**Private build only.** RoQ's authors have not given permission. No RoQ file
is in this folder or this repository: the tool copies them on Ian's PC from his
own RoQ copy. Do not package or publish the result until the RoQ team says yes.

## What is here

- `port-spec.json`: the 23 units, their owners, looks, recruit factions,
  anchor units, and DLVA's own names and descriptions.
- `tools/port_roq.py`: survey, stage, check, install and rollback.
- `tools/make_test_fixture.py`: a stand-in RoQ built from the 15 December
  snapshot, for testing without RoQ's files.

## The units

| Group | Units | Owners | Recruited by |
| --- | --- | --- | --- |
| Northern desert (7 shared) | Desert Hunters, Axemen, Spear Militia, Skirmishers, Slingers, Ambushers; Coyote Skirmishers | chichimeca, slave | chichimeca |
| West Mexico (11) | Caxcan Noble Spearmen, Javelinmen, Slingers, Raiders, Noble Warriors; Tecuexe Clubmen, Militia, Noble Archers, Slingers, Spear Throwers, War-Suit Guard | tarascans, slave | tarascans |
| Specials (5) | Cuahchiqueh Spearmen; Noble Archers of the Puebla Valley; Purepecha Warrior Archers; Lenca Archer Militia; Chorotega Bowmen | mexica; tlaxcalans, cholula; tarascans; cihuatan, miskito; guayabo_communities (each plus slave) | the same, less slave |

Looks for the desert records: chichimeca wears Guachichil, the rebels
Zacatecos (Pame for the ambushers), mercenaries Guamare. A look whose RoQ mesh
differs from the default's falls back to the default textures, and the stage
says so. Recruit lines copy every line of the anchor unit (Chichimec Spearmen,
Purepecha Pikemen, Aztec Archers, Island Bowmen, Maya Flint-Spear Guard) for the
recruiting factions, once per building level. Lenca and Chorotega placements
are an inference, not checked against the historical registry. Mexica,
Tlaxcalans and Tarascans are dormant in 1180, so their units wait until they
emerge.

## How to run it on the PC

Paths are examples; use the real ones. Python 3.9 or newer, nothing to install.

```
cd Documents\DLVA\Deus-Lo-Vult\integration\roq-americas-port-v1\tools
py -3 port_roq.py survey --roq "%USERPROFILE%\Documents\DLVA\Sources\Rise_of_Quetzal" --mod "C:\...\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180"
py -3 port_roq.py stage  --roq "...\Rise_of_Quetzal" --mod "...\Deus_Lo_Vult_Ascendance_Beta_1180" --out "D:\DLVA-work\roq-port-stage-1"
py -3 port_roq.py install --stage "D:\DLVA-work\roq-port-stage-1" --mod "...\Deus_Lo_Vult_Ascendance_Beta_1180"
py -3 port_roq.py rollback --stage "D:\DLVA-work\roq-port-stage-1" --mod "...\Deus_Lo_Vult_Ascendance_Beta_1180"
```

1. `survey` reads both folders and changes nothing. It lists models already in
   the live mod (the 16 December RoQ install is not in this repository) and any
   that RoQ lacks. Remove a unit from `port-spec.json` if its model is already
   live under another name.
2. `stage` writes only to the new `--out` folder: changed copies of the EDU,
   buildings, model database, unit text and (when needed) projectile files,
   plus RoQ's meshes, textures, sprites, unit cards and info pictures under
   `unit_models/_DN/roq/`, `unit_sprites/roq/` and `ui/`. It never overwrites a
   different live file. Add `--merc-pool <name>` for each north or west Mexico
   pool in `descr_mercenaries.txt` that should hire the desert and west Mexican
   units. It ends with the checks.
3. `install` reruns the checks, refuses if any live file changed since the
   stage, backs up every file it replaces into the stage folder and writes
   `INSTALL-RECEIPT.json`. Install only on Ian's typed yes, per DLVA's rules.
4. `rollback` restores the backed-up files and removes the added ones.

## What the tool changes in each record

- Stats come from RoQ's own record for the default model (the one owned by
  slave, or with fewest owners). `type`, `dictionary`, `ownership`, `soldier`
  model and armour lines are replaced; `officer`, `era` and `accent` lines are
  dropped and `accent Native` goes right after `voice_type`.
- Armour upgrades: one level (0 stays 0, anything else becomes 1) and the
  unit's own model, as DLVA's other donor units have. RoQ counts 1 to 6.
- A projectile RoQ defines and DLVA lacks (slings, for instance) is copied into
  `descr_projectile.txt` with the files it names.
- Stats are RoQ's, not yet balanced to DLVA's roster tiers. Review costs and
  attack values after the first test against the Americas set.

## Checks

`check` (also run by `stage` and `install`): no duplicate types; model database
parses with a header count that matches; every soldier model in it; accent
after voice_type; owners exist in `descr_sm_factions.txt`; projectiles defined;
recruit lines present; name and both descriptions in `export_units.txt`;
skeletons and weapon sets known to `descr_skeleton.txt`; every mesh, texture and
sprite file present; live files unchanged since staging.

Tested on Linux against the 15 December snapshot with `make_test_fixture.py`:
23 units staged, 219 recruit lines, 331 new files, all checks pass; install then
rollback leaves every live file byte-identical. Not run on Windows, not run
against the real RoQ files, not launched.

## Not done here

- Rebuilding the AI army templates so the AI recruits the new units.
- A balance pass against DLVA's tiers.
- A new campaign test: battle, end turn, save and reload.
- Credits: add the RoQ team (lines in the port plan) and Rovdyr to the private
  build's credits.

## Credits

Rise of Quetzal: Werety (mod leader, mapping, coding, unit models), mango.pango,
Metalpigeon, JaguarPaw (unit models and assets), fpes, THRAWN (research, names,
symbols), BeholdTheShrimp (texts), Belovese (scripts), Urbgen. Unit choice
follows A World in Total War by Rovdyr, who gave DLVA permission on 2026-12-13.
