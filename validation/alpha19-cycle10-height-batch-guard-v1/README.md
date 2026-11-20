# Offline height-batch guard

Source-only proposal on Alpha 1.9 commit
`08261b98738dd7fb27c71dc66146891896e8f9cc`, tree
`305b76f457577bbed283fee27ccebec7a437ad9b`. Runtime baseline is
the separately pinned staged Alpha 1.0 A. This guard reads inputs
and prints a JSON verdict. It does not write a candidate, approve a
launch, or choose a height provider.

## Run on an approved read-only receiver

Use little-endian Windows or Linux Python with the standard library.
Supply the four exact effective files through their approved paths.
The guard reads raw bottom-origin disks in memory. It verifies the
full A and candidate HGT hashes and both authored TGA hashes before
decoding their exact frames. For example:

```powershell
python -I -S -B .\guard.py --reference C --a-hgt PATH_A --candidate-hgt PATH_C --regions PATH_REGIONS --features PATH_FEATURES
```

| Reference | Exact authorization supplied by the guard |
| --- | --- |
| `A` | A as both inputs, empty allowlist. Expected `NO_OP`. |
| `C` | Exact Stuttgart one-word scope, subject to all static checks. |
| `full-R` | Diagnostic scope with no approved edits. An exact, changed R is rejected as undeclared. The report includes total undeclared words and authored/gradient diagnostics for Salalah and Huallaga. |

To check another bounded batch, replace the reference flag with
`--plan PLAN.json --plan-sha256 REVIEWED_PLAN_SHA256`. Obtain the digest
from the independently reviewed plan. An unreviewed digest does not
grant approval. The plan envelope is:

```json
{
  "schema": "dlva-height-batch-plan/1",
  "candidate_sha256": "REPLACE_WITH_THE_EXACT_CANDIDATE_SHA256",
  "edits": [
    {
      "raw_bottom_xy": [5001,2171],
      "before_hex": "008c0244",
      "after_hex": "b671f243",
      "allow_sign_change": false
    }
  ]
}
```

A plan can specify at most 4,096 words. This is a source review scope
limit. An undeclared or missing word, an incorrect preimage/postimage,
or a signed-zero bit change outside the allowlist causes rejection.
The guard compares every raw word, while detailed checks run only on
the declared words and the two named diagnostic nodes. Save the stdout
JSON in the separate evidence directory and retain the exit code.
`NO_OP` and `PASS` use exit 0. `REJECT` and input `HOLD` use exit 2.
Detailed findings are capped at the first 16 in raw row-major order.

## Static guard policy

At an odd node coordinate the incident logical index is `q//2`.
At an even coordinate the incident set is the in-bounds pair
`q//2-1,q//2`. Join the incident region and feature pixels directly
by raw tile index. Only unambiguous ordinary single-region land is
in scope. Reject water/mixed coast, town/port markers, nonblack feature
support or a region-color boundary. Crossing from nonpositive to positive
height at authored water or coast is flagged as a coast-bridge risk.
This is a static risk flag.

Nonpositive-to-positive changes require exact per-word approval and
all other checks. Approval cannot waive coast, marker, feature, region
or edge checks. Nonpositive new output on authored land is refused.
At every changed node, compare all eight edge steps using both actual
candidate endpoints, including other changes in the same batch.
Reject any increase in absolute edge step or any value outside the
original 3×3 stencil range. The range check also catches a locally
uniform collapse that can evade the centre's edge check. These are
conservative baseline-relative constraints in encoded units. They
supply no physical slope threshold, navigation result, or calibration
of a real watershed. Native testing stays `NOT_RUN`.

## Evidence and checks

[FIXTURES.json](FIXTURES.json) separates exact reported centre words
and support counts from synthetic neighbor arrays and illustrative
region colors. Source coordinates and offsets are:

| MSI observation | Raw high XY / HGT byte | A → full-R |
| --- | --- | --- |
| Salalah, three sea and one land | (6552,1034) / 28155152 | `203c22c4` → `1b56b245` |
| Huallaga, two same-district land tiles | (2519,114) / 3111340 | `6d859e45` → `6dcb5f43` |

Salalah's reported centre flips sign at mixed coastal support.
Huallaga remains positive. Its synthetic fixture supplies an unsafe
neighbor context to exercise both gradient and envelope refusals.
Local production A/C/R files and the exact regions body were
unavailable here. The real Huallaga gradient and the Windows run
remain to be checked.

```sh
python -I -S -B -m unittest discover -s . -p test_guard.py -v
```

This add-only patch includes four source files. Its inverse removes
them and restores the exact Alpha 1.9 tree. Any later native trial
requires its separate containment and measurement gates.
