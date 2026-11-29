# Leicester starts with Town Militia

This add-only review packet pins post-Devon Main `9690a3a4a37249b2ea582b8437c49a594d48f26b`. It changes one unit token in John’s opening army at (2309, 1146) when explicitly replayed. The installed scene and canonical authoring scene have different preimages. The default exporter and the checked-in authoring scene do not use this opt-in replay.

With the exact canonical scene available, run `LEICESTER_SOURCE_TEST=EXACT_SCENE python -B test_replay.py`. Run `python -B replay.py EXACT_SCENE --output-new SCRATCH_AFTER` for an exact scratch candidate. Run `python -B replay.py SCRATCH_AFTER --inverse --output-new SCRATCH_BEFORE` and compare to the receiver. The separate runtime profile is bound to the post-Chester scene. Record permanent acceptance after a separately reviewed B run and installed readback.
