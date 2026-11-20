# England selector receiver preflight

Source-only Integration proposal from Alpha 1.4
`49ab5592fd28680e5391c82275154d2b5c074fe4`, tree
`441414e451b66f2dcba57894aff4399f6db7893c`. The only experiment in scope is
[the two-table England selector preview](../cycle3-england-selector-v1/README.md).
This command only reads. Its output always records `execution_authorized: false`
and `native: NOT_RUN`. It has no launcher, installer, inverse writer or
permission changes.

## Inputs for the isolated receiver

Use Windows CPython 3.12 or later with already staged inputs. The plan and its
expected SHA-256 come from the coordinator. Paths are literal fixed-volume
Windows paths. The approved manifest identifies the actual protected game
and save roots, the isolated game and mod, and the expected write routes.
Selecting these paths is part of the independent receiver review.

The plan JSON has exactly these fields:

- `schema` is `dlva-cycle5-selector-receiver/1`. `base` gives the full
  `commit` and `tree` printed above.
- `roots` maps the eight names `game`, `mod`, `cache`, `saves`, `staged`,
  `backup`, `protected_game`, and `protected_saves` to existing directories.
  The mod is directly under the test game's `mods` directory. The intended
  cache and save directories both lie under the test mod and are disjoint.
  The staged and backup roots are separate from each other and from the test
  and protected roots. The protected roots are inspected as directories only.
- `launch_files` is a list of `{"path": "...", "bytes": 1, "sha256": "..."}`
  rows. Supply the approved exact game-root `M2EX.exe`, mod-root `dlva.cfg`,
  and the DLLs in the independently reviewed launch file list. The cfg pin
  applies to the existing M2EX `@mods/<test-mod>/dlva.cfg` route. The check
  pins the declared files. Loaded DLL closure and the effective cfg/write
  behavior require separate evidence.

Under each of `mod`, `staged` and `backup`, the two relative paths are
`data/text/campaign_descriptions.txt` and
`data/text/english/campaign_descriptions.txt`. The verifier reads both
control and backup default streams at **170,626 bytes** /
`fe5b3075b65378f7fde376e917390f9b09e30a1548a315743bf8d0046d166719`.
It reads both staged streams at **170,600 bytes** /
`05449f384b250d734ecf6aeb2eb3323e1bc9052f972e459af7dd0b306e49048a`.
A mixed pair, changed bytes, aliased file, or a checked loose compiled
selector provider holds the review.

Each traversed Windows component is checked for reparse attributes and
canonical spelling. The tool compares volume and file identities, refuses
substituted/network drive mappings and single-file hard-link aliases, and
rechecks paths after closing read handles. The Steam observation covers the
invoking process's known Steam launch variables and `steam_appid.txt` at
the declared game and mod roots. A detected marker, unresolvable component
or unreadable probe holds the review. These checks do not sweep the game
tree or determine Steam client, registry, pack, redirected-profile, or child
process behavior. [File attributes](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getfileattributesw)
[Drive mappings](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-querydosdevicew)

## Run one read-only preflight

In the already approved receiver context, pass the independent boundary
receipt and its expected SHA-256 when available. Omitting both boundary
arguments still runs the static checks and ends with a hold. The command
can emit a measurement digest without accepting the receiver.

```powershell
python -I -S -B preflight.py --plan PLAN.json --plan-sha256 PLAN_SHA256 --boundary BOUNDARY.json --boundary-sha256 BOUNDARY_SHA256
```

`BOUNDARY.json` has `schema: "dlva-cycle5-write-boundary/1"`,
`plan_sha256`, `measurement_sha256` and `scope`. The latter contains:

| Key | Required result |
| --- | --- |
| `launcher_and_child_processes` | `OS_ENFORCED` |
| `production_game_profile_and_saves` | `WRITE_DENIED` |
| `saves_cache_logs_preferences_temp_and_steam` | `TEST_ONLY_OR_DENIED` |

The coordinator supplies that receipt only after a separate review of actual
OS enforcement for the precise receiver, launch identity and child process
chain. The digest binds the inspected roots, launch files, and selector
inputs to the plan and reviewed measurement. It does not authenticate a
self-authored document or bind later token, policy or launcher changes.
Hashing a document establishes bytes. The existing MSI has no verified
contained launch context. On that evidence, the disposition is
`HOLD / WRITE_BOUNDARY_UNKNOWN` if its static checks pass.

Exit 0 reports `BOUNDARY_RECEIPT_MATCHES_READ_ONLY_CHECKS`. Exit 2 reports
`HOLD` with the first blocking reason. A later game run would need separate
authorization and current evidence for the same context. Neither a staged
copy nor an exact backup supplies write containment.

## Selector fallback and handoff

While native execution is held, use the Cycle 3 in-memory replay to confirm
the exact England key, sentence replacement and inverse. Report a native
lookup as unobserved. If an isolated native check is later authorized,
compare the control and candidate in the same selector only and close
normally. The expected candidate starts “Keep your crossings secure” and
keeps the existing Summer 1180 opening. Missing or old visible text is
inconclusive. Do not start a campaign or create a save for this selector
check. An owner-approved live replacement and restoration would be a
different procedure. Restoring two tables cannot reverse engine writes to
saves, caches, profile or Steam state.

```sh
python3 -I -S -B -m unittest discover -s . -p test_preflight.py -v
```

Linux checks exercise the decision logic, mocked Windows attribute/volume
queries and disposable physical file reads. Real Windows primitives, actual
containment and live selector behavior remain unqualified. Source rollback
is the exact inverse of these three additions. No runtime inverse has been
executed or is needed for this proposal.
