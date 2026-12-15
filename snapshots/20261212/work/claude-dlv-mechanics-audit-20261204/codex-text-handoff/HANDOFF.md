# Handoff from Claude to Codex: in-game text for the aging, careers, traits and ancillaries systems

Written 2026-12-05 by Claude (thread "aging, retirement, careers, traits and ancillaries").
Task for Codex, from Ian: write full in-game text ("details") for everything this thread added or changed.

## What to write

`TEXT-KEYS.tsv` (next to this file) lists all 170 keys, one row each:

| column | meaning |
|---|---|
| system | which system added it |
| file | the text file under `data/text/english/` |
| key | the `{key}` exactly as in the file. Never rename one: the data files point at these names. |
| state | `new` (written by Claude as a short placeholder), `rewritten` (DLV key whose numbers Claude corrected), `existing DLV` (DLV text reused unchanged) |
| actual_effects | for `*_effects_desc` rows: the effects really on the trait level or ancillary in the live data files. Effects text must match these. |
| live_text | the text in game now |
| new_text | empty: Codex fills this column |

By system:

- **Aging and life course** (56 keys, export_VnVs.txt). These cover the life stages Past_Prime, Greybeard, Frail_With_Years and Ancient_Years. They also cover the life-wear traits Aching_Wounds, Crippled_By_Wounds, Saddle_Weary, Worn_By_War, Gouty, Ruined_By_Excess, Hale_For_Years, Life_Worn and Life_Broken. The rest are retirement (Retired1, Not_Retired1, Beyond_Battle) and senility. The `_gain_desc` keys are the message shown when the trait arrives, and Ian wants these to read like events announcing retirement or failing health.
- **Careers v2** (20 keys). These are Governor1 and General1 plus the new ranks Steward_Career, Chancellor_Career, Captain_Of_Host and Marshal_Career. The `_gain_desc` keys announce a promotion.
- **PresentAtGameStart** (3 keys). This is a hidden helper trait, so a one-line description is enough.
- **Regalia** (21 keys, export_ancillaries.txt). There are 7 generic crowns, each given at coronation to factions without a named DLV crown:
  - crown: Latin and Orthodox
  - seal: chancery
  - tugh: steppe horse-tail standard
  - high_seat: Norse and pagan
  - drum: African royal drum
  - diadem: Byzantine-style and Middle Eastern
  - bundle: Native American sacred bundle

  The +9 Subterfuge on each is an internal flag, so leave it out of the effects text.
- **Hanse** (21 keys). There are 6 Kontors: London (the Steelyard), Flanders (internal name antwerp, which is Ghent on the map), Hamburg, Stettin, the Daugava (internal name riga) and Bergen (Bryggen). The 7th is the Charter of the Hanse, given to a leader whose faction holds 4 of the 6 Kontors.
- **Royal banners** (29 keys).
  - Three new generic banners: dlva_royal_banner (most factions), dlva_royal_banner_islam (Muslim dynasties) and dlva_royal_banner_steppe (steppe cultures).
  - 20 DLV `_effects_desc` lines rewritten by the balance pass. Movement is now at most +30%, Hit Points at most +2, morale at most +3, and Venice's crown gives +20 Trading.
  - Some DLV wording is clumsy, for example "+2 Command when attacking" stands for Attack 2. Codex may polish it, but the numbers must stay.
- **Court events** (20 keys, historic_events.txt). This is DLV's own text for the hunt, tournament, fair, banquet, royal justice, holy council, gambler, dungeon and mercenary trader events. DLVA now fires these for every faction, so text that names a particular kingdom or culture should become neutral.

## Rules

1. **Edit `data/text/english/` only.** The root `data/text/` copies were removed on 2026-12-05, and only the english folder is read now.
2. **Keep the file format.** Files are UTF-16LE with a BOM, one `{key}<TAB>text` per line. Leave the line endings as they are, and do not add, remove or reorder keys. Some DLV text uses `\n` inside a line for paragraph breaks, which is fine.
3. **Effects text must match `actual_effects`.** MovementPoints 1 = 5% movement. Construction 5 is cheaper construction. Chivalry negative shows as Dread. Leave out hidden flags (Subterfuge 9 on regalia).
4. **Tone.** Period voice, as in DLV's own trait text. Descriptions run 1–3 sentences, `_gain_desc` messages 1–2 sentences, and effects lines stay terse. Use no modern terms. Do not assume a male ruler where the text can stay neutral.
5. **Do not touch the data files** (export_descr_character_traits.txt, export_descr_ancillaries.txt, campaign_script.txt). Other threads edit them, and Claude owns the triggers.
6. **Deliver as a stage, not an install.** Return the filled `TEXT-KEYS.tsv`, or patched copies of the three text files built from the live hashes below, under a new `work/` folder. Ian installs on his own typed approval, with the game closed. Whoever installs it must rebuild on the live files as they are then, because other threads also write to export_VnVs.txt and export_ancillaries.txt.

## Source identity

- Live install: `C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data`. This is the Steam mod, not the Deus-Lo-Vult repository checkout, and no repo claim or branch was involved.
- Text files: `text\english\export_VnVs.txt`, `text\english\export_ancillaries.txt`, `text\english\historic_events.txt`. Take sha256 hashes before starting and compare them before delivering.
- Data (read only): EDCT 419b2f06, EDAN 57607b5e (as installed by this thread, 2026-12-05 03:20Z; other threads may have changed them since).
- Inventory tool: `work/claude-dlv-mechanics-audit-20261204/tools/text_inventory.py <out> fx`, which regenerates TEXT-KEYS.tsv from the live files.

## Not verified

None of this text has been seen in game: no screenshot of any trait card, ancillary card or event message. The aging, careers, traits, Hanse and banner systems loaded at the 12-05 launch, which ran clean to turn 2, but nobody has yet watched one of their triggers fire.

## Open issues

- The regalia, Kontors, banners and charter use existing DLV images as placeholders. Proper art belongs to the art thread.
- The 98 "additional affects" log warnings come from negative trait Affects. They are notices, not text problems.

## For Codex to record in Forge

One work item: "Write in-game text for DLVA aging/careers/traits/ancillaries (170 keys)", area text, status Backlog, linked to this handoff. No validation results to record.
