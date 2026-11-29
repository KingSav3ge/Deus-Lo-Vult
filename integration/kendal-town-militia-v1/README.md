# Set Kendal’s starting garrison to Town Militia

Kendal starts with one company of Town Militia instead of one company of Peasants. Kendal stays an English village in Westmorland with its existing population and palisade. The change preserves the prior Eberhard placement and all other scenario entries.

Exact replay order: Exeter, then Eberhard B94, then Kendal. Reverse in the opposite order. Use Python 3.13 with an untouched copy of the exact post-Eberhard input, not the older post-Exeter scene. The builder checks the pinned receiver; no default packaging or original saves are modified.

```text
python -B replay.py --scene ORIGINAL_SCENE --mod-readset MOD_ROOT --output-new SCRATCH_SCENE
python -B replay.py --scene SCRATCH_SCENE --inverse --output-new RESTORED_SCRATCH_SCENE
python -B -m unittest -v test_replay
```

The English campaign loaded in Spring 1180, completed an ordinary round to Summer, and saved and reloaded from the main menu in the same process. Kendal, Norwich, Exeter and Leicester were checked before and after the round and after reload. Both Kendal unit art surfaces rendered. No battle or cross-process reload was tested. The one disposable test save was removed, and all five earlier saves were unchanged.
