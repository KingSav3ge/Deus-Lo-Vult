# Chester starts with Town Militia

Replace only Thomas’s one starting company in Chester. The exact receiver is post-Kendal, which already includes Exeter and Eberhard. Preserve the English village, 400 opening population, wooden palisade, and all other roster and scene entries. For rollback, reverse Chester before Kendal or Eberhard.

Run `python -B replay.py EXACT_SCENE --output-new NEW_SCRATCH_SCENE`, or add `--inverse` with the exact after-scene. Omit the output option for read-only verification. No save bytes, installed game files, or other runtime assets are included in this recipe.

The candidate passed a fresh England start in Spring 1180, an ordinary round to Summer, and a reload of the disposable save from the main menu in the same game process. Chester and four control villages were checked in all three phases. The only disposable save was removed and all five original saves were verified unchanged. Battles and reload across a process restart were outside this test.
