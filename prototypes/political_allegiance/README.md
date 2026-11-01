# Political allegiance: isolated offline prototype

## Current admission/replay increment

Branch `dlva/systems/political-allegiance-admission-20261101` reconciles the frozen prototype `0dec693c5013e06b28495e629f856d423b0b4849` with qualified Main `4cac49448cf89e734ff06c945ae0b9a94c608cd2` (.7). The source coordinator remains the sole implementation writer. Main, all391 native files, maps, Windows checkout and launcher remain unchanged by this isolated work.

`admission.py` accepts an exact six-field authored envelope: campaign, event ID, sequence, turn, kind and payload. It hashes the complete envelope using deterministic UTF-8 JSON, rejects invalid numeric representations and duplicate JSON keys, and keeps transport metadata outside that envelope. Identical replay returns a complete unchanged snapshot even after sealing or JSON restoration. A changed envelope under an accepted ID rejects. Fresh events require the expected campaign, next sequence and a permitted turn. Rejected events consume no sequence, digest, domain mutation or staged clock advance.

This layer supports only ISSUE_DEMAND, ACCEPT and SEAL_TURN domain transitions. Acceptance remains a promise, not observed peace. Seals require confirmed completeness, an exact horizon and the pre-event accepted-sequence watermark. Clock, domain, seal, sequence and digest changes are staged on one clone and returned together. This proves an in-memory transaction plus strict JSON roundtrip, not durable filesystem recovery or M2EX save/load.

Run the current batch from the repository root:

```sh
python -B -m prototypes.political_allegiance.compare_admission_oracles
python -B -m unittest discover -s tests -p 'test_political_allegiance*.py' -v
```

The new comparator executes13 exact authored admission/replay cases and all15 of their final assertions, with explicit error-code and no-mutation checks. Its deep-copied seed uses authored JSON Pointer patches. PREVIOUS_ACCEPTED_SEQ placeholders are frozen once during materialization of these selected fixtures, never reevaluated during replay. That resolver is deliberately limited to the selected fixture shape, not a general protocol harness. The original14 subject-finding projections remain independently executable. Together they touch27 distinct authored case IDs; zero complete owner-protocol cases and zero of12 recovery scenarios are claimed. The remaining40 case IDs are outside both demonstrated subsets.

`ADMISSION-STATE-SCHEMA.json` describes the wrapper. Validate its core separately with `STATE-SCHEMA.json`, then use `admission.validate_stream` for numeric, contiguous-ledger, clock and binding invariants. Envelope integers support2^53-1; the inherited domain clock/epoch limit remains2^31-1 and rejects unsupported large domain times atomically. General incarnation/terms transitions, independent multi-demand fanout, membership/authority recovery, escalation and durable effect queues remain unimplemented here. The native adapter still unconditionally raises.

The four historical source6 receipt regression tests now use an isolated byte-exact source6 fixture/helper. The active source verifier retains Main .7 behavior; an older receipt test does not roll back current validation or rewrite failed history.

## Preserved core subset

The following core model originated on `dlva/systems/political-allegiance-prototype-20261101`, derived from qualified Source Edition 2026.10.31.6 at `c8881a316448547b57436c8ca2e889a7af652ec4`. Its frozen published milestone is `0dec693c5013e06b28495e629f856d423b0b4849`. The admission layer above is a separate bounded successor, not blanket completion of the core's remaining contract gaps.

Run from the repository root with Python 3.12 or newer:

```sh
python -B -m prototypes.political_allegiance --state prototypes/political_allegiance/fixtures/state.json --events prototypes/political_allegiance/fixtures/events.json
python -B -m unittest discover -s tests -p test_political_allegiance_prototype.py -v
python -B -m prototypes.political_allegiance.compare_owner_oracles
```

The first command reads authored JSON and prints canonical offline state. It does not issue native commands or write game/source files. `native_adapter.apply_native_effects` always raises `NativeAdapterBlocked`. Importing this package does not attach it to the campaign.

## Demonstrated subset

`imperial_membership` and `crown_allegiance` are explicit relationships to stable sovereign offices. Their obligations and deterrence scores are configured separately. Office authority, individual standing, religion and controller type remain distinct. The fixture's Bohemia/Florence and Brittany/Toulouse relationships, authority values, religions and obligations are deliberately synthetic; they establish no historical membership, native faction personality or bookmark starting state.

Members can fight each other. Advice against attacking the current sovereign is directional and advisory, never a declaration veto. Human refusal and explicit eligible rebellion remain possible. No universal alliance, globally loyal personality, Catholic membership or papal rebinding is introduced. Foreign-war policy, payments and military service remain actual JSON nulls; there is no inferred foreign intervention.

A confirmed bilateral notice starts pending. Accepting is a promise: war continues and no reward occurs. A fresh peace observation for the named conflict changes an eligible notice to observing. Compliance requires a separate completeness attestation through the exact inclusive deadline and qualifying peace history as of that deadline. The clock alone supplies no evidence. Late peace cannot repair expiry; later war cannot rewrite a properly sealed older window. Renewed aggression within an open window, even under a different conflict ID, records the aggressor as violated and the other party as suspended for review. It does not automatically blame or penalize the victim.

Refusal and expiry do not automatically impose penalties or bans. Penalties require explicit current-sovereign authorization tied to an attributable subject finding. Event digests reject conflicting replay; sanction keys and subject-finding identity prevent a second penalty under a new delivery ID or new key. Bans and enforcement are separate explicit offline decisions. Succession/deposition changes the office epoch, invalidates open notices, marks old bans for review and supersedes old enforcement permission. Membership and member-ruler epochs are snapshotted; stale open notices, sanctions and active bans reject.

`STATE-SCHEMA.json` describes the persisted JSON shape. `loads`/`validate_state` additionally enforce references, epochs, timelines and replay invariants. Both are required; schema validation alone does not establish semantic validity or authentic observations. Errors leave the caller's input unchanged and do not consume the event ID. JSON roundtrips demonstrate offline serialization only.

## Explicit contract gaps

This first increment is a tested subset of the mechanics owner's design, not execution of its acceptance packet:

- The owner's exact CONTRACT.json and FIXTURES.json are now verified via the separately authorized GitHub data-blob handoff; their byte-identical authored inputs are under `owner-inputs/`. The original Library object was not materialized here. The comparator executes all final assertions for14 selected cases through an explicit subject-finding projection;53 cases are NOT_IMPLEMENTED, and none of12 recovery scenarios is executed. Zero full owner-protocol cases are claimed. Selected valid contiguous envelopes do not test the owner's sequence/campaign admission, incarnations, failed-event consumption or digest policy. The comparator clones the seed, applies authored JSON Pointer patches and freezes watermark placeholders at materialization. It supplies a neutral zero reward/penalty policy and certifies no economic equivalence.
- The model uses one bilateral demand envelope with per-subject responses/findings. The owner's separate subject-demand lifecycle, fanout across multiple independently bound notices and all recovery sequences remain unqualified.
- Atomic reissue, membership leave/transfer/rejoin, member-ruler transition events, authority-dispute suspension/recovery and an effect-delivery queue are not implemented. Unknown event types reject. Loaded open epoch contradictions reject; this does not implement those missing transitions.
- Separate escalation state and the owner's escalation-before-ban rule remain unimplemented. This subset permits an explicitly authorized secular ban after a current-context refusal or explicit rebellion. That difference is not contract clearance. Penalty magnitudes must be explicit synthetic policy values; uncommitted/null penalties are not implemented.
- One member cannot have multiple overlords in this increment. Ambiguous relationships reject rather than silently select an office.
- Observation ordering within one turn follows authored delivery order. A seal is a trusted offline assertion of complete history, not proof of an engine event feed. The schema/version is experimental, with no migration guarantee.
- No installed M2EX callback, executable/source correspondence, native persistence, actual AI deterrence, diplomacy, papal-hook reuse, movement or gameplay has been demonstrated. This is not an arbitrary-hostile-code sandbox.

The next mechanics increment should implement a bounded group of the53 remaining verified owner oracles and settle these differences and implement only a bounded agreed contract. Native adaptation stays blocked until exact installed API evidence and independent native validation are available.

See [scope and provenance](../../integration/political-allegiance/PROTOTYPE-MANIFEST.json). No map, location or territorial assignment is made. Geography must qualify before locations, then faction holdings. Important subordinate polities remain design candidates with distinct dates/identities; this prototype allocates no native slots.
