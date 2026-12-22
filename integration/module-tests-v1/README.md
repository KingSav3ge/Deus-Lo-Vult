# Mock tests for the staged modules

They run on a small host built from Quirrel 4.41.0, the version M2EX uses. The host is not included. A pass shows the script compiles and its logic holds over many turns. It does not show that the engine behaves as the mock does.

`world.nut` is a small campaign that only has the members listed in M2EX's `api.d.nut`. A read of anything else fails the test, even when the script catches the error itself. The one exception is `::game.turnNumber`, which the event engine tries before it uses `Campaign.turnNumber`.

1. `py -3.13 -I gen_api.py <M2EX api.d.nut> api_members.nut` (made from M2EX's own listing, so not kept here)
2. Put the live `modules` and the staged ones together in one folder, called MODULES here.
3. `h.exe MODULES <this folder> test_stage`, then `test_holy_cities`.
4. For layered peoples, build the script into its own folder and run `h.exe <that folder> <this folder> test_layers`.

5. For the peoples script alone, run `h.exe <its folder> <this folder> test_peoples`. It checks that the two console commands can be reached.

`check_tags.py <layered script> <descr_regions.txt>` compares the script's culture tags with the map.

Results on 22 December 2026: `test_stage`, `test_holy_cities` and `test_layers` all pass, and so does `test_peoples` on the new peoples script (it fails on the installed one, as it should). `test_stage` stops on the unfixed vassal duties script, as it should.
