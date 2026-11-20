# Stuttgart A/C/A receipt checker

Offline adjudication on Alpha 1.9. The [existing receipt and Map packet](../../../integration/cycle7-height-runtime-evidence-v1/README.md)
are inputs in their existing formats. The Map packet must project all six
[corrected panel](../../../validation/alpha17-cycle8-stuttgart-panel-v2/PANEL.json)
sites with the IDs and bottom-origin HGT node coordinates in the
[Cycle 9 calibration review](../height-console-calibration-v1/README.md).
Use `PROBE` for `probe`, `HELD_OUT` for the two `held_*` sites and
`FIXED_CONTROL` for the other three. The existing cold VM and provider
checks apply to all three phases.

## Inputs and repeat evidence

Supply the Map packet, Cycle 7 capture and companion review with their
independently trusted SHA-256s. The companion JSON has these exact fields.

| Field | Content |
| --- | --- |
| `schema` | `dlva-stuttgart-receipt-adjudication/1` |
| `capture_sha256` | Digest of the exact Cycle 7 capture file |
| `review_status` | `INDEPENDENTLY_REVIEWED` or `SYNTHETIC_FIXTURE` in explicit synthetic mode |
| `method` | `route` is `HUMAN_READ_ONLY_CAPTURE` or `ACTIVE_CAMPAIGN_CONSOLE`. `source` is `ACTIVE_CAMPAIGN_TERRAIN`, `mode` is `READ_ONLY`, `output` is `ORIGINAL_IEEE754_BITS`. Include `format`, `units` and `qualification_evidence_sha256`. The independent method evidence must bind exact build and precision, confirm that higher values mean higher terrain, and establish that the read came from the active campaign. |
| `calibration` | `absolute_error_f64_le` is the reviewed nonnegative hard bound per reading in measured units, including original precision/quantization and measurement uncertainty. Include `repeat_tolerance_f64_le` and `minimum_drop_f64_le` copied from the capture and `uncertainty_evidence_sha256`. All three limits are fixed-width binary64 little-endian hex. |
| `mapping` | `sites` maps the six IDs to the exact bottom-origin HGT node coordinates. `registration_evidence_sha256` identifies the reviewed source-to-measurement mapping. |
| `repeats` | An ordered A1, C, A2 array. Each item has `phase`, the run's `closed_receipt_sha256`, a distinct `repeat_capture_sha256` and `samples` with all six original fixed-width hex words from an independent second read in that same run. Equal words are allowed. Reused evidence digests are held. |

The capture's method, calibration and mapping hashes are the digests of
the respective companion objects encoded using the existing sorted compact
ASCII JSON rule, without a final newline. Verify the underlying qualified
method, registration, uncertainty and repeat records before supplying the
file pins. The checker verifies their bindings and consistency. Digests
alone cannot authenticate those underlying observations. Scratch VM, HGT,
TGA, visual estimates and rounded or repacked transcriptions are excluded.
The Cycle 9 accessor remains unverified.

## Decision

All six A1/A2 sites must agree, and the five controls must also agree in C.
The gate checks both reads against repeat tolerance and the declared hard
error bound. The probe drop must exceed zero and meet the calibrated
minimum after accounting for both A runs, repeats and uncertainty. A neutral
probe, including a corner-only neutral prediction, stays held.

A single positive affine conversion is anchored at the two invariant
sites, then checked against both rough controls, the adjacent negative
and the probe. The Cycle 8 discriminator supplies the three source
samplers. Reported rounded panel statistics contribute closed half-last-
place intervals, with exact arithmetic on the available low anchor and
probe values. Hold if the direct, mean-nine or corner prediction bands
touch or overlap, the observed drop could match several or none, or the
joint fit depends on the unobserved digits of the panel.

```sh
d=preview/systems/height-native-receipt-checker-v1
python3 -I -S -B "$d/checker.py" --map-sites MAP.json --map-sha256 MAP_SHA256 \
  --capture CAPTURE.json --capture-sha256 CAPTURE_SHA256 \
  --review REVIEW.json --review-sha256 REVIEW_SHA256
python3 -I -S -B -m unittest discover -s "$d" -p test_checker.py -v
```

Exit 2 reports `HOLD`. Exit 0 with `SUPPLIED_CAPTURE_DISCRIMINATED` records
consistency of supplied metadata for this one tile. Pass `--synthetic` to
evaluate a synthetic fixture explicitly. Its successful result is
`SYNTHETIC_DISCRIMINATED` with `native: NOT_RUN`. This adjudicator grants
no execution authority and supplies no terrain geometry, rendering or
broader runtime result.
