# Exact input follow-up015

Coordinator report PR9#issuecomment-6539258932 was read after013/014 receipts
were created. Its strat discrepancy matches the independently measured omission
of one terminal LF. The cause is now reproduced, not unresolved. Generic CRLF
conversion does not explain the already-LF strat. Crosswalk and events do use
CRLF-to-LF conversion, with both original/transformed identities retained.

All3 context paths, exact lengths, Git blob IDs, SHA256s and reversible recipes
are recorded in `batch-015-exact-inputs.json`. Historical011/012/013/014 receipts
remain unchanged observations of their stated input scopes.015 supersedes013's
remaining crosswalk limitation; it does not silently replace an old hash.

Reconstruct011 inputs from its exact pin, generate externally with the unchanged
builder, and verify with `audit_campaign_build.py`. Exact011 BUILD SHA256 is
`a6031777cdd4c5192c071353c24a366ef26aae288d71b97d9b3def635ddc5fa5`, identical
to the coordinator reproduction. All9 outputs match the original owner receipt.
Only3 input fingerprints differ from the historical selected-text011 BUILD.

The current1337 research baseline also regenerates with exact crosswalk bytes;
its9 payloads remain byte-identical to014. All27 current inputs match repository
Git blobs, and their actual byte hashes plus9 outputs pass the provenance audit.
The current BUILD SHA256 is recorded with its full manifest.143tests pass,
including9 provenance methods (6generic +3 exact historical cases). Production
builder/auditor, research and native/default repository files are unchanged.

This is provenance correction and measured regeneration, not package/native
qualification. No qualified package rebuild or promotion occurs. No editor,
campaign, battle, end-turn or save/reload test occurred. Exact starts and starting
fields stay null; native_adapter_blocked true. Independent correction re-QA is
still separate. Continue1378/1415/1444 research from the existing owner ledger.
