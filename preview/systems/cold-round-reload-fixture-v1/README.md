# Cold-round and reload evidence fixture

Cycle 4 Systems review on Alpha 1.3 `15c717beca42acafc4f2a7b1f1126d73d89587dd`
(tree `7b040f183e1e13959ffb4ef2cbceb5252ef4d768`). The JSON contains synthetic
observations and no attachable script, save body, actor binding or runtime route.
The fixture has no native writer or launch path. Native status is `NOT_RUN`.
[Cycle 3 binding audit](../novgorod-native-binding-review-v1/README.md)

## What the fixture checks

| Evidence | Static acceptance |
| --- | --- |
| Campaign-wide boundary | `NewTurnStart` is documented once per campaign turn with no exported faction or turn payload. The fixture records it separately from a `get_counter … turn` sample. A startup callback carries no completion credit. An end-turn request or a faction callback cannot stand in for this boundary. |
| Returned local control | A separate operator observation follows the proposed boundary and advancing raw-turn sample in this example. Neither the world callback nor the raw sample is used as proof of control. The synthetic origin is 41, followed by 42 and 43. These values demonstrate one increment per accepted round and make no assumption about the real origin or ordering. |
| First checkpoint | The example records one marker after completion, after setting distinct test-only latch values. It binds the named checkpoint to the same synthetic campaign epoch, raw turn and SHA-256. The digest is a synthetic identity token. No save file is supplied. |
| Fresh-process restoration | A normal exit precedes the new process on the same build and stage. Load matches the saved identity. Before any initializer or writer, the fixture expects the unchanged epoch and turn, SCRIPT value 1 via `I_CompareCounter`, EVENT value 2 via `I_EventCounter`, and free control. A `GameReloaded` callback is optional context and has no exported state. |
| Next completed round | A new request, global callback, raw increment and returned control establish the second accepted round. The marker does not repeat. The reload checks also reject any marker or turn credited during loading. |

The fixture-only names `dlva_c4_cold_round_s` and `dlva_c4_cold_round_e` represent
separate stores. Cycle 4 checked the prefix against Alpha 1.3's selected
authoring and runtime source. The table scans for the documented `set_counter`,
`set_event_counter` and their corresponding read predicates were pinned to the
same REX grammar as Cycle 3. `get_counter … turn` is a selected script example.
The fixture emits no command text for any of these operations.
[Event grammar](https://raw.githubusercontent.com/Pannoniae/rex/7cd24b52abc2c7df58f7e8b1453e7e7aaa930185/scripting/m2docs/docudemon_events.txt) · [Command grammar](https://raw.githubusercontent.com/Pannoniae/rex/7cd24b52abc2c7df58f7e8b1453e7e7aaa930185/scripting/m2docs/docudemon_commands.txt) · [Condition grammar](https://raw.githubusercontent.com/Pannoniae/rex/7cd24b52abc2c7df58f7e8b1453e7e7aaa930185/scripting/m2docs/docudemon_conditions.txt)

## Replay

`CASES.json` gives one positive trace and explicit single-edit negative variants.
Each variant names the gate that must refuse it. An additional positive control
omits the opening and reload callbacks to show that they are not round witnesses.
Run the standard-library tests from the checkout root.

```sh
python3 -I -S -B -m unittest discover -s preview/systems/cold-round-reload-fixture-v1 -p test_fixture.py -v
```

This checks one proposed observation sequence. A native probe still needs an
authorized disposable stage, exact engine and script route, a way to witness
global delivery and returned control independently, and typed latch reads before
any initializer. Missing or masked readback is inconclusive. The selected
Summer 1180 / `0.50` calendar stays as selected. Native Novgorod binding remains held.
