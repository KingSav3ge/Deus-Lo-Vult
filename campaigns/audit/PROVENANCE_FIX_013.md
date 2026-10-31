# Overlay provenance addendum013

Historical receipts are retained as observations of actual selected-text builds.
They do not identify raw repository overlay bytes. The strat snapshot omitted
one terminal LF (not a CRLF conversion); events converted CRLF to LF. Exact
lengths, SHA256s, Git blob IDs and reversible recipes are in
`batch-013-provenance.json`. Earlier generic normalization wording was incomplete.
The same historical hash values occur in earlier receipts; those values are not
silently replaced by raw-source identities.

All25 original batch011 input hashes and its complete BUILD reproduced exactly.
Raw overlay regeneration for011 and012 changes exactly two input hashes in each
BUILD. All nine candidate payloads in each comparison remain byte-identical.
Research, scenarios, catalogue, production builder and repository native/default
source are unchanged. Local overlay context is now hydrated to verified raw Git
blobs; the crosswalk retains its separately stated selected-text limitation.

`tools/audit_campaign_build.py --root ROOT --output OUTPUT [--receipt OWNER_JSON]`
verifies actual input bytes, output inventory/hashes and owner/BUILD equality.
It does not normalize either side. A historical selected-text owner receipt
against raw overlay inputs rejects as expected; changing its hashes alone is not
a valid repair.135tests pass, including6 new byte/provenance cases. Current raw
builds reproduce; no editor, game, package, LFS or native results are claimed.

The coordinator's exact report could not be retrieved from the accessible PR
conversation or Personal Context. The explicit request with independent findings
is PR9 comment6539223343. Do not call these findings confirmation of that unseen
report. Keep the follow-up open and compare any supplied reproduction before
closing the coordinator concern. Next source research remains1337, then1378,
1415 and1444. Starts/starting fields stay null and native_adapter_blocked true.
