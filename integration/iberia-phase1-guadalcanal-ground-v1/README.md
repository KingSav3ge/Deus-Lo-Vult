# Guadalcanal ground-class replay

This opt-in source replay makes the reviewed Guadalcanal change: 161 raw BGR words from fertile-high (`007c65`) to hills (`408080`). It binds the selected authoring provider at commit `3d0771c4a4972aa308c5fb5d94f0d3122478866b`, tree `a7d2aa2d417fdd0341ab5d9a7ff01e17e7650743`, path `authoring/current-source36/data/world/maps/base/map_ground_types.tga`. The tracked LFS pointer names the input. Use its hydrated 62,861,661-byte raster as the source.

| Authoring state | SHA-256 |
| --- | --- |
| Selected input and exact inverse | `3b008c4ad368fc80cfa67d5377d9a5925c835244f99004591423728de92f80be` |
| Selected input plus Guadalcanal | `da124766f480222f769ef63ccf4b911936acf7beb689e6a9c9328034a7640795` |

Run from this directory with Python 3.10 or later. Leave out `--output` for an in-memory check. Choose two previously absent output paths in a disposable scratch directory. If a write fails, discard that output and use a new path.

```sh
python -B replay.py "$DLVA_GROUND_SOURCE" --output /scratch/guadalcanal.tga
python -B replay.py /scratch/guadalcanal.tga --inverse --output /scratch/restored.tga
DLVA_GROUND_SOURCE="$DLVA_GROUND_SOURCE" python -B -m unittest -v test_replay
```

The authoring forward and inverse were verified against the hydrated selected raster. The historical source profile and its LFS pointer remain pinned to the original input. This directory carries only the executable delta, so opting in creates the successor raster locally. Git rollback is a revert of this directory's addition.

## Scope of the separate game test

The isolated MSI test used a distinct installed input `2698ef89cda9676f0c9562ecee1f19a74d7fd948365ac5f4091405a39f99f6cd`, produced `0be4ccae978d1cc08da31a57b64559e8785b46222572843ac8273b4d8b9a432f`, and restored the installed input exactly. The test observed a cold compile, fresh 1180 Portugal, the target edge in both directions, a nearby control edge and a discernible normal-zoom local hill surface. Evidence SHA-256: compiled comparison `a2f1b25a71a6a8d18aa924c996b629d98b3d3612c9955f0fb93fdff31e7f2276`, target image `3b504a1668a38d964e9a8071d80a7e128aacd603ae09f80010d5279138372c5d`, control image `ac3c195fd027fdfe2976b0bf7577c9d76ddd17cd3199b8de46dc235e1dc9c770`. Other routes and movement costs, battle, end-turn and save/reload remain untested. Sicily stays outside this replay.
