# Import a cold-round trace for offline review

Cycle 6 Systems proposal from Alpha 1.5
`2cf38d1af78cb5a83d06d66503b9d136df51a71a`. The converter feeds the unchanged
[Cycle 5 trace oracle](../cold-round-trace-oracle-v1/README.md). It uses Python 3
and the standard library.

## Inputs

Supply two marker exports from the same reviewed build and disposable stage.
Keep the original captures separately. Each export contains one exact
`dlva_c5_round P1 <EVENT> [args]` or `dlva_c5_round P2 <EVENT> [args]` record per
line, in captured order and within its own process. Export the full marker
sequence, including any unexpected marker. The game log wrapper and marker
extraction are outside this tool and still require verification on the exact
engine. An export can use LF or CRLF. Its receipt hashes the actual bytes.

The operator supplies a separate UTF-8 JSON receipt with:

- `schema` equal to `dlva-cold-round-control-receipt/1`.
- `capture_kind` equal to `synthetic` for fixtures or `native` for a future
  independently verified handoff.
- `epoch` equal to `synthetic_epoch_a` for fixtures. For native handoffs, use
  the lowercase SHA-256 of the independently identified opening epoch. The
  reloaded process must emit that same token as its `RESTORE_EPOCH` value.
- `cold_exit` as the observed normal exit time and `checkpoint` with the
  unique selected save's `name` and lowercase `sha256`.
- `captures` containing exactly `P1` and `P2`. Each entry holds `sha256` for
  the marker export, `process` with integer `pid` and `started` plus `build`
  and `stage` identities, and `observations` as described below. Use the same
  clock and units for both starts and the cold exit. Native build and stage
  identities are independently pinned lowercase SHA-256 values.

Each observation value is the one-based line in that process's export after
which the operator actually observed control. Count only exported marker lines.
Record opening control after `OPEN_RAW` and return after the requested round's
`RAW_TURN`. In the reload process, also record restored control after
`RESTORE_EVENT`. The suppressed duplicate is a callback witness. It receives
no control observation. Example values from the synthetic fixture:

| Process | `observations` |
| --- | --- |
| P1 | `{"OPEN_CONTROL": 4, "LOCAL_CONTROL": 7}` |
| P2 | `{"RESTORE_CONTROL": 7, "LOCAL_CONTROL": 13}` |

Keep the independent observations and the export together. If an observation
cannot be placed in the exact sequence, retain the underlying evidence for
review.

## Usage

```sh
python3 -I -S -B preview/systems/cold-round-trace-import-v1/convert_trace.py \
  cold.markers reload.markers control.json
```

For a future native capture, add `--native-receipt-sha256 <trusted-digest>`
from the independently verified handoff. The pinned receipt binds both exports
and their process, stage, checkpoint and control observations. A pin computed
from an untrusted receipt cannot authenticate its origin. The native input
path refuses synthetic receipts, synthetic epoch or build/stage labels, pin
mismatches, and log-provided control observations. The converter verifies
sequence and integrity within that trust boundary.

Exit 0 emits exact oracle JSON to standard output. The native input path
projects the independently matched epoch to the oracle's fixed synthetic token.
Both paths emit `native: NOT_RUN` because the oracle evaluates the trace shape.
Keep the original receipt and captures as provenance. A malformed, unknown,
overflowed, incomplete or misordered sequence exits 2 without emitting JSON.
The converter reports the oracle's refusal code when applicable.

```sh
python3 -I -S -B -m unittest discover -s preview/systems/cold-round-trace-import-v1 -p test_convert_trace.py -v
```

The focused checks use synthetic data. Native capture and exact-engine
ordering remain unobserved. Any future probe still needs an authorized
disposable stage and verified capture routing.
