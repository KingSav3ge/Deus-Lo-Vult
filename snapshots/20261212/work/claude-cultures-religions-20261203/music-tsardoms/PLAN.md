SUPERSEDED 2026-12-13: do not port. ID3 tags show most tracks are commercial recordings (see ../music-merge/inventory.csv).
# Tsardoms music for DLVA (read-only survey 12-09; nothing staged until after Ian's 5-turn test)

Source: Sources/Tsardoms-3.0.15/Tsardoms-3.0/data/sounds/Music.dat + .idx (SND.PACK v5, 255 tracks, 1.1 GB).
tools/sndpack_list.py reads the idx in Python (no need to run the bundled xidx.exe): each entry is
offset, size, then the path; listing in PACK-LISTING.txt.

Tracks by folder: Ottoman 49, German 44, Roman (Byzantine) 38 + 2 Byzantine choral pieces (Great Doxology,
Christos Anesti), Italian 38, Universal 32, Eastern European 22, Slavic 21, Mediterranean 9, front end 3.

DLVA plays loose music from data/sounds/music (117 files) via descr_sounds_music.txt; M2EX accepts only the 5 DLV
music types (northern/eastern/southern_european, middle_eastern, mesoamerican) - see the 12-05 music fix.
So the route is: extract chosen mp3s into data/sounds/music/tsardoms/..., then add them to the existing
eastern_european (Slavic, Eastern European), southern_european (Roman/Byzantine, Mediterranean, Italian) and
middle_eastern (Ottoman, as Turkish) states in descr_sounds_music.txt, keeping its 5 types. Byzantine choral
pieces fit coronation/faith-head events.

Credit: Tsardoms reuses music from other mods; credit and the community permission check before public release.
