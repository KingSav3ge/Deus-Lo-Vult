# Bounded offline admission/replay checkpoint

Branch `dlva/systems/political-allegiance-admission-20261101`; tested source `0fe4599020c389365b67f1fa941f4755ad7de865`, based on frozen Main `4cac49448cf89e734ff06c945ae0b9a94c608cd2` and prototype `0dec693c5013e06b28495e629f856d423b0b4849`.

Actual Linux qualification: 652/652 combined tests,25 source checks,6 editor preflight checks. All391 native files, maps, ownership, scenarios, AI, registry and overlay match Main. The active source verifier is unchanged; four historical source6 receipt regressions now use a private exact historical fixture/helper.

The new layer executes13 authored admission/replay cases and15 final assertions. The earlier14 disjoint subject projections remain separate:27 partial case IDs, zero full owner-protocol cases and zero recovery scenarios. ISSUE/ACCEPT/SEAL are the only supported domain transitions in this layer. Full envelope hashing, strict numeric/JSON handling, fresh sequence/campaign/time admission, immutable replay and clone-only rejected-event atomicity are tested. Envelope integers allow2^53-1; the inherited domain clock/epoch range remains2^31-1 and rejects unsupported times without mutation.

Independent schema review validates33 wrapper/core snapshot pairs and18 negative-wrapper controls; its original evidence is the reviewer transcript, explicitly attributed in the supplied record. JSON shape is insufficient without runtime semantic validation. This is offline JSON, not durable recovery or M2EX persistence. The native adapter always raises. No new Windows prototype testing, GUI, engine AI or gameplay is claimed.

The publication adds only these evidence files after the tested source. Main and canonical Windows/launcher stay4cac. No ZIP or native activation. Geography must qualify before locations, then territorial assignment. PR21 remains source-held with a verified synthetic handoff comment and no owner acknowledgment; queued authoring/research remain separate.
