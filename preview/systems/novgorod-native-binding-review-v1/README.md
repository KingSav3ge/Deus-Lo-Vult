# Novgorod native binding review

Baseline `3db56112a1b73793b1227be3d54a77dff6c9a70d`, tree
`2c992f72a8ad748f32cfd91737cb082cb290bd42`. Native binding is held.
`NewTurnStart` is a documented campaign-wide candidate. The selected script
provides no witness for its ordering, returned player control, or restoration.
No executable fixture belongs in this review.

## Timing and state

The selected `descr_strat.txt` opens in Summer 1180 at `0.50` (lines 102–104)
and names `campaign_script.txt` (31046–31047). The source manifest and provider
map agree on the routed script, 4,127 bytes, blob
`34fb40758f9ebdf4158d499b70f96d162d452699`, SHA-256
`6c2515b212645b4da0fd91393033b3100d84a9b634a69f7fec6aa31cdbee0955`.
The map gives that same pin before and after the retained route. The ledger's
April 14 Julian start and July/October boundaries are offline labels.
[Selected script](../../../authoring/current-source36/data/world/maps/campaign/imperial_campaign/campaign_script.txt) · [Selected scenario](../../../authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt) · [Provider map](../../../reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json)

| Surface | Evidence and limit |
| --- | --- |
| Faction callbacks | `PreFactionTurnStart` branches on `FactionIsLocal` (46–56). The local England census uses `FactionTurnStart` and `FactionTurnEnd` with `FactionType england` (87–123). Both increment the same sequence and sample `get_counter … turn` (89–92, 108–111), also sampled at entry (22). These measure callback delivery and a raw value. The end-turn button monitor (79–81) measures input. None establishes completed global rounds or returned control. |
| Campaign start-of-turn and reload | The generated grammar documents `NewTurnStart` once per campaign turn with no exported faction, and `GameReloaded` with no exports. The selected script registers neither. Their delivery on fresh open and exact reload, order relative to faction/AI work and free control, and the raw turn origin are unobserved. No documented event in the checked grammar both identifies a completed round and proves returned control. |
| SCRIPT counters | Selected source uses `declare_counter`, `set_counter`, `inc_counter`, and `get_counter`. The grammar supplies `I_CompareCounter` for reads. The entry assignments at lines 19–39 can mask restored values. `show_counters` is a census example, with no saved-state guarantee. |
| EVENT counters | The selected script writes `governor_present` and `is_the_ai` using `set_event_counter` (44–84). Selected traits and ancillaries consume `I_EventCounter` (for example, traits 19837 and ancillaries 8372). The grammar also lists `inc_event_counter` and the `EventCounter` notification. These establish syntax and separate namespaces. A notification, `terminate_monitor`, and unconditional initialization do not demonstrate a save-scoped once-only guard. |
| Squirrel loader | The separately retained shipped example `script/main.nut` (4,360 bytes, SHA-256 `7b978416c45b4306ccc5eaa6bc02fdc82ca0d33164b6272c53725d7f748b78f0`) uses `campaignMapLoaded` and in-memory module guards at lines 84–102 and 125–129. This earlier fixture is outside the selected source route. It supplies no native save state or global-round bridge. |

The grammar is pinned to REX source commit
`7cd24b52abc2c7df58f7e8b1453e7e7aaa930185`. Its events, commands and conditions
blobs were independently rehashed. Equivalence with the installed executable
remains unverified. [Events](https://raw.githubusercontent.com/Pannoniae/rex/7cd24b52abc2c7df58f7e8b1453e7e7aaa930185/scripting/m2docs/docudemon_events.txt) · [Commands](https://raw.githubusercontent.com/Pannoniae/rex/7cd24b52abc2c7df58f7e8b1453e7e7aaa930185/scripting/m2docs/docudemon_commands.txt) · [Conditions](https://raw.githubusercontent.com/Pannoniae/rex/7cd24b52abc2c7df58f7e8b1453e7e7aaa930185/scripting/m2docs/docudemon_conditions.txt)

## Event gates still held

| Ledger ID | Missing native evidence |
| --- | --- |
| `mstislav_death` | A uniquely bound Mstislav and a confirmed death of that incumbent. Existing `FatherDiesNatural` triggers use family context. `CeasedFactionLeader` can report loss of office. `I_CharacterExists` takes a name. None uniquely identifies the desired person and cause. The selected carrier Aleksandr has no historical identity binding. |
| `novgorod_invitation_to_svyatoslav_for_son` | A confirmed invitation after that death, with the reviewed recipient, response and save identity. The documented `historic_event` offers response counters. No selected owner, offer identity or reload behavior connects those counters to this event. |
| `vladimir_seating` | The invited Vladimir's unique identity and confirmed seating after the invitation. `BecomesFactionLeader` has trait and ancillary consumers, but supplies only a notification. The separate faction token `vladimir`, an heir, and a spawned replacement do not establish the invited person. |
| `novgorod_posadnik_zavid_to_mikhalko` | An independently observed civic office transfer. No selected office binding or confirmed handover appears in the audited inputs. A princely callback or elapsed turn is insufficient. |

The ledger still requires both a completed round and returned control, in
addition to event-specific confirmation. Its preview checkpoint proves
deterministic replay only within that saved history. Restoring an older
checkpoint can reopen the same delivery key. [Ledger](../novgorod-round-ledger-v1/README.md) · [Campaigns event contract](../../../reports/dlva-cycle2/campaigns-novgorod/events.json) · [Factions preview](../../../reports/dlva-cycle2/factions-novgorod-actor-binding-v1/PREVIEW.json)

## Smallest later native probe

On one separately released disposable stage, bind the exact engine, script
route, effective config and protected save routes. Use an actor-free
observation with one test-local SCRIPT latch and one EVENT latch, distinct
nonzero terminal values, and bounded fixed observation tokens. Confirm the
build can expose their restored values before any initializing writer.

1. At fresh free control, record the opening raw turn and callback order. Do
   not count opening callbacks as completion. Request one turn and observe
   the candidate global boundary, AI/faction processing and free control.
   Accept exactly one completed round relative to the measured opening. Write
   the latches and emit one test marker after the admitted boundary.
2. Save one unique named post-turn checkpoint. Exit normally, relaunch the
   same build, and load that exact path and SHA-256 in the new process. Before
   any writer, require the same epoch, raw turn and both typed values. Load
   alone must add no completed round or marker.
3. Allow one further full turn. Require one more confirmed round and zero
   duplicate markers. Early delivery, duplicate completion, lost state or
   a repeated marker fails the corresponding check. Missing logs or a reset
   before observation leave the relevant check inconclusive.

That result would qualify a narrow timing and latch pattern. Real event
qualification still requires a later authorized observation on bound actors
or an office-specific source, with independent controls:

- Death: distinguish the bound incumbent's confirmed death from an unrelated
  death or an incumbent who leaves office alive.
- Invitation: observe the scoped offer after the confirmed death. An unrelated
  offer or an offer before the death must leave the gate closed. If acceptance
  is separately required for implementation, observe accept and decline in
  distinct disposable histories.
- Seating: confirm the invited actor actually entered office after the
  invitation. A different promoted character or heir notification must
  leave the gate closed.
- Civic: confirm this office's named transfer independently of princely
  success. A princely transition alone must leave the civic gate closed.

No calendar change or actor effect is part of the actor-free probe. Native
result `NOT_RUN`.
