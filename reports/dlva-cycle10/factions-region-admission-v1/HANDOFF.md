# Stable region registration preflight

Alpha 1.9 parent `08261b98738dd7fb27c71dc66146891896e8f9cc`, tree
`305b76f457577bbed283fee27ccebec7a437ad9b`. Evidence for the deferred region
phase only. Integration's Stuttgart height gate remains first.

## The assertion

Each active crosswalk ID must have its own native definition. Its campaign
registration must agree with its current authored disposition. An active
non-wasteland ID must appear once as an Imperial Campaign settlement, and
its pinned map marker must be black with at least one directly adjacent cell
of its own region's unique non-reserved colour. Water cannot satisfy that
check. A coastal marker may have water alongside its own land. The sparse
Editing campaign may omit active land IDs, but any of its registrations must
refer to an active non-wasteland ID and appear only once. Join through the
exact region token and report the crosswalk stable ID, keeping the native
definition ordinal as a distinct field.

The selected-source verifier counts Imperial Campaign region declarations.
The older faction acceptance review compares settlement tokens with a
crosswalk subset. The site component checks markers and its local Pécs
change. This preflight reuses the existing native-region and scene parsers
for the narrower gap of one stable-ID join across the selected definitions,
both registration sets and the corresponding land markers. It samples the
saved marker coordinates and their immediate neighbors. It does not rescan
region areas or adjudicate coast, ownership, historical boundaries or
engine pathing.

## Exact result

- The crosswalk contains 1,879 IDs including 261 inactive IDs and 66 rows
  without a current native definition. There are 1,813 native definitions.
  All native ordinals, settlement names and colours join to the crosswalk.
- Of 1,618 active IDs, 1,613 are active non-wasteland and each is registered
  once in Imperial Campaign. The five active wasteland IDs are 1319, 1320,
  1321, 1322 and 1879. They have no settlement block. They do not represent
  missing settlements.
- Editing registers 459 of the same active non-wasteland IDs. Its 1,154
  omissions are listed in `RESULT.json` by stable ID as a comparison with
  its sparse current scene. They do not indicate requested restorations.
- All 1,613 checked markers have their own region colour in the immediate
  cardinal neighbors. There are no missing/unknown/duplicate Imperial
  registrations, duplicate stable IDs, unexpected Editing registrations,
  or marker support failures in the examined input.

## Replay and inverse

Use the exact ref from `INPUTS.json` with the eight listed inputs present.
For the LFS image the pin is the hydrated body, 15,708,018 bytes. The
committed pointer cannot pass. The first cold replay used a previously held
copy whose size and SHA-256 matched both that pointer and the selected
authoring manifest. No native or donor file is in this transfer.

```bash
review=reports/dlva-cycle10/factions-region-admission-v1
python3 -I -B -m unittest discover -s "$review" -p test_preflight.py
set -o pipefail
python3 -I -B "$review/preflight.py" --root . | cmp - "$review/RESULT.json"
```

The checker writes JSON to stdout. Exit 0 means the exact source join
matched. Exit 2 holds a pin, parse or registration mismatch. Neither exit
authorizes a region edit. Native read, launch and game behavior were not
tested. Remove the five review additions with `git apply --reverse --check`
followed by `git apply --reverse` using the original add-only patch.
