# Stuttgart receipt checker adversarial follow-up

Source-only successor on Alpha 1.10. The [existing checker](../height-native-receipt-checker-v1/README.md)
documents the receipt shapes and runs the numerical checks. Use `gate.py`
for the current held workflow. All input and output examples here were
generated from synthetic fixtures.

| Adversarial case | Alpha 1.10 checker | This entry point |
| --- | --- | --- |
| Synthetic capture and review both relabelled as native, with matching caller-supplied pins | Native-labelled metadata match | Native method unqualified, hold |
| Rounded numbers repacked as IEEE words, then relabelled with fresh pins | Native-labelled metadata match | Native method unqualified, hold |
| A1 and A2 swapped intact, with valid seals | Order refusal | Order refusal |
| A1 and A2 carry identical readings and independently sealed evidence | Synthetic model match | Synthetic model match |
| A1 evidence appears under the same field in A2 | Reuse refusal | Reuse refusal |
| A1 process and trace evidence reused under different A2 fields | Synthetic model match | Cross-phase reuse refusal |
| One control uses a different model only in C, or consistently across all phases | Control drift or incompatible joint fit | Same refusals |

Caller-supplied digests bind document bytes. Recomputed digests and matching
labels can accompany synthetic or previously rounded readings. An IEEE
word carries its encoded value even when the value came from a rounded
display. The [Cycle 9 calibration review](../height-console-calibration-v1/README.md)
still records the numerical accessor as unverified. This entry point therefore
holds native review before parsing and only adjudicates explicit synthetic
inputs. Revisit native admission when a separately qualified method and
trusted review evidence are available.

Across A1, C and A2, each process, VM, trace, closed receipt and cache-route
evidence digest belongs to one phase even if someone moves it to a
different field. Identical measurements, immutable context, and identical
cache contents remain valid when their per-phase evidence is independent.
A synthetic match is numerical consistency only. Every outcome leaves
`native: NOT_RUN` and `execution_authorized: false`.

```sh
d=preview/systems/height-native-receipt-checker-v2
python3 -I -S -B "$d/gate.py" --synthetic \
  --map-sites MAP.json --map-sha256 MAP_SHA256 \
  --capture CAPTURE.json --capture-sha256 CAPTURE_SHA256 \
  --review REVIEW.json --review-sha256 REVIEW_SHA256
python3 -I -S -B -m unittest discover -s "$d" -p test_gate.py -v
```
