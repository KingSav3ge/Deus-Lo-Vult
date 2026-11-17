# Alpha 0.7 receiving preflight — isolated source review

This is Integration's one Alpha 0.7 item. It does not modify the existing source
checkout, fetch Git/LFS objects, create a source view, run project code, install,
launch, or authorize publication. It reads an exact existing Alpha 0.6 receiver
before the source verifier/cohorts allocate their temporary views. All combined
admission and native fields remain held even when the preflight passes.

## Exact base and provenance

- Origin: `https://github.com/KingSav3ge/Deus-Lo-Vult.git`.
- Published development ref: `refs/heads/codex/alpha06-source-sync-20261117`.
- Base: `104282c23f50d43f35bf9962264fcb2863e9383c`.
- Tree: `2cf638b429b7390dd2faadab6bb19cd1cb6bbaac`.
- Logical inputs: 1,271 / 178,720,721 bytes; binding
  `08cfb31f973bed2f12731fcccbd27bdbf36715f5524d8beab0ec09187bf5c1a3`.
- Selected native inputs: 414. Runtime provider routes: 40.

`BASE-CONTRACT.json` contains only original control metadata and Git/body pins,
not source/native/provider bodies. Its SHA-256 is embedded in the reader.
`make_contract.py` independently derives the same metadata from already-local,
exact published Git objects; it imports no project code. Re-derivation writes
only stdout. Compare the complete bytes before accepting any replacement.

Historical references are explicit:

| Commit | Tree | Blob rows |
| --- | --- | ---: |
| `f21dd08c6cd26425c4db1f2045b8294295611ea6` | `c8beeec52a0460f72e4936fc6be5c7717931750d` | 58 |
| `5f8056a797512476a7f3072f6a153f4356fb8b42` | `defbe22fb5a6b3ec57efe5a503e67054ce458f40` | 33 |
| `7a50fc21cf8b380b25a79ffa12e784ce2d4e4ad1` | `883075fcfd153a52954a289e1615e03aa20c51ac` | 3 |

The first set covers the reserved-key predecessor's 25 logical before-inputs,
frozen predecessor files and protected main. Overlaps are deduplicated only
when pins agree. The second is the unchanged public-owner proof's repository
inputs plus four predecessor references; after-rows use their exact *before*
Git witness. The third is the historical registry control's metadata, test and
importer. Twelve rows are historical LFS **pointer declarations** (six per old
proof); this is not historical LFS body readback. Current selected physical
bodies are independently hashed and unresolved pointers are refused.

## Review and early replay on an existing spacious receiver

Use the same sealed original files in an authorized external review directory.
No shared executor filesystem is assumed. Root must route them through an
already-authorized internal handoff if the reviewer cannot read this directory;
do not substitute a Git/Library upload, new checkout, or runtime transfer.

Run the small synthetic suite first:

```sh
python -I -S -B -m unittest discover -s REVIEW -p test_receiving_preflight.py -v
```

Then use the existing clean, hydrated exact-base receiver and an existing,
writable, disjoint scratch directory:

```sh
python -I -S -B REVIEW/receiving_preflight.py --root SOURCE --temp-root SCRATCH
```

Replace `REVIEW`, `SOURCE`, and `SCRATCH` with approved existing paths. This is
an offline cloud review recipe, not permission for Windows/MSI execution.
The reader emits JSON to stdout only. Exit 0 means the explicitly scoped base
preflight passed. Exit 2 means refusal; preserve the result and stop. Neither
exit creates a source view or grants combined/native/publication admission.

For the separate exact Alpha 0.7 review candidate, Root must first verify the
external `CANDIDATE-PREFLIGHT.json` hash in the sealed handoff. Use:

```sh
python -I -S -B REVIEW/receiving_preflight.py --root SOURCE --temp-root SCRATCH --candidate-contract CANDIDATE-PREFLIGHT.json --candidate-sha256 ROOT_VERIFIED_SHA256
```

This explicit context is outside the committed tree to avoid a self-referential
commit pin. The original fixed base mode is unchanged. The new mode requires
a direct single parent at exact Alpha 0.6, unchanged historical references,
native/provider bindings, origin, control membership and scratch policy. Only
the exact candidate head/tree, inventories and source pins may differ. An
absent, unpaired, unpinned or altered context refuses. Root's supplied hash is
an input verification requirement, not publication or execution permission.

The reader requires normal required index entries and exact clean HEAD/tree.
Use a trusted Python 3.10+ interpreter and standard library. The CLI requires
`-I -S -B` before importing non-builtin modules, excluding adjacent shadow
modules, environment import paths, site startup and bytecode writes. Review
the exact five-file tool closure first. This is not a hostile-filesystem lock.
It rejects assume-unchanged entries, dirty/staged/untracked source changes,
mixed root/profile mappings, path aliases, extra native paths, missing or wrong
historical objects, body drift and unresolved selected LFS pointers. Unselected
sparse historical paths may stay sparse; all required 1,271 inputs must exist.
Promisor configuration is deliberately unsupported so a read cannot silently
fetch a missing object. Git context overrides/traces are cleared, replacement
objects and fsmonitor are disabled per invocation, optional locks are disabled,
and each read-only Git subprocess has a 30-second limit. No config is changed.

## Capacity meaning and limits

The reviewed planning policy uses twelve logical-view allocations, a 64 KiB
minimum allocation unit, directory allocations, and 256 MiB plus 4,096 inodes
of reserve. For the exact input map at 4 KiB observed blocks this requires
**3,386,638,336 free scratch bytes and 22,144 free inodes**. This intentionally
conservative scheduling budget accounts for the existing nested source-test
views; it is not a measured universal peak, an automatic reservation, or a
replacement for full test results. Changed test drivers/input sets require
re-review of that estimate. It changes no physical-runtime storage floor.

Source and scratch devices/capacities are reported separately. Free space on
the same device is never added twice. Scratch read-only flags and process
access checks must pass; no write probe is performed. A read-only source mount
is acceptable because the preflight writes nothing there. Capacity or access
can change later and must be rechecked at use. A filesystem without observable
inode/capacity data refuses. Windows/NTFS qualification is not established by
these POSIX fixture tests. No alternative mount, remount, cleanup or privileged
access is requested.

After independent preflight acceptance, the previously authorized **cloud**
full source validation can run on that same existing receiver, serially, with
all three temporary-directory environment variables bound to the accepted
scratch directory (and no capacity double counting):

```sh
TMPDIR=SCRATCH TEMP=SCRATCH TMP=SCRATCH PYTHONDONTWRITEBYTECODE=1 GIT_NO_LAZY_FETCH=1 GIT_OPTIONAL_LOCKS=0 python -B SOURCE/tools/verify_current.py --root SOURCE
TMPDIR=SCRATCH TEMP=SCRATCH TMP=SCRATCH PYTHONDONTWRITEBYTECODE=1 GIT_NO_LAZY_FETCH=1 GIT_OPTIONAL_LOCKS=0 python -B SOURCE/tools/run_current_source_tests.py --root SOURCE
```

The exact Alpha 0.6 full baseline previously passed 274/274 with no skips in
Systems. This preflight does not rerun those tests or certify Alpha 0.7. The
legacy faction suite remains a separate before/after control with its actual
pre-existing result; never repin it or relabel it as current green.

## Combined admission gate

1. Receive one exact receipt from each of Map, Factions, Campaigns, Assets and
   Systems. Require the same base/tree, declared outcome and complete touched
   path list. Mark summary-only custody honestly until its minimum original
   code/metadata receipt is independently verified; no donor/runtime data is
   needed for these evidence-only findings.
2. Check exact file hashes and reproducibility for any proposed source change;
   keep original artifacts unchanged. Build an explicit overlap/consumer matrix.
   Disjoint paths alone do not prove semantic compatibility.
3. Keep evidence-only findings as evidence. Map's neighboring host candidates
   are not an engine attribution; Assets' sound candidate is not an effective
   provider; England's unbound Young King is not a replacement actor. Reconcile
   Campaigns' month-anchor July 14 versus Systems' quarter-boundary evidence
   without implementing either date/cadence interpretation.
4. Prepare exactly one isolated combined source review only after all five
   receipts. Pin every changed source/control file, inventories, forward/inverse
   and rollback. Preserve old historical proofs/guards and all current native
   bytes unless an explicitly reviewed component actually changes them.
5. On the complete candidate, run the proper verifier/cohorts, proof controls,
   hydration and exact source readback in the spacious receiver. Report native
   and source results separately, with zero invented skips or green statuses.
6. Root reviews the exact combined evidence and authorizes any source-only
   sync. No independent push/upload, main change, Steam/MSI access, install,
   launch, save/cache change, or Alpha 0.8 task follows from this package.

Rollback is the exact inverse of the 22-path review patch to its recorded
parent, tested through a private disposable index. Never reset an authoring
receiver with unknown changes. Existing authoring and earlier refs remain
Alpha 0.6 until the reviewed delta is selected. The Alpha 0.7 commit is an
isolated Git review object only; no deployment follows.
