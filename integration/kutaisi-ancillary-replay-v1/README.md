# Optional Kutaisi ancillary replay

Staging base `065a92c135d30c2735a5c5306e33be5e6ca987be`, tree `a45a5560a2d057d297e89f522afd5a0d29f01eca`. This brings the earlier MSI settlement correction into the source replay for one trigger. The source still tests `Kutais` at line 12462 of `ren_kutais`. The region table and crosswalk uniquely bind `Kutaisi` to active stable region 368, `Kutaisi_Province`. The Imperial and Ascendance Editing scenes each open with exactly one settlement of that region.

The change inserts one `i` at the end of the operand in the post-faction-replay table. `CharacterTurnEnd`, settlement and general checks, the faction-wide uniqueness guard, the ancillary award and its configured chance all retain their bytes.

Generate the first approved faction-alias postimage in scratch using the existing `integration/ancillary-faction-id-replay-v1/replay.py`. From this directory, use Python 3.9+.

```sh
python -B stage.py "$source" forward --input "$scratch/first-postimage.txt"
python -B stage.py "$source" forward --input "$scratch/first-postimage.txt" --output-new "$scratch/kutaisi.txt"
python -B stage.py "$source" reverse --input "$scratch/kutaisi.txt" --output-new "$scratch/restored.txt"
cmp "$scratch/first-postimage.txt" "$scratch/restored.txt"
DLVA_KUTAISI_SOURCE="$source" DLVA_KUTAISI_PREIMAGE="$scratch/first-postimage.txt" python -B test_stage.py -v
```

Output is opt-in and exclusive to a new scratch path. The selected source and default exporter are outside this proposal. No engine dispatch or award was tested.

| Body | Bytes | SHA-256 |
| --- | ---: | --- |
| First faction-alias postimage and restored inverse | 743,687 | `3abcd0b007db7bc2706b83d1cb358cfdd77ce9092dd76c62b655d338e312fa47` |
| Kutaisi replay output | 743,688 | `f73a149b6fc8b6330b4534f90208ade78c0e6cb4111560a5db2db4cf7abb1d2f` |
