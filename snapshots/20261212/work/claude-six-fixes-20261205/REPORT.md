# Six-fault fix (2026-12-05)

The faults came from the 5 Dec 09:37 system.log, and the stage was built on the live files. Seven files change. Nothing is added or removed.

| Fault | Fix | File |
|---|---|---|
| No music: `nativeindian`, `greek`, `steppe` and `african` aren't M2EX music types, so the whole music file failed | Back to DLV 6.0's five-type file (the only change is DLVA's two renamed Eastern tracks). Music types file: greek → southern_european, steppe and african → middle_eastern, as DLV 6.0 placed Byzantium, Moors, Egypt and the Mongols; 954 painted regions kept, 98 unpainted names dropped | descr_sounds_music.txt, world/maps/base/descr_sounds_music_types.txt |
| 432 diplomacy lines rejected ("Invalid religion" for every faith but Catholic) | Each line now names its factions: `FactionStanding factions { all factions of that faith } value`. Catholic lines are unchanged. The lists are fixed at start, so a faction that converts keeps its old list | descr_faction_standing.txt |
| Blank agent names for the new cultures | Added priest titles and culture names for north_african (Imam, Great Imam, Grand Imam), east_african, african and steppe (Cleric, Senior Cleric, High Cleric) and nativeindian (Shaman, Elder Shaman, High Shaman) | text/english/expanded.txt, shared.txt |
| Mutatawwi'a has no model | Uses the Muslim Swordsmen (Hashishim) model, which has the same 8 owners and is already its officer model. Stats unchanged | export_descr_unit.txt |
| 88 playable factions have no picker text | Formal title from the names table plus a two-paragraph 1180 description (picker_text.py) | text/english/campaign_descriptions.txt |
| 8 heirs outside family trees | **No change.** In Antioch, Cumans, Norway, Novgorod, Castile, Georgia, Venice and Leon there is no adult male kinsman in 1180. The sons are children, the heir is a daughter (Tamar), or the office is elective (Venice). The engine names the senior general as heir and logs the message. Adding these men to the trees would invent a genealogy | - |

Install: `py -3.13 install.py` (it refuses if the game is running or if any live file changed after the build).
Check without installing: `py -3.13 install.py --check`.
Rollback: `py -3.13 install.py --rollback`.
Rebuild on changed live files: `py -3.13 build.py`.
