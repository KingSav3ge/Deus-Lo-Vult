# Sion plateau same-sign replay

Source-only proposal for Alpha 1.15 commit `cd7596b9970b496ceeccb1f8bb3002aa677b1b45`, tree `9473ba810fa02cdfc4cc487f23bca285cb4ec74d`. The 20 contributing pre-resize words and both nine-word output windows were inspected in the coordinator-reported local MSI comparison. All nine R12 words and all nine corresponding A words are `2482ac44` in little-endian byte order, or exactly 1380.06689453125 in the HGT encoding. The pre-resize input includes more than one positive level.

| R12 raw bottom-up row | X 5060 | X 5061 | X 5062 |
| ---: | --- | --- | --- |
| 2292 | Varying land taps, rounds to plateau | Old platform taps, equal | Old platform taps, equal |
| 2293 | Has off-platform land taps, predicts higher | Old platform taps, equal | Old platform taps, equal |
| 2294 | Has off-platform land taps, predicts higher | Has off-platform land taps, predicts higher | Has off-platform land taps, predicts higher |

The four higher predictions do not match the observed plateau under the tested zero-shift resize and quantization model. All contributing heights in these stencils are land heights. The comparison establishes neither how the plateau was authored nor the rule for interpolation between sea and land. It supplies no native or geographic qualification.

The immutable local receipt is SHA-256 `1e20bf20b97c8dcb0dd39e3813c7c5e944201cc878dd91d8abbdca5e90c2968c`. The existing `validation/alpha114-cycle15-sion-north-control-v1/CONTROL-EVIDENCE.json` (SHA-256 `0f6bf2a1e9a132bab1c69e379f705fc7c107c4121c705b7c4362008095324c81`) already pins the receipt, historical reader identity, observed plateau and four residual locations. The new reader independently implements the published diagnostic model for those locations. The original receipt bytes, original reader and local HGT bodies are absent from this handoff. The eight synthetic tests exercise the diagnostic and refusals. An actual rerun of the local raster comparison remains with the authorized data holder.

## Reproduce on the authorized local files

Run from this review directory with Python 3.11 or newer. The reader opens three caller-supplied archives read-only, checks the dimension header, exact length and full SHA-256 of each, and refuses unexpected input or output words. It prints only the plateau value already recorded, coordinates, contributor counts and match classes. It performs no runtime action.

```text
python -I -B replay.py --pre PATH_TO_PRE_RESIZE_HGT --r12 PATH_TO_R12_HGT --a PATH_TO_A_HGT
python -B -m unittest -v test_replay
```

| Role | HGT dimensions | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| Pre-resize | 8161 × 4081 | 133,220,172 | `4f20d04466116dd137acba9884dcf7ba98bdd6571bcaf66922809f0b7ebcaad2` |
| R12 | 6937 × 3469 | 96,257,820 | `cca24fa5e8a319e5e1178c18555044495655c1c0b988e22db6c346e19dd73fc4` |
| A | 6801 × 3081 | 83,815,532 | `511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8` |

The byte offset of a raw bottom-up node `(x,y)` is `8 + 4*(width*y+x)`. Read pre-resize X 5952–5956/Y 2696–2699, R12 X 5060–5062/Y 2292–2294, and A X 4924–4926/Y 2074–2076. A is joined by subtracting `(136,218)` once from R12; the reader does no geographic reprojection. In each axis the zero-shift model maps a target index `i` to pre-resize index `20*i/17`. The model uses exact rational bilinear weights of the binary32 input values, ties-to-even land code quantization at `9511.272/255`, code clipping to 1–255, then little-endian binary32 output. A passing report requires the five equal and four higher predictions in the table, the fixed observation in both windows and finite positive source taps throughout. Mixed-sign samples are outside its domain.
