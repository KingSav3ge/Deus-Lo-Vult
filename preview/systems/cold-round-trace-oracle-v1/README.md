# Cold-round log trace oracle

Cycle 5 proposal on Alpha 1.4 `49ab5592fd28680e5391c82275154d2b5c074fe4`,
tree `441414e451b66f2dcba57894aff4399f6db7893c`. The package contains a plan,
synthetic trace records and a static Python test. It has no script commands to
attach and no runtime route. Native status is `NOT_RUN`.
[Cycle 4 evidence fixture](../cold-round-reload-fixture-v1/README.md)

The selected `campaign_script.txt` has 4,127 bytes, blob
`34fb40758f9ebdf4158d499b70f96d162d452699`, SHA-256
`6c2515b212645b4da0fd91393033b3100d84a9b634a69f7fec6aa31cdbee0955`.
It sets census counters at entry (lines 19–22), then samples the raw
`get_counter … turn` value at local England start and end (87–111). The
pinned REX grammar documents `NewTurnStart` with no exported actor or turn,
`GameReloaded` with no exports, a native `log` sink, and separate SCRIPT and
EVENT read predicates `I_CompareCounter` and `I_EventCounter`. The source
defines no exact-engine sink binding or observation point before all writers.
Treat these as design inputs. Exact-build ordering and persistence remain held.
[Selected script](../../../authoring/current-source36/data/world/maps/campaign/imperial_campaign/campaign_script.txt) · [Events](https://raw.githubusercontent.com/Pannoniae/rex/7cd24b52abc2c7df58f7e8b1453e7e7aaa930185/scripting/m2docs/docudemon_events.txt) · [Commands](https://raw.githubusercontent.com/Pannoniae/rex/7cd24b52abc2c7df58f7e8b1453e7e7aaa930185/scripting/m2docs/docudemon_commands.txt) · [Conditions](https://raw.githubusercontent.com/Pannoniae/rex/7cd24b52abc2c7df58f7e8b1453e7e7aaa930185/scripting/m2docs/docudemon_conditions.txt)

## Marker plan

The prefix `dlva_c5_round` was checked against selected source. The lines in
`TRACES.json` are normalized, synthetic records with a process label. A later
authorized probe would bind that label to PID plus process start, exact build
and effective stage context. Use bounded fixed tokens and fixture identifiers
only. Operator observations and underlying capture order must be independently
preserved. The oracle does not parse unreviewed native logs.

| Marker | Proposed witness |
| --- | --- |
| `COLD_LAUNCH`, `FRESH_RELAUNCH`, `NORMAL_EXIT` | Operator-observed process boundaries. Opening raw and control samples follow startup. A startup world callback advances no completed round. |
| `WORLD_CALLBACK`, `RAW_TURN`, `LOCAL_CONTROL` | Proposed engine event, separate raw sample and independent operator observation of returned local control. A request precedes all three for a credited round. Only then may `ROUND_ACCEPTED` record the raw increment. |
| `INIT_ENTER`, `SCRIPT_WRITE`, `EVENT_WRITE` | Mark entry to each initializer or writer before it can affect the two fixture stores, including declarations capable of initializing them. The once effect follows the first confirmed round and both distinct writes. |
| `CHECKPOINT_SEALED`, `CHECKPOINT_MATCH` | Bind the unique selected checkpoint by name and digest under the reviewed disposable stage and matching campaign epoch. A fresh process loads the same checkpoint after normal exit. The test tokens identify fictional files. |
| `RESTORE_SCRIPT`, `RESTORE_EVENT` | Read values 1 and 2 from separate test-only stores before any initializer or writer runs. Also check unchanged epoch and raw turn. Optional `RELOAD_CALLBACK` is context only. |
| `DUPLICATE_SUPPRESSED`, `EFFECT_ONCE` | After valid restoration, a same-epoch callback with the already accepted raw turn must produce an explicit suppression witness, with no second effect. A later newly requested round must advance once. The synthetic duplicate is a control case. A future native run records only naturally observed callbacks. |
| `CAPTURE_COMPLETE`, `OVERFLOW` | The oracle requires closed captures in both processes and a maximum of 64 records. A gap, overflow or missing suppression witness is inconclusive. A writer before the restored reads is classified as masked. |

The falsification trace inserts `ROUND_ACCEPTED 41` just after the cold
`WORLD_CALLBACK`, before the first request or local control. It must return
`FALSIFIED_RAW_CALLBACK_CREDIT`. Another trace attempts the same credit on
reload at the already-completed raw turn. The oracle separately identifies a
repeated effect following valid restoration. The matched example qualifies
only the synthetic sequence. A native probe would need a separately approved
stage, verified source–sink ordering and pre-writer visibility before any
fixture could be attached. The active Summer 1180 calendar is unchanged.

```sh
python3 -I -S -B -m unittest discover -s preview/systems/cold-round-trace-oracle-v1 -p test_trace_oracle.py -v
```
