# Minimal reproduction tools for the naming profile

This packet copies the original builder, verifier,11-test regression module and presentation overrides **without changing their bytes**. `reproduce_names.py` is a small, separate path adapter. It does not contain or activate the seven proposed active-file replacements.

The packet is **not standalone**. It requires these explicit readsets:

1. The32 captured source/Research files and their `SOURCE-RECEIPT.json`, preserving the relative `main/` and `desk/` hierarchy. Existing source: `C:\Users\ian_c\Documents\Codex\2026-11-02\task\faction-names\inputs`.
2. The exact26 delivered naming-profile postimages. Existing independently replayed source: `..\fresh-apply\development\faction-names-standardized-v1`, relative to this packet.

`DELIVERY-MANIFEST.json` is copied exactly and pins all26 postimages. `REPRODUCTION-TOOLS-MANIFEST.json` pins the copied drivers and captured receipt. The three original non-generated postimages (`.gitattributes`, `README.md`, `VALIDATION.json`) must be supplied by that exact profile; the adapter copies them only after checking their hashes. The builder reproduces the other23 files byte-exact.

The originals hardcode paths relative to their script directory:

- Builder: `faction-names/inputs` and `faction-names/name-overrides.txt`.
- Verifier: `faction-names/inputs`, default `faction-names/final-profile/development/faction-names-standardized-v1`.
- Tests: that verifier, its default profile/input locations and temporary directories beneath `faction-names`.
- The verifier also imports the captured `main/tools/verify_faction_display_names.py`; that helper is one of the32 required captured files.

The adapter parameterizes the captured input and delivered profile locations in memory, leaving those four original files exact. All writes and test temporary directories are contained beneath a new explicit output directory. It reads the source receipt's relative `input` paths; it does not open the receipt's original absolute `source` paths or invoke Git. It checks the profile, inputs and copied drivers again after execution. Use Python3 with its standard library; no Pillow, native game, editor, network, package installation or Git access is required for this reproduction step.

Example PowerShell invocation from any directory (the output must not exist):

```powershell
& 'C:\Users\ian_c\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -B '<packet>\reproduce_names.py' --inputs 'C:\Users\ian_c\Documents\Codex\2026-11-02\task\faction-names\inputs' --profile '<packet>\..\fresh-apply\development\faction-names-standardized-v1' --output '<new-private-output>'
```

Replace the three bracketed values with actual local paths. For another executor, materialize the two named readsets by a supported route first; Windows paths do not establish cloud accessibility. There is no implicit transfer or source recapture. The original `capture_naming_inputs.py` is deliberately excluded: recapture is unnecessary and would invoke source Git commands outside this review's scope.

Expected result:23 regenerated files plus3 copied exact postimages;11 corpus checks;11 regressions;34 retained identity/date holds. This is additive catalogue/presentation reproduction. It does not certify faction inclusion, dated institutions, territorial ownership, editor rendering or runtime use. Activation needs a matching successor naming contract and build receipts; the legacy exact-title guard remains unchanged.
