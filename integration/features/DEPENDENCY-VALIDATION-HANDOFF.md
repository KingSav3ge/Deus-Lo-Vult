# Dependency validation successor

This bounded repair starts at feature-owner commit
`1c45b05cc7b3f3acf79ff490d376b6b3dd399a85` on
`dlva/features/overnight-20261030`, based on combined main
`61422607177de62a4ea4b076778196146d21be43` (edition 2026.10.30.3).
The dedicated successor is `dlva/features/dependency-validation-20261031`.
The original feature branch, PR 12 and private donor-source review remain owned
by their existing workstream. Integration belongs to the coordinator.

The graph previously put every unresolved literal import into one list and the
CLI exited successfully even for required gaps. Report schema 2 distinguishes
`required`, `conditional`, `optional`, `disabled` and `unknown`, with evidence
and separate source resolution. Local and inherited requirements are retained:
a conditional or optional route does not promote its descendants to required;
an additional required route still causes a required missing import to fail.
Disabled edges are reported without traversing their targets. Required missing
or ambiguous imports produce a report and exit 1; invalid input exits 2. Exit 0
means only that known required source dependencies have no identified gaps.
External `game.*` modules always retain `runtime_api_compatibility=untested`.

The lexical source mode evaluates literal true/false guards only. Named flags,
function invocation, unmodelled control flow and catch rethrows retain
conditional/unknown states. A try/catch without a lexical throw preserves the
optional fallback classification; handler success is untested. This tool is not
a complete Squirrel parser, interpreter, loader or API compatibility test.

## Two separate inputs

`--bundle` retains the original inert, compressed source-bundle contract:

```sh
python -B tools/audit_gr_feature_graph.py --bundle EXTERNAL/gr-script-sources.json --entry data/campaign/sub/GrimReality/script/main.nut --baseline-commit 1c45b05cc7b3f3acf79ff490d376b6b3dd399a85 --output NEW_EXTERNAL_SOURCE_REPORT.json
```

`--mechanics-index` accepts an extracted metadata-only handoff directory. Keep
the output outside that directory. Every listed member's size and SHA-256,
source IDs, entrypoint hashes and dependency joins are checked. Classification
evidence remains a metadata assertion; the original donor source bytes were
not recovered or reparsed. Metadata is rejected as a source bundle and a source
bundle is rejected as mechanics metadata.

```sh
python -B tools/audit_gr_feature_graph.py --mechanics-index EXTERNAL/metadata --baseline-commit 1c45b05cc7b3f3acf79ff490d376b6b3dd399a85 --output NEW_EXTERNAL_METADATA_REPORT.json
python -B -m unittest discover -s tests -p 'test_*feature*.py' -v
```

The private input is Library `libfile_50f6eabf4ad8819199359ba4b32e66c4`, version 0,
116,972 bytes, SHA-256
`c2927f18cadaeed68529a10a06549ce4d349c5518044243f3e7634623d326e95`.
It was materialized with the current Library helper; ID/version xattrs were
applied and verified. The original archive and all metadata remain unchanged.
Do not read its Windows provenance paths as locally accessible files.

## Executed checks

All 20 existing feature tests are retained; the expanded suite passes 42 tests.
Regressions cover required-missing CLI failure, optional fallback across lines
and transitive imports, required and optional routes to the same module,
conditional/disabled paths, rethrows, unknown scopes, external APIs, ambiguous
resolution, malformed source, metadata tampering and source/metadata separation.

The actual handoff passes all seven Draft 2020-12 snapshot schemas, all 22
manifest-member hashes and joins for 556 source IDs and 97 feature entrypoints.
Its 42 literal imports classify as 20 required, 19 conditional, two disabled and
one optional, with zero identified required gaps. All six enabled AiExtended
dependencies resolve to pinned metadata source IDs/hashes. The missing
`bgrv_starting_states` hook retains the optional caught classification. The
satellite launcher source's absence retains unknown requirement and unknown
fatality: a launcher directive does not prove a main-loader dependency.
Fifteen external API import occurrences remain untested.

Detailed metadata reports stay in a private Library evidence packet. Only new
generic tooling, synthetic regressions and this minimal handoff are published
to the successor branch. The earlier donor-payload upload restriction remains
in force. No original source package or recovered donor code is published here.

No native game source, map, ownership, fixture, AI profile, registry, loader,
installed game or packaged edition is changed. No editor/game test, native
activation, merge, release qualification or main push occurred. Further feature
implementation requires scoped source recovery and exact-target runtime/API
evidence. The original full donor package is a separate input; this pass did
not open it or re-run its source composition outputs.

## Follow-up source-audit evidence

Private Library `libfile_a1b340f9667c8191a31a54e5e244fe0c`, version 0,
`DLVA-GR-Dependency-Evidence-20261031T023949Z.zip`, is 15,938 bytes with SHA-256
`fb2b2c1dcffc8e7111e1bc479b8fe52535f8a3c42f455a5ec0da182b3319d3fc`.
The consumer verified its archive hash, four member hashes, 81 source-ID/hash
joins to the original mechanics metadata and all six AI module mappings. The
upstream audit reports rehashing 88 original inputs; those originals were not
rehashable from this metadata-only packet in the consumer executor.

That source audit locates the absent satellite input in `GrimReality.txt:77`.
No satellite token or literal require is present in any of the 32 supplied
Squirrel files. This confirms the launcher source gap and narrows the supplied
corpus evidence; aliases, reflection, implicit engine loading, external code
and launcher missing-file behavior remain untested. Satellite runtime requirement
and fatality remain **unknown**, without an optional or fatal classification.

The starting-states hook remains separately optional/error-handled at
`bgrv_political_manager.nut:25993`, with an explicit optional comment at line
25990. All six AiExtended source mappings match the prior exact hashes. These
findings support the existing classifications and require no validator change.

`GR_Readme.txt:3` targets the Late SS6.4 campaign; lines 6–9 specify SS6.4
installation into `mods/SS6.3` and enabling both profiles. The folder/header
label alone is therefore insufficient evidence of a conflicting baseline.
This source context establishes no compatibility with the DLVA target or its
M2EX APIs. Runtime compatibility remains **untested**. The follow-up changes
only this handoff; the 42-test implementation remains at `adf4f26`.
