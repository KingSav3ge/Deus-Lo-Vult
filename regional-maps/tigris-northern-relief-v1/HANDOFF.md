Bounded local diagnosis: **no native correction is justified from the present references**. Main/native baseline is `cd25dcbf4a99e652f0adf759a3afed986041047a`; execution support is the Windows-qualified numerical source `b6fa7f388b53b3a07ee8523f18651062417c823e`. This separate branch adds a local read-only study. It does not change Main, any native map, the frozen regional benchmark, locations, factions, caches or the source-library transaction.

The exact physical target is`[7318,1744]`, continuous regional-image coordinate`[3658.5,871.5]`,44.0644671528E/37.4890177850N. It is an even physical node, **not an integer regional-cell centre**. The fixed21×21 neighbourhood is physical`[7308,1734,7329,1755)`,441 nodes, geographic corner envelope43.659905–44.471048E/37.247477–37.730624N. It deliberately extends north of the earlier regional benchmark. [Premeasurement protocol](inputs/LOCAL-PROTOCOL.json), SHA`671f19f362f01b2689acd8cf56b69432c6cec40e1c04d2499d268dd309a9935d`, remains exact. Its ec34 support pin predates the encoding-only b6fa repair; native source and numeric definitions did not change.

The original raw zoom5 Terrarium tile was recovered with its **exact archived SHA** `f74a8b311353d7485bbcdd52767752ad79361914645e46b9b103708beea3b863`. All441 native HGT values equal its independently sampled, quantized physical-node values bit-for-bit. The native TGA/HGT pair agrees. The100 odd-node samples also match the saved coarse-centre array exactly as a registration/provenance control. The generator samples physical nodes directly; HGT was **not** reconstructed by upscaling that saved centre array.

| Target comparison | Source metres |
|---|---:|
|Original zoom5 bilinear sample|2773.568359|
|Quantized original / actual native|2760.133789|
|GLO90 point sample|3670.773923|
|Fixed source-pixel-area mean, then original bilinear weights|2971.624268|
|Native minus point / minus fixed-support mean|−910.640134 /−211.490479|

The original four coarse pixels are2863,2520,2679,2355m, with the original coordinate-derived weights retained in the report. The fixed support diagnostic uses33×33 midpoints in each original EPSG3857 pixel and the same four weights, reporting uniform projected-pixel and cos²(latitude) ground-area means. It fits no shift, offset, elevation or smoothing parameter. This demonstrates support sensitivity; it does **not** recover the provider's unknown reduction kernel, establish corrected elevation or erase the original point difference. Native physical pitch is2573.041915 projected metres, whereas the source pixel has approximately4891.97 Mercator metres/~3886 ground metres here.

The independent Windows25-node control is reproduced to its six-decimal precision: eight negative and17 positive differences, mean+67.6129627m. A uniform vertical correction is unsupported. That prior31-check raw audit is attributed by SHA`2bf1b4b86872581ccb51a7bba888dbb401db96d352790f1f96f35f615f2c55ce`; it is not an independent replay of this new local source/support computation.

The decisive quality evidence is newly captured from the **public GLO90 AUXFILES** for N37/E043 and N37/E044, with exact hashes and point-grid metadata. At every one of the four target contributors:

- EDM=2: external elevation infill.
- FLM=3: ASTER fill, **not direct TanDEM-X**.
- WBM=0: no classified water.
- HEM=−32767: the actual declared NoData sentinel, **not zero error**.

Across441 nodes,107 have all four contributors flagged ASTER,128 have at least one ASTER contributor,116 have all four HEM values unavailable and165 have at least one unavailable. Full categorical corner values are retained, never averaged into a class. Other parts of the patch include original, smoothed and SRTM30-filled contributors. A product-wide TanDEM-X acquisition period or accuracy number cannot certify the target. HEM absence on edited/fill pixels is documented product behaviour, not a corrupt DEM file. The DEM heights themselves remain finite.

The [official Product Handbook5.0](https://dataspace.copernicus.eu/sites/default/files/media/files/2024-06/geo1988-copernicusdem-spe-002_producthandbook_i5.0.pdf), Tables6–8/section1.2.5.3, provides the class/error semantics. Direct retrieval succeeded; SHA`b5a0b027bddef7122e39de368dba9cf10adce8631a2e3026d246b4be98c3f0c4` and extraction receipt are preserved. The full copyrighted document is retained in scratch, not redistributed. [Official Hakkâri context](https://hakkari.ktb.gov.tr/TR-158464/hakkari39de-doga-sporlari.html) supports Cilo/Reşko's4135m regional summit context; it neither identifies the target as that summit nor validates its exact elevation. No restricted topographic map was acquired. The precise CDSE name query returned no entries, but the public AWS prefix exposed quality assets successfully; this is **not** reported as a general access blocker.

Provider XML is preserved byte-for-byte, including its CRLF endings. Its raw-reference Git diff attribute is binary so whitespace checks do not demand rewriting those captured bytes; numeric/input hash checks remain strict.

The remaining blocker to an experiment is **independent, registered local elevation/contour evidence with usable uncertainty**, plus original-source datum and comparable spatial support. Copernicus is EGM2008; the local mixture/datum behind the old composite tile is not established. ASTER fills and possible shared source ancestry prevent assigning per-pixel independence. No glacier/shoreline epoch is manufactured. The source is faithfully represented; its geographic accuracy remains unresolved. No point fitting, terrain raising/lowering or native correction experiment is supported by this study. Elevated lakes, modern managed waters, Suez and original-versus-joint hydrology distinctions remain separate and unchanged.

[Measured report](evidence/measured/LOCAL-DIAGNOSIS.json) · [local validation receipt](evidence/LOCAL-VALIDATION.json) · [input/source hashes](INPUTS.json). The first diagnostic report and arrays remain byte-exact under `evidence/first-source-support`, with their original script hash; quality findings were added separately. `nodes.npy` columns are physicalx,y,lon,lat,native,originalz5,quantizedz5,DSMpoint,DSMfixedsupport,DSMground-area-support. `source_support_pixels.npy` contains global sourcex,y,original,uniformsupport,groundsupport,min,max. `quality_corners.npy` contains physicalx,y then four values each for EDM,FLM,WBM,HEM in00/10/01/11 order.

From a **new isolated checkout at the published local-study pin**, hydrate existing `data/**` and both Tigris study folders' LFS files, excluding `downloads/**` and ZIPs. The existing ordinary-Git method archive is read, never regenerated. Existing NumPy/Pillow/SciPy/pyproj are sufficient; no Matplotlib or new software is required. All owned text reads/writes declare UTF-8.

```text
python -B regional-maps/tigris-northern-relief-v1/verify_local.py --baseline . --evidence regional-maps/tigris-northern-relief-v1/evidence/measured
python -B -m unittest discover -s regional-maps/tigris-northern-relief-v1 -p test_local.py -v
python -B regional-maps/tigris-northern-relief-v1/diagnose_local.py --baseline . --output C:/CodexScratch/tigris-local-new
python -B regional-maps/tigris-northern-relief-v1/verify_local.py --baseline . --evidence C:/CodexScratch/tigris-local-new
```

Use a new output directory (POSIX substitutes a fresh scratch path). Expected10 source checks,3 focused regressions,441 nodes,21 local input files/26 root bindings and four strict output hashes; compare floats under the unchanged1e−5 policy. Fresh cold outputs reproduce exactly on this executor. New local Windows/external replay remains unrun. No native delta exists, so native scope/reversal/compilation/navigation/gameplay passes are not claimed. Geography/location/territory readiness remains held; integration belongs solely to01a18d26.

Produced using Copernicus WorldDEM-90 © DLR e.V.2010–2014 and © Airbus Defence and Space GmbH2014–2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. Accessed2026-11-01; DOI10.5270/ESA-c5d3d65. Original Terrarium attribution and provider-source receipt remain in the pinned method archive.
