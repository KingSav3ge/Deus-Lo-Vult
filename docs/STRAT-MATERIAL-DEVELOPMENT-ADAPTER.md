# Opt-in strategy-model development adapter

This source-only tool checks nine exact CAS assets and can apply the separately
reviewed development adapters. It distributes no donor models or external parser
code. It does not activate an adapter during ordinary runtime preparation.

Eight models redirect invalid material references to their sole legal slot 0.
Andronicus additionally corrects a mesh-chunk byte length from 42,523 to 42,199;
the three complete mesh records and following chunk chain establish that boundary.
The plan pins original/output SHA256, lengths, uint32 offsets and unchanged
single-material chunks. It is not a general CAS converter.

Run with Python 3.10 or later. The default operation is read-only:

```text
python tools/apply_strat_material_overlay.py --root <built-mod-root>
```

`KNOWN_ORIGINALS` means the exact original assets need the optional adapter.
`MIXED_KNOWN_STATE` means some exact candidates are already present.
`ALREADY_APPLIED` means every asset matches its reviewed candidate. None of these
statuses certifies campaign playability or correct artwork.

For an intentional development installation, close the game/editor, coordinate a
single writer, and supply a new external backup directory whose parent exists:

```text
python tools/apply_strat_material_overlay.py --root <built-mod-root> --apply --backup-dir <new-external-backup-directory>
```

The tool checks all nine inputs before any target change, refuses unknown bytes,
links/reparse points and hard-linked assets, and backs up all actual preimages.
Backups cannot overlap or contain the mod root. Existing backup content is never
overwritten. Exact candidates are recognized without another patch; an already
complete target creates no new backup. A known mixed state patches only the
remaining originals and preserves the actual mixed preimages.

Each replacement is staged exclusively in the same asset directory and replaced
atomically after identity/hash checks, including a check after journaling. These
are optimistic checks: the small final read-to-replace interval remains, so the
single-writer prerequisite is required. They do not provide a lock against a
concurrent or hostile writer. The nine-file operation is not one filesystem
transaction. Ordinary failures roll back only files still containing
the tool's exact output. Concurrent unknown bytes are preserved and reported as
`PARTIAL_FAILURE_HOLD`. Abrupt process/power loss requires inspecting the retained
`PREPARED.json`, `JOURNAL.ndjson` and `preimages/`; do not assume rollback completed.
Re-run the default check before deciding how to resume or recover.

The plan identifies the adapter's source baseline, rather than asserting the
identity of an arbitrary selected installation. Results record the actual input
readset and tool/plan hashes. The CLI has no alternate-plan option; changing its
pinned plan requires a reviewed source revision.

Run synthetic regression tests without donor assets:

```text
python -B -m unittest discover -s tests -p test_strat_material_overlay.py -v
```

Native probing must establish whether the demonstrated material/chunk errors
clear and record any next failure. Weapon/body atlas appearance, alpha/shader
behavior, campaign control, movement, end-turn, save/reload and battle tests are
separate gates. A legal material index is a development compatibility choice;
it does not reconstruct the original artist's intent.
