# Correct Eberhard’s opening placement

In the Spring 1180 Imperial campaign, General Eberhard’s starting tile was in Flanders-owned Utrecht. M2EX reported that it could not attach an imperial general to that settlement. This moves Eberhard and his existing company to a clear imperial field tile in Siatutanda, from (2396,1136) to (2416,1136). It does not change faction or province ownership, garrisons, the calendar, or any map raster. It is a technical placement correction, not a historical ownership decision.

`PATCH.json` pins the exact post-Exeter preimage and thirteen protected providers. With Python 3.13, run `python -B replay.py ORIGINAL_MOD_ROOT` to verify the candidate without writing. The `apply(original_bytes, manifest())` function returns the exact candidate bytes for a scratch file; `inverse=True` accepts only that exact candidate and returns the original bytes. `python -B -m unittest -v test_replay` runs the isolated guards.

The separate native receipt records game behaviour. The parser checks the old and new attachment, owners, and Dietrich without publishing either runtime log. There was no battle, movement execution, end turn or save/reload in this test.
