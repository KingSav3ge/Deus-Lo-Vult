# Campaign acceptance correction — batch 005

The coordinator's [verified fixture comment](https://github.com/KingSav3ge/Deus-Lo-Vult/pull/9#issuecomment-6538290241)
reports thirteen malformed cases accepted at receipt58f9967 / implementationa094954.
This correction starts from delivery2f73e491fba9096d13d7dae6c51e822118d58f4f and
preserves every research assertion, citation, event, scenario and historical receipt.
The earlier51 passing tests did not cover these acceptance failures.

`acceptance-fixtures-005.json` preserves all thirteen precise mutations, paths,
expected results, comment URL and original tested baseline. They target1280,
including the raw duplicate readiness key and unquoted NaN values. Each executes
on a fresh disposable current-input copy. All reject as ValueError during API
validation/build, return nonzero CLI status, and leave no completed output.
The coordinator's original predecessor observations remain reported evidence;
the owner has not relabelled them as newly executed predecessor tests.

The owner also ran28 representative probes against unchanged2f73e4 tooling before
editing:25 negative cases failed because rejection was absent; three positive
controls passed. The corrected suite has96 tests:51 prior cases,28 representative
cases,13 exact coordinator cases and four additional parser/postflight guards.

The fix validates JSON before truthiness or joins. Duplicate keys, NaN/Infinity,
overflowing floating-point tokens, malformed containers and non-string research
fields reject. Booleans cannot be replaced by0,1,null or strings; boolean schema
versions cannot impersonate integers. IDs use a portable restricted syntax and
scenario identity must match the accepted year. Every selected start is parsed
and checked against its year even when no events or research refer to it. Current
actual starts remain null; a valid hypothetical date exists only in disposable
positive controls and changes no source selection.

Calendar auditing now reads active directives rather than searching for one good
line among contradictory lines. Each source must have exactly one start, end and
timescale directive with the audited values; duplicates reject, comments stay inert.
This establishes source-contract consistency only, not verified M2EX scheduling.

Builder defense is independent of the validator: canonical IDs/count, direct child
containment, isolated output outside the input tree, and exact physical bundle/hash
inventory are checked before atomic promotion. The reported count comes from the
verified output inventory. A fault-injected missing bundle is rejected; no eight
bundles can be reported as nine. JSON emission also disallows nonfinite values.

Two independent builds reproduce. Each has exactly nine canonical folders, nine
scenario-input files, nine output hashes and bundle_count9. All starting states,
exact dates, native readiness and runtime observations retain their prior blocking
semantics. Native fixture, default overlay, map/crosswalk, registry and AI are
unchanged. No editor/game execution, merge, activation or deployment occurred.
The exact tested implementation and source/input hashes are recorded in the
separate batch-005-validation.json receipt for independent successor QA.
