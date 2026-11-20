# Stuttgart height probe staged-copy tool (v2)

This is the Cycle 6 source-only proposal on Alpha 1.5 commit
`2cf38d1af78cb5a83d06d66503b9d136df51a71a`, tree
`dcbb23f308f1da0cdbd2286f4d548a2b0673a68c`. The
[Cycle 5 witness](../alpha14-cycle5-interior-height-v1/interior-witness.json)
pins raw bottom-origin HGT node `(5001,2171)`. Its SHA-256 is
`9c216afe31b3f4e7b542c8211f034418803d2a5a271bfa820d8c93303b95060a`.
The candidate SHA-256 is the receiving pin supplied by coordination.

| Check | Expected value |
|---|---|
| File size and header | 83,815,532 bytes; little-endian unsigned width 6801, height 3081 |
| A SHA-256 | `511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8` |
| Forward word at byte 59079896 | `008c0244` → `b671f243` |
| Staged SHA-256 | `013945ceb089b45707cf80af71cda1ff78efdd9141384ef789ecdb302fda9782` |
| Inverse | `b671f243` → `008c0244` at the same offset; whole-file SHA-256 equals A |

## Run on the protected receiver

Use an existing operator-designated directory named exactly
`DLVA-Stuttgart-Test-Workspace`, with an existing real `scratch` child.
Place this workspace outside the game, installation, active source, archive,
save and cache trees. Use only the previously verified staged A readback as
input. The example paths are placeholders for the reviewed receiver paths.

```powershell
$workspace = 'D:\DLVA-tests\DLVA-Stuttgart-Test-Workspace'
$stagedA = 'D:\DLVA-tests\baseline-A\map_heights.hgt'
python -I -S -B stuttgart_stage.py stage --workspace "$workspace" --input "$stagedA" --run-id stuttgart-forward
$stagedProbe = Join-Path $workspace 'scratch\stuttgart-forward\map_heights.staged.hgt'
python -I -S -B stuttgart_stage.py inverse --workspace "$workspace" --input "$stagedProbe" --run-id stuttgart-inverse
```

Save the stdout receipt for each successful run and check its exit code.
A successful run creates only
`scratch/<new-run-id>/map_heights.staged.hgt`. The tool pins the input
size, header, word and SHA-256, computes the expected output SHA-256 before
writing, checks byte-exact inverse in memory, then reads back and verifies
the new file. The inverse command independently performs those checks in
reverse and writes a separate copy so both A and the staged forward copy
remain intact. The name `map_heights.staged.hgt` is intentional.

Any exit 2 is `HOLD`. Resolve the reported check before trying a different
unused scratch run ID. An interrupted run can leave scratch files, which
are rejected as a replay destination. The named workspace, paths and lack of
concurrent writers are part of the receiving context. Path checks reject
traversal, archive files and known archive paths, links, junctions and
ambiguous file names. These are staged-copy guards within that context.
The Windows receiver reported two different ctime values for the same file
through Python 3.15.2 path and handle views. V2 compares device, inode,
size, mtime, link count and birth time when present across those views.
It still checks ctime for stability separately within each view. Content,
word and path checks remain the same. Windows receiver replay is pending.

## Reproduce source checks

```sh
python -I -S -B -m unittest discover -s . -p test_stuttgart_stage.py -v
```

Linux tests use synthetic HGT files and a fixed-production-CLI rejection.
They check the forward copy, independent inverse, no-clobber behavior and
readback failure, plus the reported Windows ctime split. The tests skip a
physical hard-link fixture on Windows error 5 and physical symlink fixtures
on error 1314. The corresponding simulated link/attribute refusals still run.
Exact MSI A staging, whole-file
physical readback there, Windows behavior, loader precedence, geometry and
gameplay remain open. This output is a height probe for Integration review.
