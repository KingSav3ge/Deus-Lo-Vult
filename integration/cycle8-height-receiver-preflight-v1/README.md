# Stuttgart Windows Steam receiver containment

Integration Cycle 8 source-only proposal on Alpha 1.7
`4845aff358e05e7d456397c6a21cee333c931885`, tree
`d49938667b24734c3162c7c99826a349f1d3ea23`. This preflight checks a future
receiver and the evidence for its write boundary. The
[Cycle 7 measurement contract](../cycle7-height-runtime-evidence-v1/README.md)
separately governs the cold A/C/A experiment and any terrain conclusion.
The Alpha 1.0 game installation and the staged MSI copies were outside this
source-only run.

| Receiver state | Disposition |
| --- | --- |
| No verified spare identified | `HOLD / OWNER_ACTION_REQUIRED`. Owner identifies an existing compatible spare or decides whether to arrange one separately. |
| Machine or copied folder available with shared or unverified rights | `HOLD / AVAILABLE_NOT_ISOLATED`. A separate mod directory, shortcut or restored backup leaves shared Steam, profile and fallback write routes possible. |
| Existing Windows VM or dedicated test host | Check the exact receiver, boot/snapshot, Steam entitlement, pinned launch stack and OS-enforced restrictions. A VM is one way to provide the boundary. Hold if any evidence is stale, missing or incompatible. |

Use an existing already provisioned Windows x64 Steam receiver with legitimate
offline access and working DirectX 11. The reviewed context must exclude
production drives/shares, Steam Cloud and writes from the launcher, Steam and
their children to production saves, profile, registry and game files. Include
mapped drives, redirected folders, junctions, host integrations, substituted
drives, VirtualStore and alternate cache and profile routes in the review.
Review the existing containment controls; this proposal adds no hypervisor,
OS settings, user accounts or Steam configuration.

## Pinned inputs

Receive both JSON bodies and their SHA-256s through independent coordinator
review. The expected digests must come from the reviewer who checked the
underlying artifacts and current receiver. A matching hash establishes the
bytes of a receipt. Only the independently reviewed artifacts can establish
its scope, provenance and OS enforcement. Keep private path values and
captures on the approved receiver.

`PLAN.json` uses `schema: "dlva-cycle8-height-receiver-plan/1"`, a `base`
object with the full `commit` and `tree` above and `availability`
(`OWNER_ACTION_REQUIRED`, `AVAILABLE_NOT_ISOLATED` or `EXISTING_SPARE`).
The two hold states accept just those three fields. An existing spare also
supplies exactly these fields:

- `receiver_kind` is `EXISTING_WINDOWS_VM` or
  `EXISTING_DEDICATED_WINDOWS_HOST`. `context` holds three SHA-256s:
  `receiver_sha256`, `boot_snapshot_sha256`, and
  `windows_launch_identity_sha256`. The latter binds the actual launch
  principal/token and the enforced policy for the complete process chain.
- `roots` has `steam`, `library`, `game`, `mod`, `profile`, `userdata`,
  `saves`, `logs`, and `temp`. Use inspected existing fixed-volume Windows
  directories. Game is directly under the library's `steamapps\common`,
  and mod is directly under the game's `mods`. Steam and its primary library
  can share an identical root; an independently rooted secondary library can
  be used. Userdata is under the declared Steam client root. The test profile
  is separate from both Steam roots. Saves, logs and temp each have a distinct
  test-mod or test-profile output directory. Include the actual effective
  output files and fallback paths in the independent evidence. A receiver
  whose routes cannot be represented stays held.
- `m2ex_version` is `1.5.3.0`. `files` contains path, positive byte count
  and SHA-256 for the exact game-root `M2EX.exe`, mod-root `dlva.cfg`,
  Steam-root `steam.exe` and the reviewed local game DLL set. The retained
  engine hash is
  `891b2436bd3b593c4f46fbb1eaa73b4f8d2130a198c550cb31172232dfc615c0`.
  The reviewer binds the independently read version and all local loader
  dependencies, effective config, working directory, launcher argument and
  any other applicable modules. Static file hashes do not capture what a
  game process resolves or loads.

`BOUNDARY.json` uses `schema: "dlva-cycle8-height-receiver-boundary/1"`,
`plan_sha256`, the identical `context` and `observed_at` and `valid_until`
in `YYYY-MM-DDTHH:MM:SSZ`. It contains `local_measurement_sha256` and a
`scopes` object. Each scope has the exact result below plus
`evidence_sha256` for the underlying artifact the reviewer examined.

| Scope | Required result |
| --- | --- |
| `receiver_mounts_and_hosts` | `NO_PRODUCTION_SHARES_OR_DISKS` |
| `launcher_steam_and_children` | `OS_ENFORCED_TEST_ONLY` |
| `live_game_saves_profiles_and_registry` | `UNREACHABLE_OR_WRITE_DENIED` |
| `production_steam_and_cloud` | `WRITE_ROUTE_DENIED` |
| `licensed_steam_offline_and_dx11` | `EXISTING_COMPATIBLE_RECEIVER` |
| `launch_stack_and_effective_config` | `EXACT_LOCAL_FULL_STACK_AND_CONFIG` |
| `save_cache_log_profile_temp_and_userdata` | `ALL_EFFECTIVE_AND_FALLBACK_ROUTES_TEST_ONLY_OR_DENIED` |
| `processes_and_cold_cache` | `GAME_CLOSED_NO_INHERITED_CACHE_OR_SAVES` |
| `shadow_and_redirect_routes` | `NO_JUNCTION_LINK_OR_LIVE_REDIRECTION` |

The independent reviewer obtains the local digest by reading the exact
declared stack and roots on the same bound Windows context. Reuse the module's
`check_paths` and `measure` for this read-only part of an already approved
review. As a reference, the digest is SHA-256 over sorted compact JSON
containing `directories` (lowercase paths and ordered volume/file identity
chains), `files` (lowercase paths with identity, lengths and SHA-256s) and
`absent` (sorted checked paths). The retained Windows helper checks drive
mappings, path components, reparses, regular files and handle/file identity.
Readback checks run after handles close. A manifest copied from another boot
or a modified root, file, launch context or config needs a new review.

## Execute the read-only check on a reviewed receiver

```powershell
python -I -S -B preflight.py --plan PLAN.json --plan-sha256 PLAN_SHA256 --boundary BOUNDARY.json --boundary-sha256 BOUNDARY_SHA256
```

The CLI checks the boundary before probing receiver paths. It reopens the
declared identities and checks the known game/mod base map cache locations
and ambient Steam context. The independent review covers all other effective
or fallback writes, loaded module closure and the absence of inherited game
processes and saves. This program neither infers OS restrictions from separate
paths nor tests live writes. Exit 2 keeps the run held. Exit 0 means
`REVIEWED_SPARE_PREFLIGHT_MATCH` for the supplied evidence. Both report
`execution_authorized: false` and `native: NOT_RUN`. Reconfirm the same
boot and restrictions at action time before any separately authorized run.
MSI and dedicated-host preflight tests have not been run here.

```sh
python3 -I -S -B -m unittest discover -s integration/cycle8-height-receiver-preflight-v1 -p test_preflight.py -v
```

Linux tests use synthetic Windows readings and exercise document, binding,
route and hold logic. Actual Windows filesystem probes, Steam write
containment and game launch remain unverified. Rollback removes the three
review additions with the exact Git inverse. There is no runtime change to
restore.
