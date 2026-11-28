# Ayyubid FE48 B11 package opt-in v2

**Disposition.** V2 is an unpublished package opt-in for review on canonical `main` at `f95ae9889f9b9ff943c17a49fd84b83854045b2a`. The Castile recipe on this base is a separately selected scratch generator. The default export, current runtime checker, historical manifests, and Integration's quarterly work keep their existing contracts.

**Native evidence.** The MSI operator reported that B11 on the unchanged half-year production receiver showed the original Ayyubid shield at the former blank slot, with distinct rollover and selected states and the correct label. Castile remained intact. A fresh Ayyubid campaign loaded at Damascus, Hama and Homs. The grey state was unavailable and no direct file-open trace was captured. The game exited with code 0. The four temporary paths were vacant afterward, the five protected saves and baseline logs/preferences were restored, and no cache remained. [B11 receipt and exact art provenance](RELEASE.json)

The included `crest.py` is byte-for-byte the B11 generator. It draws an original citadel motif using the configured Ayyubid gold. `RELEASE.json` pins the source witnesses, four generated TGAs, destination preimages and B11 log hash. The selected namespace is exactly `ayyubids`; Egyptian legacy controls and circular End Turn art are separate.

## Package update and inverse

Use Python 3.11 or later. Start with a completed normal scratch export created using the repository's existing command. Keep the scratch tree outside the checkout, game and runtime roots. Pass an absolute `FRESH_EXPORT` path after review.

```sh
python -B tools/export_current_authoring_source.py --root . --output-new FRESH_EXPORT
cd integration/ayyubids-fe48-release-v2
python -B package_fe48.py stage --package-root FRESH_EXPORT
python -B package_fe48.py verify-package --package-root FRESH_EXPORT
```

The opt-in verifies the reviewed normal source-export receipt against the content pin in `RELEASE.json` and checks every listed file against the scratch tree. The 288-byte `dlva.cfg` must appear under that exact name and hash in both the receipt and scratch tree. A self-consistent replacement receipt cannot authorize changed bytes. The receipt's Git head is an informational field so a successor commit can export the same authorized contents. The attachment captures the exact receipt bytes and original directory inventory for its inverse. A checkout, top-level game data, launch executables, DLLs, and saves are refused before staging. It creates only the four `runtime-delta/data/menu/symbols/fe_buttons_48/symbol48_ayyubids*.tga` bodies plus `AYYUBIDS-FE48-RECEIPT.json`. The normal receipt keeps its bytes. The attachment's receipt binds all original files and directories by hash, records which directories it created and provides the exact runtime route and body pin for each new file. This path leaves the default source export available unchanged by omitting the opt-in.

For an update, the MSI operator can use the four receipt entries in the existing `runtime-delta` staging layout after separate release authorization and repeat the local pack-provider check. Use exclusive creation from an absent preimage. An existing or competing TGA/DDS, including case variants, holds the affected set. There are no roster, scene, save or other asset migrations. The code only stages a scratch package, verifies readback, or removes its scratch additions. There is no install command.

```sh
python -B package_fe48.py verify-runtime --root STOPPED_MSI_MOD --expect absent
python -B package_fe48.py verify-runtime --root STOPPED_MSI_MOD --expect present
python -B package_fe48.py inverse --package-root FRESH_EXPORT
```

The runtime checks are read-only. Run `absent` before activation and after reversal. Run `present` after activation to check all four loose bytes and namespace collisions. A partial set is held. The scratch inverse validates the complete attachment and original package before deleting only its four files, receipt and newly introduced empty directories. If the scratch stage was interrupted, preserve the partial output for inspection or start with another ordinary export. For a separately authorized runtime reversal, the operator should remove only trial-created paths with the same four postimage pins, then run the absent check. Leave any changed or unexpected file in place for review.

## Verification

`python -B test_package_fe48.py -v` tests the package inventory, exact inverse, current exporter receipt shape, preimage and occupied aliases, unaffected Castile control, drift refusals, and read-only runtime verifier. The regression uses the exact exported `dlva.cfg` bytes with the normal export receipt structure. The real 1,237-file sparse export was also replayed through activation, readback and inverse. Each original file kept its size and hash, and the final inventory matched the original. The earlier v1 patch remains unchanged. This review ran no new native test and made no installed change.
