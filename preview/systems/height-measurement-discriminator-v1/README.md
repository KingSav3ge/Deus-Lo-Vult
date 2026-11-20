# Stuttgart height measurement discriminator

Cycle 8 Systems preview on Alpha 1.7
`4845aff358e05e7d456397c6a21cee333c931885`, tree
`d49938667b24734c3162c7c99826a349f1d3ea23`.

The [retained Stuttgart witness](../../../validation/alpha14-cycle5-interior-height-v1/interior-witness.json)
and [A/C/A input contract](../../../integration/cycle7-height-runtime-evidence-v1/CONTRACT.json)
give a 3×3 stencil at raw node (5001, 2171). At byte 59,079,896 the A centre
is 522.1875 and C is 484.88836669921875. All eight A neighbours have the C
centre value. The sensitivity calculations use C as the one-word change to
A. They do not read a game raster or derive elevation units.

| Hypothesis | Raw sampler | Raw C − A |
| --- | --- | ---: |
| `direct_node` | Centre of the stencil | −37.29913330078125 |
| `equal_nine_mean` | Equal mean of the nine nodes | −4.14434814453125 |
| `four_corners_mean` | Equal mean of the four corners | 0 |

## Input and fit

The JSON schema is `dlva-height-measurement-discriminator/1` with evidence
label `SYNTHETIC`. The input has two distinct flat raw heights (`flat_1`,
`flat_2`), two nonuniform 3×3 raw stencils (`rough_1`, `rough_2`), and three
ordered phases `A1`, `C`, `A2`. Each phase supplies a closed `[lower, upper]`
interval for each of the four controls and `stuttgart`. Pass the quantization
bounds for that reading in a common observed unit. Numbers are strings with
exact decimal or fraction notation. The checked [synthetic example](SYNTHETIC-EXAMPLE.json)
uses intervals from nearest-hundredth quantization.

The two flat anchors establish a family of gains and offsets for
`observed = gain × raw + bias`. Their phase intersections must separate the
two raw heights in the direction of positive gain. The rough controls are
held out of that calibration. Each hypothesis must fit both rough controls
and all three Stuttgart reads using a single gain and bias from the anchor
fit. For an unchanged site the intervals must intersect across phases.
Stuttgart's two A readings must also intersect. C has its own interval.

For each raw value `x_i` with observed interval `[l_i,u_i]`, bias must lie
between `l_i − gain × x_i` and `u_i − gain × x_i`. Comparing every lower
bound with every upper bound gives an exact interval of feasible gains.
This checks joint compatibility without choosing quantization midpoints,
refitting per site or comparing only marginal ranges. The reported fit is one
witness within the feasible interval.

| Result | Meaning |
| --- | --- |
| `DISCRIMINATED` | Exactly one model fits the synthetic intervals. |
| `AMBIGUOUS` | More than one model fits. |
| `INCONSISTENT` | No model fits the full constraints with resolved anchors. |
| `INSUFFICIENT` | Input is incomplete, malformed, or cannot establish a stable comparison and a positive calibration. |

Only `DISCRIMINATED` exits 0. Every outcome retains `native: NOT_RUN` and
`execution_authorized: false`. The sampler list is limited to the three
hypotheses above. A native claim still requires the existing exact-build
receiver, measurement and capture gates.

```sh
d=preview/systems/height-measurement-discriminator-v1
python3 -I -S -B "$d/discriminator.py" "$d/SYNTHETIC-EXAMPLE.json"
python3 -I -S -B -m unittest discover -s "$d" -p test_discriminator.py -v
```
