# Alpha 0.8 exact receiving handoff, version 1

Base `72db2b1d42fb2113d8364f89bd89389d7325e8aa`, tree
`4a6d801637bd3961323cbef44b5e2d145d9fe51c`, private origin development ref
`codex/alpha07-source-sync-20261117`. This is one source review task, not a
deployment, source admission, permission change or next-cycle authorization.

## Tool and configuration provenance before verification

Use the existing authorized toolchain. Record actual Git/Git LFS versions,
resolved executable identities and hashes; distinguish package/database evidence
from a signed upstream build attestation. Do not silently install/upgrade tools.
Inspect only allowlisted LFS filter, hooksPath and storage keys with normal
`git config --show-origin --show-scope`; do not dump credentials or all config.
Normal source status and body verification keep the real LFS filters enabled.

Official upstream documentation explains local filter setup and repository hook
installation, including hooksPath redirection:

- https://github.com/git-lfs/git-lfs/blob/v3.6.1/docs/man/git-lfs-install.adoc
- https://github.com/git-lfs/git-lfs/blob/v3.6.1/docs/man/git-lfs-config.adoc

Git LFS reads the supported Git configuration scopes and `.lfsconfig`; therefore
a version string alone does not establish the effective implementation/config.
Use actual scoped origins and effective storage paths, without exporting auth
values. This runbook adds no new toolchain upgrade/signature requirement.

`PROVENANCE.json` records the observed executor tools. Git LFS belongs to the
installed Debian package and its binary matches that package database's MD5
record; its SHA256 is also recorded. The image omits package documentation/man
files, so `dpkg --verify` was not mislabeled as whole-package clean. This is
package provenance, not independent signed-binary or reproducible-build proof.
The Git executable has no dpkg owner here and remains an identified existing
executor tool. Future receivers must report their actual provenance, not copy
these measurements as their own.

## Disposable metadata isolation and the stock-hook effect

Before any candidate verification, establish the receiver's actual Git directory
and common directory, effective hooks path, LFS storage/media/temp paths and
which configuration scopes apply. A linked worktree sharing another checkout's
common Git directory is not an isolated metadata receiver. Use an already
authorized disposable receiver/metadata context; do not make another full source
or game copy merely to satisfy this note. Record any approved read-only object
alternate separately; it is not permission to share writable hooks or LFS state.

Every writable Git/LFS metadata location must belong to the approved job. Check
actual canonical paths and aliases; do not infer isolation from a friendly folder
name or silently redirect unknown hooks. Shared/source configuration and hooks
must remain unchanged. Missing isolation/provenance evidence is an unresolved
receiving condition, not an old source-verifier failure and not permission to
disable ordinary filters or fabricate clean status.

`ISOLATION-PROBE.json` is an actual **tiny synthetic** local experiment, not a
candidate run. With local stock filter directives and independently isolated
global/system configuration, normal `git add` invoked the stock LFS filter and
created `post-checkout`, `post-commit`, `post-merge` and `pre-push`. The four
bodies exactly matched this executor's existing standard source-repo hooks.
Explicit `git lfs install --local` afterward changed no existing hook body.
Git/common metadata and LFS storage stayed under the synthetic job; the isolated
global sentinel and existing source repo config/hooks remained unchanged. The
synthetic committed source had genuinely empty normal Git status.

This independently reproduces why standard LFS may add hooks in disposable
metadata during source validation. Record those precise expected metadata
changes separately. Do not classify a source commit as changed solely because
its disposable `.git/hooks` gained the witnessed standard files. Conversely,
unknown hook bodies, changed shared hooks/config, or escaping storage must not
be waived as "just LFS". Never run `git lfs install --force`, overwrite unknown
hooks, suppress status, or use assume-unchanged/skip flags as a repair.

## Reuse the existing preflight

The Alpha07 preflight implementation and its fixed contracts remain byte-exact.
Reuse its already-reviewed Alpha07 base context to check this exact base before
candidate verification: historical `f21dd08c...`/`5f8056a...` commits and referenced
blobs, Source70 registry controls, physical selected-body hydration, real index
and status, and disjoint scratch capacity/inodes. The exact Alpha07 base has
1,283 logical inputs / 178,836,142 bytes / binding
`b4be279b404eca527c036b2d8522b4d1c1e2e9400bc4a3064684363933fe06a6`,
414 selected native files and 40 provider routes.

Do not feed a new Alpha08 commit into the frozen direct-parent Alpha07 context
or repin an old proof until it passes. That guard correctly belongs to its named
tuple. After the exact-base preflight, this handoff authenticates the new
candidate's direct parent/tree, allowlist and source expectations; the unchanged
normal source verifier/cohorts then validate the candidate itself. Apply the
existing scratch planning policy to the actual candidate input map and recheck
available bytes/inodes; do not lower the old floor or sum same-device capacity.
Bind TMPDIR, TEMP and TMP to the accepted existing scratch directory. All old
native/runtime floors and same-build native QA requirements remain separate.

## Minimal deterministic transport

Keep exactly three byte payloads: the tested Git unified patch as one XZ stream,
the raw Git commit body, and one small external JSON handoff context. The
context contains the exact path allowlist, direct parent/base tree, head/tree,
all three body pins and canonical source expectations. It does not copy source
bodies, archived lane bundles, historical manifests or a full Git checkout.
Its Root-reviewed byte length/SHA is supplied separately, avoiding a self-pin.

`handoff_v1.make_context()` produces deterministic XZ/SHA256/preset9-extreme
transport on the measured producer toolchain. Receivers consume the exact
stream; they do not need to regenerate compressor-identical bytes. The reader
rejects extra/concatenated/truncated streams, unknown paths, case aliases,
unified-header path substitution, wrong raw commit/tree/parent or bad pins. This
version handles ordinary add/modify code/metadata patches; binary, rename, copy,
mode-changing or deleting patches are outside its stated transport form.
It checks header/path scope, not Git hunk application semantics or licensing.
Normal Git apply/tree/inverse verification and source review remain mandatory.

Example after Root has supplied the exact context pin:

```sh
python -I -S -B REVIEW/handoff_v1.py --context HANDOFF.json --context-bytes ROOT_REVIEWED_BYTES --context-sha256 ROOT_REVIEWED_SHA256 --stream PATCH.xz --commit COMMIT.txt
```

Exit0 / `MATCH_EXACT_TRANSPORT_NOT_SOURCE_ADMISSION` means only those exact
transport bytes and declarations match. The tool writes nothing, applies no
patch, runs no Git or project code, and grants no publication/native authority.
Unpinned descriptors are not trusted merely because they contain their own hash.
Use the trusted interpreter/stdlib and exact reviewed tool; CLI requires `-I -S
-B`. No claim of a hostile-filesystem lock or full NTFS qualification is made.

## Combined source review and rollback

Receive the exact original five lane handoffs, verify all aggregate/member pins,
inspect their namespaced code and replay bounded tests. Do not recreate their
implementation from summaries. Hold conceptual Jerusalem/calendar substitutions,
junior-Henry actor/family bindings, real prebattle attribution and actual port
mode exactly as their reviewed contracts require. No new donor/native body
transfer or current runtime adoption follows from a preview.

After all five are delivered, compose one isolated candidate on the exact base,
update only the necessary current review/index/inventory/test wiring, and prove
native/provider preservation unless a component has separately explicit review.
Verify forward tree, raw Git commit identity, exact inverse to the base, physical
source inputs and normal unsuppressed clean status. Preserve all older refs and
partials. Run full source gates on the already-authorized spacious receiver and
record actual results and any normal disposable-metadata changes. No opaque
whole-`.git` equality assertion may replace this separation.

Root approves the exact combined evidence before any source-only publication or
three-location sync. No independent push/upload, main/tag/PR/release operation,
MSI, Steam, game install/launch/copy, saves/cache change or later batch is released.
Before adoption, rollback is non-selection of this isolated review. Any later
source receiver rollback uses the exact tested inverse only on known-clean owned
paths, preserving unknown work; no game restoration is part of this task.
