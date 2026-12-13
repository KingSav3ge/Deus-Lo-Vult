# River loop fix (staged 2026-12-03 00:45)
The second crash dump (M2EX.exe.40824.dmp, after the 16 MB stack patch) recursed 58,166 deep over the same 80 tiles:
M2EX's river walk circles a closed river loop forever. The rebuilt rivers (fe0308ff) have 4 loops in 3 systems; the old rivers had none.
break_loops.py removes one plain river tile per loop and marks any new dead end as a source.
map_features.tga here: 009e09b6. 0 loops, 0 river tiles on sea or markers. 4 tiles removed, 7 sources added:
(1229,811) (2646,1136) near x 1209-1242 / 2562-2679; (2828,1380) and (2823,1380) in north Russia (SW-origin tile coords).
install.py apply / rollback (game closed). Owner of map_features: the map harmonize thread; check_rivers.py should also reject loops.
- Installed 2026-12-03 00:44 local, approved by Ian ("approved"). Live fe0308ff -> 009e09b6. Backup backup\map_features.tga. No map.rwm was present.
