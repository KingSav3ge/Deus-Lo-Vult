# Faction Registry and Personalities — coordinated research scope

The delivered branch reports a user assignment combining Registry and Personality
responsibility. That live assignment has not been independently read by this
coordinator hub. This document therefore records the delivered scope as a
**coordination proposal**, not a new owner registration or authority to overwrite
another chat's work. The original assertion remains in its branch/Git history.
The three existing Map, Personalities and Faction Registry registrations in
`config/project-workstreams.json` are preserved; no combined thread is invented.

Registry and Personalities can share an evidence queue while retaining separate
research, mapping, profile and native-runtime contracts. `main` remains the
combined integration branch. No owner branch/chat is deleted or synchronized
automatically. No live chat read, message, dispatch or wake-up occurred here.

## Baseline and accepted evidence

This edition 2026.10.30.3 candidate starts from published main
`72bd500173a0ba7ca828a62d027c1e27ee9acbf6` (2026.10.30.2). It accepts
lifecycle audit `e16ed496a463e29e4d52300af93864e04ae24d8a` and research
`777d7b329a28422d88441251d47478ea250bd281`; these are inputs to this locally
integrated candidate. This does not assert that their GitHub PRs are closed or
already in remote main. Their historical readmes and receipts retain the status
and inputs observed when written. Current qualification and publication are
separate coordinator records.

Read `CURRENT-BUILD.json`, `repository-manifest.json`,
`config/dlva-coordination.json`, [coordinator instructions](COORDINATOR.md),
[current work orders](work-orders/2026.10.30.3.md),
[registry instructions](../historical-registry/README.md) and
[AI instructions](../Ascendance_AI/README.md). Verify actual current `main` before
new delivery; do not reset or auto-switch a checkout with existing work.

The lifecycle audit inventories 93 actors, 65 provisional starting leaders,
zero explicit heirs and 27 fully empty non-rebel actors. The 46
canonical-to-overlay `spawned_on_event` removals are existing differences, not
edits in this delivery or a proven crash explanation. The editor fixture has no
starting characters. Absence of relationship records within this parser's scope
does not establish absence of engine succession or scripts elsewhere.

Research triage covers thirteen actors with fifteen correspondence rows; Armenia
and Kiev retain multiple linked records. Eight empty slots have no registry
correspondence; five have provisional-present January-1180 references. A further
packet contains five field-scoped Kyiv/Armenia claims and five local `DIR` sources.
Kyiv's contradictory ruler chronology remains explicit. The Armenian narrative's
perspective/composite translation and unavailable independent dated accounts
limit its claims. Neither packet certifies a summer-1180 ruler or owner link.

Canonical registry 0.3.0 remains at 366 records, 42 phases, 110 S-numbered sources
and 33 formation designs. `DIR` receipts do not silently extend that catalogue.
The 109 profiles, 8,556 directed preferences, 547 editor assignments, native tree
and default runtime overlay are unchanged. Active audit/matrix outputs are
regenerated for combined input fingerprints; original owner evidence is retained.

## Joint research contract

Maintain stable historical IDs, field-level review, citations, date precision,
unknowns, relationships and explicit political/community/institutional meanings.
Keep actor-to-record and actor-to-profile joins separate. A record-level citation
is not automatically evidence for an engine correspondence. Legacy temperament
is unverified, and current numeric profile values are design choices.

Preserve the matrix's source fingerprints, workbook/CSV agreement and prior V8
and owner exports. Workbook edits do not import gameplay. Ruler effects, dated
personality alternatives, engine lifecycle state and enduring institutions are
separate design questions; implementation needs actual supported mechanisms.
Formation designs do not authorize automatic emergence, annexation or dissolution.

The bounded paths and acceptance criteria are in the current work orders. Keep
native slots, ownership, labels, profiles, maps and default overlay read-only
while researching these questions. Any proposed native test remains one isolated,
reversible coordinator-reviewed experiment; the present evidence adds no new
native hypothesis or default declaration.

## Receiving queue and acceptance

1. Use the accepted actor audit rather than reimplementing it. Review the eight
   unlinked slots: apachean, barons_alliance, berbers, chichimeca, cumans, hedjaz,
   miskito and utes. Technical names do not supply a local historical government.
2. Review the dated scope of armenia, kiev, kwarezm, makuria and vladimir without
   dropping existing correspondences or inventing exact dates. January research
   presence is not summer ownership. `timurids` is the Georgia slot;
   `dlva_timurid_empire` and `dlva_russia_formed` are separate later actors.
3. Resolve Kyiv's conflicting chronology and obtain independent Armenian dated
   evidence before proposing a link/ruler/personality revision. Preserve failed
   source retrievals and distinguish narrator language from measured temperament.
4. Continue other local communities/institutions and worldwide field reviews
   only within a stated dated scope; do not substitute broad labels for rulers.

Run `python -B tools/verify_research_packets.py` for research evidence consistency.
To replay the retained lifecycle report from a canonical source export, supply
a separate local checkout of its collection inputs:

```sh
python -B tools/verify_ai_lifecycle.py --root . --evidence-input-root "$lifecycle_input_root"
```

Use the absolute checkout path for `lifecycle_input_root`. For the retained
report collected at `4421d89c3c29a495193f2910cc1936e629044516`, that revision
contains the recorded inputs. The verifier compares their exact fingerprints,
parser files, typed observations and CSV. The result applies to the retained
lifecycle report. The selected authoring roster requires its own lifecycle evidence.
Use `python -B Ascendance_AI/validate.py` for the existing profile behavior checks.
The packaged matrix directory contains legacy editor evidence and partially
standardized CSVs. It fails the matrix verifier against selected authoring source.
To verify the coherent retained editor matrix, use the exact matrix directory
and source inputs together from commit `4bec3f6067672ae7ffea5726f511f9b13e4def4e`:

```sh
python -B tools/verify_current_matrix.py --historical-root "$historical_matrix_root"
```

The historical result verifies the pinned input receipt, source joins and
workbook for that editor cohort. Run the separate preflight for the selected
Imperial source or its canonical export:

```sh
python -B tools/verify_selected_matrix_inputs.py --root .
```

It verifies actor identities, scene and database labels, the profiles assigned
through declared legacy slots, and the settled runtime crosswalk rows. Scene
holdings use the selected source. Blank owners on settled crosswalk rows map
to the reserved Independent Sovereignties actor. The report covers source joins
and does not verify a workbook or establish historical authority.

To export a selected Imperial matrix, supply a fresh destination outside the
source tree. This command works from the checkout or its canonical source export.

```sh
python -B tools/export_selected_matrix.py --root . --output-new "$new_matrix_directory"
```

The exporter checks selected inputs and the scoped registry associations before
writing. It compares all ten CSVs with the workbook and the source-derived
rows before publishing files to the new directory. The completion receipt is
published atomically after verifying the output files by hash. Interrupted
output may retain files without a receipt and requires a new destination for a
retry. Publication requires directory-relative, no-replace filesystem operations
and hard links, as available on the Linux authoring environment. The receipt
records input and output hashes and a semantic hash of the ordered tables.
The workbook may contain different container timestamps in separate runs. The packaged matrix and the
historical replay retain their earlier source contracts.

To verify an existing selected export against the same selected source, supply
its separate output directory:

```sh
python -B tools/verify_selected_matrix_export.py --root . --output "$matrix_directory"
```

Verification requires the completion receipt and checks the exact output names
and hashes. It checks the actual worksheet rows and cell coordinates before
comparing values within the source-derived bounds. The verifier works on the
captured bytes in memory and requires directory-relative reads, as available on
the Linux authoring environment.

A future canonical registry change requires a separately built/validated release,
reviewed import and regenerated dependent exports; no such promotion occurs here.

Record exact baseline, changed paths, actual checks and remaining questions in a
versioned Git handoff. Use an authorized Forge work item only if its real tools
are available, preserving revisions and evidence; an unavailable plugin does not
block repository evidence work. The coordinator qualifies combined editions.
Linux checks cannot establish editor loading, campaign start, battle, end-turn or
save/reload. Native testing still requires the actual Windows target and its
recorded source/executable/cache identities.
