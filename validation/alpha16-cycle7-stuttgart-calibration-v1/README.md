# Stuttgart offline calibration

**Status: held for exact A/C and regions readback.** This Alpha 1.6 handoff
pins the coordinate hypotheses, authored anchors, and sampling order. It
contains no game assets or executable. The exact receiver is still the
[Cycle 6 Stuttgart contract](../../integration/cycle6-stuttgart-height-receiver-v1/MANIFEST.json),
with C as the one-word candidate and whole R outside this comparison.

## Fixed sample plan

The logical grid is 3400 × 1540. For a declared game tile `(x,y)`, test
both raw HGT centre hypotheses before selecting either:

| Hypothesis | Raw region/features tile | Raw HGT centre |
| --- | --- | --- |
| Bottom Y | `(x,y)` | `(2x+1,2y+1)` |
| Flipped Y | `(x,1539-y)` | `(2x+1,2(1539-y)+1)` |

HGT bytes at raw node `(u,v)` start at `8 + 4(6801v+u)`. The HGT
display row is `3080-v` for the same node. A displayed top row alone
does not select the flipped hypothesis. For Stuttgart, logical tile
`(2500,1085)` produces raw nodes `(5001,2171)` and `(5001,909)`,
respectively. The exact C contract changes the former, at byte
`59079896`, from `008c0244` to `b671f243`. Those words decode to
522.1875 and 484.88836669921875 in the stored encoding.

| Role | Region/seat | Reported logical town | Reported logical port |
| --- | --- | --- | --- |
| Control | London 25 | (2330,1127) | (2347,1124) |
| Control | Kent / Canterbury 28 | (2357,1116) | (2357,1112) |
| Control | Normandy / Rouen 55 | (2358,1091) | (2347,1092) |
| Control | Yorkshire / York 14 | (2302,1168) | (2299,1179) |
| Held-out | Devon / Exeter 20 | (2289,1112) | (2290,1109) |
| Held-out | Norfolk / Norwich 26 | (2342,1146) | (2347,1146) |

The marker coordinates come from reported active-map probes. Region IDs and
candidate host RGBs come from the separately pinned legacy crosswalk, whose
coordinates use a different grid. Use that crosswalk for label and RGB leads
only. Nearest or adjacent color is an authored association. Native port
ownership still requires its own evidence.

I verified the entire shared features TGA against the receiver pin and
sampled both rows. For example, the 5×5 London town window has five
nonblack pixels against zero on its mirror, and the Rouen town window
has seven against zero. Exeter's held-out town window is black at bottom
Y and has seven nonblack pixels on the mirror. Norwich's held-out port
window has zero against three. These are independently read authored
feature signatures. They distinguish the raw rows without deriving a
height or assuming which raster the runtime consumes. The exact height
and regions bodies were unavailable for local sampling.

## Receiving acceptance

1. Verify the full size and SHA-256 of A, C, and all three common map
   rasters against [CALIBRATION.json](CALIBRATION.json). Use exact
   effective paths. Verify the HGT frame and that C differs only at the
   pinned Stuttgart word. Retain the approved read-only receiving
   boundary. Return bounded measurements instead of raster bodies.
2. At all training site pairs, record both region rows before inspecting
   the HGT. Record the centre marker and 5×5 region RGB window, including
   expected host color, marker relationship, and the listed Canterbury
   and Rouen water-approach tiles. Record the feature windows in the same
   raw-row order. A black or white pixel alone is insufficient to identify
   a named marker. If the control identities cannot be separated by raw
   row and neighborhood, hold. Keep Exeter and Norwich outside selection.
3. For all listed samples under both hypotheses, record the absolute byte
   offset and the exact four-byte little-endian words for A and C; retain
   the finite float32 decoding as a secondary field. Successful training
   requires the four distinct named training sites and at least four
   distinct finite height values across the ordered training pool
   (settlement, port, then the frozen water approaches). Treat identical
   heights as one level. Every non-probe A/C word must be equal. The
   authored class discriminator requires positive occupied sites and
   nonpositive water under the selected hypothesis, and at least one
   contradictory alternate-hypothesis sign in each of the Canterbury
   and Rouen site groups. Hold on a tie, a mixed coordinate convention,
   a bad anchor, inadequate distinct values, or insufficient asymmetry.
   Equality alone cannot select a row or validate a height query.
4. Check Exeter and Norwich after selecting the candidate hypothesis.
   Confirm the preselected settlement and port markers, surrounding
   authored class, recorded feature signatures and positive A/C-equal
   centre words without refitting. Recheck the eight immediate high-grid
   neighbors and four nearby logical centres around Stuttgart as
   negative source controls. The Cycle 5 witness gives the eight A
   neighbor words (`b671f243`); their C equality is currently an
   expectation from the one-word contract. The four farther centre
   words remain unmeasured. A future compiled sample can interpolate
   across nodes, so source-word equality alone cannot promise zero
   change in a terrain query at adjacent coordinates.

Attach the manifest hash, per-file pins, raw RGB evidence, exact words
and per-hypothesis results to the receipt. Keep an offline registration
result separate from a qualified native measurement. No game was
launched for this review. The public references describe script
execution and general API support. They provide no specific calibrated
height getter for the pinned receiver.
[REX/M2EX console documentation](https://pannoniae.github.io/rex/game-mechanics/console_commands/#lua-sq) · [REX issue 40](https://github.com/Pannoniae/rex/issues/40)

This handoff adds only this README and the manifest. Reversing the
source patch removes those two files.
