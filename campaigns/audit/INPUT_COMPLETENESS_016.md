# Complete input contract016

Coordinator's exact reproducer is PR9#issuecomment-6539332080. The old auditor
accepted an omitted overlay key and a matching owner receipt reduced to one
unrelated README hash. This defect concerns input completeness, not the proven
terminal-LF/CRLF explanation. Historical receipts and all research remain intact.

The auditor now independently derives the known builder inputs from source:
7 fixed context/tool paths,9 canonical scenario files, catalogue/sources files,
and all scenario/event/research JSON glob paths. Required canonical files must
exist. Source validation enforces nine accepted scenarios, packet uniqueness
and reciprocal research joins, so removing a packet cannot shrink requirements.
Exact path-set equality AND count are checked. Counts are25 for011,26 for012,
and27 for the current source, not a future hardcoded26. Full expected path lists
for all three verified source profiles are in `batch-016-validation.json`.

Malformed JSON duplicate keys reject before fingerprint comparison. Unexpected
real files and equal-count substitutions reject. Missing source and receipt
entries cannot jointly reduce the required fixed set. Byte hashing remains raw;
original/transformed encoding and newline identities from015 are unchanged.

The same four coordinator mutations, each with a matching owner record, reproduce
old exits[0,1,0,0] and corrected exits[0,1,1,1]. See batch-016-fixture-results.json.
Execution used verified source exports, not the coordinator's Git archive command.
Valid011/012/current controls pass25/26/27inputs and9outputs respectively.
150tests pass, including7 new inventory methods and deletion of every current
required path. Prior raw-byte, duplicate and policy cases remain. Two fresh current
builds and their complete BUILD match015 byte-for-byte. Production builder,
research, native/default files and existing valid candidate outputs are unchanged.

This audits supplied source, not an automatic remote commit attestation. The
current input identities were separately verified to Git in015. No full clone,
LFS/package or native results claimed. Independent016re-QA remains pending.
Exact starts/states stay null; native_adapter_blocked true. Continue1378/1415/1444.
