# Stuttgart alternate calibration panel

This is the replacement Cycle 8 offline proposal on Alpha 1.7
`4845aff358e05e7d456397c6a21cee333c931885` /
`d49938667b24734c3162c7c99826a349f1d3ea23`.
The [v1 panel](../alpha16-cycle7-stuttgart-calibration-v1/README.md) retains
its reported empty band. V2 is a predeclared alternate experiment with a
different selection rule. Registration and the
[Integration runtime gate](../../integration/cycle7-height-runtime-evidence-v1/README.md)
stay held.

## Frozen selection

Enumerate the inclusive square x2484–2516, y1069–1101 in bottom-origin logical
coordinates. Exclude Chebyshev distance below two from the Stuttgart probe
tile (2500,1085). Of the 1,080 positions left, require a 3×3 logical halo
entirely Stuttgart RGB (102,48,116) and all-black features. At the candidate
odd/odd raw centre `(2x+1,2y+1)`, use the 3×3 **high-grid** stencil. All nine
A float32 values must be finite and positive. The 3×3 stencil and the 3×3
logical halo are sampled on different grids.

Compute three frozen source hypotheses with exact rationals from the
little-endian float32 words. `centre` uses the centre, `mean9` averages
all nine nodes, and `corners` averages the four diagonal corner nodes.
Fit extrema come from sites where all three statistics are equal. Take minimum
and maximum raw centre separately, ties by ascending y then x. Estimator invariance means equality of the three statistics. A spatially
constant stencil requires all nine words to be identical. The replacement
low fit has three distinct words with deviations that cancel in both means.

Choose one held-out in each **strict raw-centre** interval
`(flat_low, C_probe)` and `(A_probe, flat_high)`. Maximize
`abs(centre - mean9)` within each interval, ties by ascending y then x.
All comparisons use unrounded authored values. The nominated adjacent tile
is a separate negative control, excluded from the ranking by design.

| Role | Logical tile | Centre | Mean of nine | Mean of corners |
| --- | --- | ---: | ---: | ---: |
| Estimator-invariant low | (2494,1090) | 335.69195556640625 | 335.69195556640625 | 335.69195556640625 |
| Estimator-invariant high | (2487,1080) | 596.7857055664062 | 596.7857055664062 | 596.7857055664062 |
| Held-out low | (2501,1083) | 447.5892639160 | 476.5996771918 | 484.8883666992 |
| Held-out high | (2493,1082) | 559.4865722656 | 526.3318210178 | 531.5122528076 |
| Adjacent negative | (2501,1085) | 484.8883666992 | 484.8883666992 | 484.8883666992 |

The original MSI CLI passed the exact input, one-word difference, 963
feature-clear halos and 384 eligible sites checks, then exited 2 at the
flat-low coordinate. The preliminary MSI report used spatially constant
stencils. The independent exact-rational rerank used the published
estimator-invariant predicate, reported **57** such sites, and found only
one changed selection. The lower fit is at raw high-grid (4989,2181),
byte `59351888`. Its exact value is `5499977/16384` for all three
statistics. The reported exact A and C words are identical, listed
bottom row first:

```text
db7eba43 92d8a743 92d8a743
92d8a743 92d8a743 92d8a743
49329543 92d8a743 92d8a743
```

The independent MSI words receipt SHA-256 is
`b7b91d5041e19f17275bff72ef8942c38f2184a165583bbfd0f413162a7e8264`.
I checked the supplied words, byte offset and rational equality, and
verified all six named feature halos against the exact shared features
TGA. The exact A, C and regions bodies and the full MSI receipt were
unavailable in cloud. The replacement CLI still requires its own MSI run.

## Separate read-only MSI replay

Use an independently verified [PANEL.json](PANEL.json) digest from the
handoff, and the already approved offline A/C receiver. Run:

```powershell
python -I -S -B panel.py --panel-sha256 PANEL_SHA256 --a-hgt PATH_A --c-hgt PATH_C --regions PATH_REGIONS --features PATH_FEATURES
```

The replay verifies size and SHA-256 before decoding. It checks the native
headers and full A/C equality outside byte `59079896` through `59079899`.
It then verifies the count, frozen ranking, reported precision, and exact
A/C equality of all five non-probe stencils. Return the stdout receipt and
the exact word arrays. Compare the nine low-fit words to the pinned
MSI report above before accepting the replacement. There is no source write. The height TGA remains a
shared downstream provider pin. Whole R has no equality role.

Only the designated Stuttgart centre word may differ. The expected encoded
probe drops are **37.29913330078125**, **4.14434814453125**, and **0** for the
centre, mean-nine, and corner hypotheses respectively. An unchanged nearby
source stencil does not establish a zero native response to interpolation.

## Runtime interpretation remains held

If a separately released receiver eventually obtains a qualified numerical
measurement, hold its coordinate mapping, units, method and repeatability
fixed. Use the two estimator-invariant controls for scale/offset only. Freeze prediction
intervals from method uncertainty before reviewing either held-out measurement. Neither
held-out contributes to fit. Require separated predictions on the required
held-out comparisons and one model compatible with both held-out results.
If competing prediction intervals touch or overlap at a required comparison,
or no model fits both, record **INCONCLUSIVE**. A predicted or observed
contrast that overlaps zero or the competing probe prediction is also
inconclusive. Never choose a model just because it is closest. A failure of
the adjacent negative or A2 recovery invalidates attribution.

Before any such comparison, the receiver still needs independent coordinate
registration, a qualified live measurement, explicit operator release,
and the exact contained fresh A1/C/A2 evidence from Integration. This panel
does not establish native effect, terrain units, HGT/TGA precedence, or
provider irrelevance.

## Local source checks

```sh
python -I -S -B -m unittest discover -s . -p test_panel.py -v
```

Tests use synthetic source fixtures and the reported exact probe and
low-fit words for arithmetic. Synthetic outcomes never qualify the real panel. The source
inverse removes the four files in this directory and restores the Alpha
1.7 tree.
