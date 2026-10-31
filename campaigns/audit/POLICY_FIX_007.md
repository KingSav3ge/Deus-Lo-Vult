# Event policy acceptance correction — batch 007

Benni reports independent clearance of the original13 malformed-input fixtures at
implementation195c85fbbd7da0543c6cc0aa8d1c82eacdd0fe14 /receipt25f4347, with two
inherited policy-enum gaps remaining. This successor starts from batch006 delivery
52a84ca470bf9701eeda90e5233c5947c1eb304d. The existing1185 research and its exact
tested implementation9a54278595d2dc4ae8c1304c7e501aa6a6f43343 stay separate.

The only supported inert review policies are `pre_start: context_only` and
`on_boundary: review_only`. Other strings were previously accepted because those
fields had type checks but no enum restriction. The correction adds exact value
checks after input typing. It does not add an engine operation or persistent API.

Three focused regression methods cover both unsupported values across all four
catalogue records (eight negative applications) and a positive bundle-preservation
control. The unchanged source failed all eight negative applications before the
fix. The successor rejects API validation/build, produces nonzero CLI status and
leaves no completed output for every application. Valid builds retain the reviewed
policy values and native_adapter_blocked. All105 tests pass; two independent
builds reproduce with nine payloads and four catalogue records.

No research assertion, citation, scenario or catalogue record changes. Historical
receipts remain exact; this is a new correction baseline for independent QA.
Editor, campaign, battle, end-turn and save/reload are not run. Exact starts and
unresolved starting-state fields remain null. No native activation or merge.
