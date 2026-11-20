# Cycle 3 Novgorod notice replay

**Status:** Released for offline review. Native delivery is held.

**Base:** Alpha 1.2, private ref `codex/alpha12-source-sync-20261120`, commit `3db56112a1b73793b1227be3d54a77dff6c9a70d`, tree `2c992f72a8ad748f32cfd91737cb082cb290bd42`.

**Campaigns claim:** Four offline additions under `reports/dlva-cycle3/campaigns-novgorod-replay-v1/`. `SCENARIO.json` is the input and exact eleven-file Git readset. `replay.py` loads the actual Alpha 1.2 Systems ledger and calendar, joins their outputs to the Alpha 1.2 Campaigns manifest and English notices, and renders the new notices. `REPLAY.json` captures exact titles, bodies, delivery identities, checkpoints, and refusal reasons. This handoff records the scope. The original ledger, text and actor preview are only inputs. The replay has no native route.

| Observation | Synthetic gate result | Actual notice rendered | Historical day kept in the ledger |
|---|---|---|---|
| Round 1 · 1 July 1180 | Civic confirmed while death is held. Invitation and seating wait for the predecessor. | A New Posadnik for Novgorod | Undated |
| Round 2 · 1 October 1180 | Death gate opens late. Invitation holds the seating chain. | The Death of Prince Mstislav | 14 June 1180 Julian |
| Round 3 · 1 January 1181 | Invitation confirmed. Seating gate remains closed. | Novgorod Sends for a Prince | Undated |
| Round 4 · 1 April 1181 | Seating gate opens after both predecessors were recorded. | Vladimir Takes the Prince's Seat | 17 August 1180 Julian |
| Round 5 · 1 July 1181 | All gates true in a fresh completed round. | No notice | — |

The round labels are preview observation boundaries. They do not redate an event. The civic notice appears first because the synthetic scenario confirms it independently while the princely chain is blocked. This order makes no claim about the historical timing of the civic transfer. The fixture assumes a compatible April bookmark and a local Novgorod player controlling the named seat. It exercises rendering of eligible new ledger records. Other audiences and alternate campaign histories remain outside this replay.

The pre-round callback with no return of free control was refused without changing checkpoint bytes. Round-1 restore kept the pending succession and emitted nothing on an identical repeat. Round-4 restore preserved byte-exact checkpoint history. Identical repeats of rounds 1–4 emitted no notices, and a changed round-4 snapshot was refused without state change. Each of the four renders has a unique campaign-run and event ID pair. An older checkpoint can intentionally rewind the ledger and reemit the same delivery ID. This result applies to the restored history in the offline model.

## Review and rollback

Run from the receiving root, with the exact base commit available in the repository.

```sh
review=reports/dlva-cycle3/campaigns-novgorod-replay-v1
python3 -I -S -B "$review/replay.py" --repo . | cmp - "$review/REPLAY.json"
python3 -I -S -B -m unittest discover -s preview/systems/novgorod-round-ledger-v1 -p test_ledger.py -v
```

The producer reproduced the replay byte for byte, ran 21 upstream ledger tests, and cold-applied the exact four-path patch and inverse. The inverse restored the full baseline tree. The transport receipt records the exact deltas and hashes. Source controls verified the live `1180 summer`, `timescale 0.50`, and unchanged Aleksandr placeholder. The 14 April 1180 Julian Spring design remains in the offline fixture. No change is selected for any of the 414 native inputs or 40 provider routes. No native tests ran.

**Open gates for Systems, Factions, and Integration:** Verify a same-build global round counter, origin, completion and return-of-control hook. Establish stable incumbent, invitee and civic office identities and accepted native state predicates. Resolve effective event text/localization and message sink. Qualify exactly-once event delivery and suppression across actual saves, including alternate timelines, after tying the sink to the selected save history. Integration alone may receive this offline patch. No Forge write is requested.
