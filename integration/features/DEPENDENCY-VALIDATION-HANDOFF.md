# Dependency validation successor

This bounded repair starts at feature-owner commit
`1c45b05cc7b3f3acf79ff490d376b6b3dd399a85` on
`dlva/features/overnight-20261030`, based on combined main
`61422607177de62a4ea4b076778196146d21be43` (edition 2026.10.30.3).
The dedicated successor is `dlva/features/dependency-validation-20261031`.
The original feature branch, PR 12 and private donor-source review remain owned
by their existing workstream. Integration belongs to the coordinator.

Independent integration QA held the earlier `adf4f26` implementation and
documentation head `d85f7a3` after finding false-success source probes. The
statement-context correctness repair below supersedes those implementations;
their earlier passing tests alone do not qualify promotion.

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
not re-run its source composition outputs. The initial metadata repair did not
open the package; the later correctness pass below inspects only its GR bundle.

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
only this handoff; its implementation baseline was the 42-test `adf4f26`.

## Statement-context correctness repair

Coordinator probes demonstrated that `while (false) {} require("gap");`
incorrectly inherited the loop's unknown context and exited 0, while
`::require("gap");` disappeared from inventory, including in required transitive
modules. The structural walker now determines each compound statement's extent
before annotating its expressions and bodies. Loop, switch, class, function and
handler contexts end with their own statements. Root-qualified loader calls
retain `call_form=root_qualified`; object member methods remain distinct.
Unbraced try/catch, dynamic module names, uncertain loop/function execution and
optional fallbacks retain explicit evidence and their existing gates. This is
still a bounded lexical walker, not a complete Squirrel compiler or an execution
proof. [Upstream statement grammar](https://raw.githubusercontent.com/albertodemichelis/squirrel/master/doc/source/reference/language/statements.rst)
is the structural reference, not an M2EX API qualification.

The expanded suite passes **54 tests**, retaining every previous test unchanged.
Twelve new tests include 49 adversarial CLI cases across adjacent compound
statements, nested blocks, root qualification, required transitive modules and
optional/conditional/disabled/unknown contexts. Both exact coordinator repros
now produce an identified required gap and exit 1; malformed input exits 2.
Additional regressions retain dynamic-call review and exclude function
declarations named `require` from the call inventory.
All six exact coordinator failures and four formatting/object-method controls
from [the independent QA handoff](https://github.com/KingSav3ge/Deus-Lo-Vult/pull/14#issuecomment-6538153251)
are retained as regressions. The coordinator's unchanged standalone reproducer
also passes all ten cases and exits 0 against this successor.

For real-source coverage, the current private source-review package was
materialized at Library `libfile_d12bb725b33c8191af73438bcf89ba5b`, version 1,
2,433,481 bytes, SHA-256
`5c69a3931e8734941a36c4d65926b0d547ab8cea8d586e9858e491f936bf2045`.
Only its inert GR source bundle was decoded for static analysis: 32 scripts,
3,445,710 source bytes, bundle SHA-256
`803ac57a12fbd20d00187d59a9ab80b81715500689c02d55ef597edb6f1115de`.
All 42 original literal import names, byte hashes and line numbers agree exactly
with the independently indexed mechanics metadata. The original-bundle CLI
exits 0 with one missing optional starting-states hook and nine reachable
external API imports marked untested. Its 23 potential source candidates include
named-flag paths; this source mode does not evaluate those flags. The separate
metadata mode retains its explicit snapshot flag assertions and 21-source
lexical reachability claim. Neither result certifies activation or compatibility.

Sixty-four adversarial in-memory source mutations append the root-call and
post-loop repros independently to every one of the 32 actual scripts; every
injected gap is inventoried as required. Four whole-bundle CLI probes inject
those gaps into the actual main and a required transitive module; all exit 1.
Original source hashes remain unchanged. Synthetic donor copies are disposable,
and detailed reports stay private. No donor code is executed or published.

The metadata-only CLI still retains 20 required, 19 conditional, two disabled
and one optional import, with zero identified required gaps. Satellite runtime
requirement/fatality remains unknown and all M2EX API compatibility remains
untested. Integration QA must recheck the pinned successor before promotion;
this work does not merge or activate it.

## Expression and closure successor from cb45f9f

Coordinator re-QA closed the loop/root findings at `cb45f9f` but identified
multiline RHS, lambda and unbraced-handler scope failures. This successor retains
all 54 preceding tests unchanged and passes 70 tests. The exact 21 synthetic
fixtures from [the coordinator expression handoff](https://github.com/KingSav3ge/Deus-Lo-Vult/pull/14#issuecomment-6538431206)
are stored in `tests/fixtures/gr-expression-coordinator.json`; both unchanged
coordinator standalone reproducers pass (ten earlier cases and 21 expression
cases). The four additional owner-audit groups have direct regressions.

An unfinished operator RHS now keeps its enclosing context across a newline.
Lambda and anonymous-function bodies have explicit extents, including unbraced
bodies and bodies within argument lists. Bound-environment and default-parameter
expressions retain their enclosing creation-time context; function bodies retain
unknown invocation. Grouping parentheses around only a bare/root-qualified loader
callee preserve discovery without resolving aliases or member methods. A complete
postfix increment/decrement does not absorb the next independent statement.

The source walk remains bounded. It does not resolve local aliases/shadowing,
member targets, higher-order invocation, generated code or complete Squirrel
grammar. Concatenated and computed module names remain dynamic review cases;
parenthesized module arguments are not constant-folded. Short-circuit/ternary
execution, unmodelled nested scopes and class/table behavior retain uncertainty.
This source syntax work does not establish the target engine's dialect or APIs.
The pinned [upstream compiler reference](https://github.com/albertodemichelis/squirrel/blob/f9267f2f2a9afa1face89d8ea078c686331e30d1/squirrel/sqcompiler.cpp)
supports the structural interpretation; no Squirrel code was executed here.

Both report modes now emit `analysis_limits` and
`dependency_closure_verified=false`. An empty alias/member inventory therefore
does not certify absence of dependencies. A successful CLI exit continues to
cover only identified required literal source imports. Required missing or
ambiguous imports fail with a report; optional and uncertain cases preserve
their evidence. External API compatibility remains untested and satellite
runtime requirement/fatality remains unknown.

Detailed source-specific evidence remains in private Library artifacts. This
Git delivery contains authored tooling, synthetic fixtures/tests and the bounded
handoff. Independent coordinator re-QA of the exact successor remains required;
no native activation, merge or combined release is performed.
