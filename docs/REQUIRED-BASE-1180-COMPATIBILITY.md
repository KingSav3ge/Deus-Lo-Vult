# Mandatory base traits on the current 1180 profile

DLV titles and education remain required base systems, without player switches.
The seven-group source tooling is already admitted; do not reapply its original
patches. The current played-profile source has three fewer trait triggers than
the retained root source. Copying the original required-core whole-file output
onto that profile would restore those removed programs.

`tools/rebase_required_traits_1180.py` closes this bounded offline compatibility
gap. It requires the exact retained baseline, observed-profile trait file and
seven-group required-core postimage. It first reconstructs the exact observed
file from two reviewed baseline byte removals, then preserves those same
removals in the required-core output. Changed preimages, ambiguous matches,
incomplete base receipts and core toggle declarations stop before output.
It neither changes the original base builders nor changes their component pins.

Readback revision: before issuing a success receipt, the adapter reads the emitted
trait file and verifies its actual size and SHA-256. It writes the serialized
receipt under a pending filename, reads those bytes back, and rechecks the trait
file. It then publishes the checked receipt and reads both final files again
before returning success. A final-check failure moves the generated receipt to
`FAILED-TRAIT-COMPATIBILITY-RECEIPT.json`; earlier failures leave no success
receipt. Partial payloads and pending/failed receipts remain for diagnosis, and
the existing-output guard prevents silently reusing a failed directory.

The original 19-test delivery had no production write readback and is held from
admission. The revised 25-test suite additionally injects one-byte truncation
despite a claimed full write, same-size payload corruption, truncated and valid
JSON receipt corruption, payload mutation during receipt I/O, and damage after
receipt publication. These are controlled write-fault checks, not an authenticated
filesystem or protection against hostile changes after the final read.

The preserved removals are `ItsWinterNow`, `ItsSummerNow` and `heretic_egypt1`.
All 15 explicitly audited education programs remain byte-exact from the required
core. KU language practice, BB player-bonus cleanup, the RoCSS loyalty rules and
the DLV royal-reference repairs remain in the composed file. No new seasonal,
calendar, native-loader or persistence adapter is introduced.

After generating/reviewing the complete required base layer:

```text
python -I -S -B tools/rebase_required_traits_1180.py --baseline data/export_descr_character_traits.txt --observed profiles/1180-observed/payload/data/export_descr_character_traits.txt --required <required-base-layer>/native-candidate/data/export_descr_character_traits.txt --base-receipt <required-base-layer>/BASE-MOD-SYSTEMS-RECEIPT.json --output <new-external-amendment>
```

The output is one trait file and `TRAIT-COMPATIBILITY-RECEIPT.json`, **not a full
base layer or a runnable build**. Expected trait output: 1,079,683 bytes,
SHA-256 `30d975e429f7c1d2c60b47df05b9b66bf54dc514a5617984641eaf3b7a774bb5`.
Keep the required ancillary payload, context fragment, localization and building
dependencies from the complete layer. This tool checks their output declarations;
it does not read or qualify their actual deployment. The sole integration owner
must bind the amended trait postimage into a separately identified candidate,
update that candidate's managed-file hashes and retain the amendment receipt.
Do not overwrite the observed-profile inputs or attach its old native results
to this changed mechanics candidate.

Review baseline: Main `4775755c619785198c7e727b5dd943c3b48de4da`. All three input
byte identities and the output are pinned in the tool. A later changed input
requires a new review rather than a generic merge or an override flag. Source
hash checks establish selected bytes, not repository cleanliness, authenticated
writer ownership, native parser support or save compatibility.

The focused tests use only the standard library. Set
`DLVA_REQUIRED_TRAITS_FIXTURE` to an explicit local JSON object with `baseline`,
`observed`, `required` and `base_receipt` file paths to run all private-input
integration cases; without it, those cases explicitly skip. No donor files are
bundled with the authored source patch.

Native start/parser, context binding, title geography/faction/image eligibility,
education and aging, calendar activation and save/reload remain separate gates.
The existing 1180 summer/0.50 profile and canonical campaign dates are unchanged.
