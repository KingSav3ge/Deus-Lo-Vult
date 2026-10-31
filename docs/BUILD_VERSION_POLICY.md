# DLVA combined build and qualification policy

The combined project identifier is **DLVA Source Edition `YYYY.MM.DD.N`**, beginning with **2026.10.30.1**. The date is the publication date in the coordinator user's timezone (America/Halifax), and `N` starts at 1 and increases for each subsequent combined primary-branch publication on that date. A new date starts at 1. Never reuse an identifier for different published source.

Every combined publication to authoritative `main` advances the edition, including guide-only, coordination-only and QA-only publications. Owner task-branch commits do not themselves advance the combined edition. Registry, map, personality and other component versions remain independent; neither their numbers nor another project's version sequence defines a DLVA edition.

## Required identity

The current `CURRENT-BUILD.json` and machine-readable [coordination record](../config/dlva-coordination.json) identify the combined edition, qualification, implementation baseline, exact accepted owner commits and native manifests. The original `source_commit`, source branch and source-archive hashes retain their historical map-provenance meanings. They are not silently replaced with a combined publication SHA.

The resulting published Git commit, exact archive SHA-256, archive bytes, member hashes and current download must be recorded and remotely read back. Keep final archive identities in the external download receipt or publication record; do not embed a final archive hash or a final commit SHA in the payload that determines that identity. Historical receipts keep their original branch names, test source and hashes.

## Qualification tiers

- `source_editor_checkpoint`: the exact integrated source, dependency/contracts, applicable portable tests, archive integrity and clean-extraction checks have passed. Record remaining asset and platform limits. This label does not claim Windows GUI success or playable campaign behaviour.
- A runnable or 1.0 claim additionally requires native evidence for campaign start, battle, end-turn and save/reload on the exact selected executable, installed data/overlay, campaign and cache. Record launch configuration, selected faction and logs. Source counts, faction selection, an old compiled cache or Linux validators cannot substitute for these gates.

A candidate is not published merely because its edition is assigned. Record preparation, test execution, qualification and remote publication separately. Failed, skipped, unavailable and unrun checks remain distinct; imported reports remain historical observations.

## Publication sequence

1. Pin the combined baseline and reviewed owner SHAs, reconcile overlaps, and record exact selected scope. Do not import moving branch tips during qualification.
2. Run applicable owner and cross-workstream checks on hydrated source. Preserve stable identities, explicit map successor receipts and the distinction between the editor fixture and runtime overlay.
3. Prepare the replacement package in an isolated candidate directory. Keep logs and personal configuration outside the packaged tree. The repository packager refreshes inventory and writes the configured ZIP; do not overwrite the usable current package before replacement qualification.
4. Verify the archive, member hashes and CRC; extract to a clean temporary directory and independently run the extracted-build checks. Record actual outcomes and native limits.
5. Publish only the exact qualified source using a normal fast-forward. Recheck remote tips, resulting commit, active instructions, manifests, current download and archive checksum. A new owner push requires review and appropriately repeated checks before selection.
6. Retain one current generated distributable after its replacement passes and is published. Preserve original supplied archives, valid historical evidence, Git history, user saves, personal settings and reversible backups. Do not delete owner branches or unpublished work.

See [COORDINATOR.md](COORDINATOR.md) for owner delivery and monitoring duties. The coordinator owns combined publication; a watcher report, saved PID, work order or green historical report cannot merge source, reload the game or certify new native behaviour.

## User source-delivery override — 2026-10-31

Ian withdrew compressed delivery: **“Scratch the zip.”** From Source Edition2026.10.31.5 onward, the single authoritative delivery is the hydrated Git source checkout. Do not create a replacementZIP/archive or repeat compressed/uncompressed deliveries. Already completed archives and receipts remain historical and recoverable. Current verification uses the source inventory, actual Git/LFS byte bindings and appropriate source tests; archive/extraction checks are not required for a nonexistent new archive. The old package_current command now accepts inventory-only maintenance and rejects archive creation before writing anything. Main edition increments and preservation/provenance requirements remain.
