# Novgorod full-round ledger preview

Systems preview based on Alpha 1.1 `4522aa5dcb246e6738b55109c4238a490b39de03`
and tree `aadef2775273d36ee90d0e54d8688d2301b09685`. The model uses the
14 April 1180 Julian design opening. The existing live Summer 1180 opening,
calendar rate, actor bindings and region ownership remain as selected.

| Preview event | Earliest completed played round | Historical day |
|---|---:|---|
| `mstislav_death` | 1, ending at the 1 July boundary | 14 June 1180 |
| `novgorod_invitation_to_svyatoslav_for_son` | After the death and while the invitation gate is ready | Undated |
| `vladimir_seating` | 2, ending at the 1 October boundary, after the invitation | 17 August 1180 |
| `novgorod_posadnik_zavid_to_mikhalko` | Any explicitly confirmed completed round with the civic gate ready | Undated |

The earliest boundaries follow the retained Campaigns witness and fixed-quarter
adapter. They govern when the model may record an observation. They do not
reassign the historical day when a gate opens late. The civic office turnover
has its own gate and neither blocks nor depends on the princely sequence.
These four IDs match the Campaigns Cycle 2 notice manifest. The ledger
records synthetic confirmations. Audience, bookmark and seat checks for
displaying a future notice belong to the separate Campaigns contract.

Start with a synthetic campaign ID and zero completed rounds. An observation
must explicitly claim both whole-round completion and return of free control.
Rounds are consecutive and one-based. A date label, a local turn end, or a
faction index supplies neither observation.

Each new round carries one gate snapshot. The three princely events are
evaluated in causal order. A closed gate delays that event and its successors
to the next eligible completed round. Several events can be recorded at one
boundary when gates open late. The independent civic record is appended
after any princely records from the same callback for deterministic replay.
An identical replay of an accepted round is a
no-op. A replay with changed gates is refused, including after a reload.

Use `start(campaign_id)` and `observe(ledger, CompletedRound(...))` with the
returned immutable ledger. The second return value contains only newly
recorded events. Each event's delivery key is the pair of campaign and event
IDs. `save(ledger)` returns deterministic UTF-8 checkpoint bytes.
`restore(raw, expected_campaign_id=...)` replays the gate history to validate
the stored events and returns state without emitting any events.

Exactly-once behavior applies within the retained preview history. Opening an
older checkpoint rewinds that history, and an event can recur with the same
delivery key. An eventual native sink would need to bind its effect and ledger
state to the same save history. The actual global-round hook and origin,
actor/effect bindings, and native save/reload are unresolved. The model has no
engine or filesystem operations.

Run from the repository root with Python 3.12 and the reviewed source inputs.

```sh
python3 -I -S -B -m unittest discover -s preview/systems/novgorod-round-ledger-v1 -p test_ledger.py -v
```

The tests use the pinned Campaigns witness and calendar adapter as controls.
The new namespace is self-contained and has no runtime route.
