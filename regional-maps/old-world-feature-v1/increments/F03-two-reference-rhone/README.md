# Upper Rhône F03 — retain both reference curves

An [explicit combined C07/F03 review](../../../old-world-source-quality-v1/evidence/combined-C07-F03/README.md) requalifies the terrain fallback and this feature result together as one pinned packet from original source. Its native holds remain open.

**Unpromoted source-review candidate; native terrain/river holds remain open.** F03 is an eight-pixel reversion/correction from F02 at `ccb46a346ec07f21968cddc3bab30204ac037c61`, manifest `cd4e23f68d246aebe5183051c3447b298de6c4088e6c4f20fe28467ed5b94916`. Its cumulative result changes only **four feature pixels** from exact C06: two blue removals and two additions. It preserves the original 35-node component, every source/ford/crossing and town/port carrier. All 390 other native files remain exact C06, including every height, roughness, coast/water, region/ID, ownership and access layer. The original two fixed shore-land bands and marker footprints are untouched.

![Before F02 and after F03 against both references](evidence/upper-rhone-before-after.png)

F01's shorter path cut the southern bend. At reported source point `[2973.318516,693.990765]`, reverse coverage worsened **47.524 → 5,098.560 m** despite improved one-way scores. F02 restored that bend, returning this point to **47.524 m**, and passed all Swiss reference samples; it still regressed 64 other samples of the original Natural Earth trace. Both historical candidates are withheld. F03 requires every sample of **both** pinned curves to retain or improve its distance to the original C06 native path. The exact offending bend remains at **47.524 m**. See [symmetric distances and height diagnostics](evidence/symmetric-distance-and-height-review.json).

The primary modern Swiss federal geometry (**©swisstopo**) still derives from the complete hashed 12-page snapshot and 112 natural `Le Rhône` LineStrings. The original Natural Earth 1:10 million upper-Rhône line is a separately pinned secondary reference. Both use the unchanged projection and original 1,000,000 fixed units per regional tile. Each separate source segment is exactly clipped and sampled at maximum 0.05 tile of coordinate displacement, with a conservative 0.04-tile cover radius between rounded samples. The router combines **sample sets**, never disjoint curve segments. It freezes original native edges whenever a proposed route loses coverage at any sample.

All **1,817 samples** pass exact pointwise comparison against original C06: **1,284 Swiss + 533 Natural Earth**, with **zero regressions in either set**. Integer squared distances, fixed coordinates, paths, costs, counts, native bytes and hashes are exact. The [Swiss audit](evidence/Swiss-source-coverage.json) and [Natural Earth audit](evidence/NaturalEarth-source-coverage.json) independently preserve each reference's results. Aggregate gains cannot mask an omitted bend.

| Measurement versus original C06 | Original | F03 |
| --- | ---: | ---: |
| Swiss forward mean / maximum, m | 2,359.68 / 5,599.57 | 2,149.45 / 5,599.57 |
| Natural Earth forward mean / maximum, m | 1,928.28 / 6,021.67 | 1,663.55 / 4,522.34 |
| Swiss regressed reverse samples | — | 0 / 1,284 |
| Natural Earth regressed reverse samples | — | 0 / 533 |
| Reported southern-bend reverse distance, m | 47.524 | 47.524 |

Whole-box reverse maxima include source sections beyond fixed game endpoints; they are retained in the audits, not presented as channel-placement accuracy. The source geometries are generalized modern references, not surveyed medieval channels or independent vertical truth. Forward vertex distances and reverse curve coverage are separate quantities.

F03 restores exact qualified blue pixels where F01/F02 had moved them. Some restored baseline pixels lie outside the Swiss-only new-geometry envelope; restoring their exact qualified native position is explicitly identified as a reversion. Every **novel** blue pixel in the cumulative result still obeys the original land, 3/4-tile reference bound, one-tile marker buffer and retained-feature separation. An additional cumulative check verifies those constraints against original C06, alongside exact baseline-restoration checks. Actual town/port feature carriers and every nonblue feature remain fixed. No coast, marker or terrain protection is weakened. No height or held-out elevation enters routing cost or coverage.

**Native hold remains:** maximum positive regional-centre height rise is **1,827.66 m** on C06's original path and **1,715.76 m** on F03, versus **783.28 m** on the qualified coarse control's original path. F03's minimum-available-land-node diagnostic is **186.50 m**, versus C06 **447.59 m**; this is an envelope, not asserted engine behavior. Chur's protected footprint is exact but adjacent edge step remains **447.59 → 745.98 m**, requiring native access/rendering review. No native gate is closed by these source checks, and no height is lowered to fit a graphic. Keep qualified published terrain for affected promotion decisions. The Carpathian raw-source hold inherited in C06 is separately handled by [C07](../../../old-world-source-quality-v1/README.md); these packets require explicit combined requalification rather than blind stacking.

[Producer validation](evidence/validation.json): **23/23**, all 16 physical topology/water/passage/marker checks, exact three-feature reversal, six terrain reversals, then original 18 + 8 proofs. [Independent fresh consumer](evidence/independent-fresh-consumer-validation.json): **21/21**, using direct RGB24 TGA parsing/writing, separate component traversal/cardinal geometry, all 1,817 exact coverage pairs, four cumulative blue/black changes and every named reversal. Feature regressions: **28**, including a secondary curve that prevents a primary-only shortcut. Existing F01/F02 recipes remain reproducible; reversing to them does not qualify their held geometry. Scalar report tolerance remains 1e-9 m absolute + 1e-12 relative, with no tolerance on integer geometry, paths, bytes, counts or hashes.

[Cumulative feature overlay](evidence/DLVA-F03-two-reference-rhone-feature-overlay.zip): **83,919 bytes**, SHA-256 `f00021efca3f7b93f390e6d75e3f43a4a074293f225b5e40d73882ed71b8e3c6`. Result feature SHA-256: `5b3bf2241d6fa53228a60a19d13ddfb33faf91506d0e1f16cda31406f91b78d6`; manifest: `932112e7c575fef5831515e0d37a85b8c1d580b6429a89178ce9e0d4c0184cbf`; incremental delta: `5c186809c6dca96b6ff3bca23cfb670eb172abc9b904ab38b00e2a7563c027b6`.

**The full feature ZIP includes F01–F03 and applies once to exact C06**, manifest `5c34e7199f4f86cde897b060c3edcd51acaeff973012b232b811836c40a2ced1`, terrain delivery `b3cdae8ecab3286646d4af6c2730234249730cc6`. Do not stack it with F01/F02, apply directly to main, or blindly combine it with C07. The incremental F03 delta requires exact F02. Qualified published source remains main `61422607177de62a4ea4b076778196146d21be43`, Edition 2026.10.30.3, with native/current download unchanged.

```sh
python -B regional-maps/old-world-feature-v1/candidate.py build --parent /new/exact-F02 --spec regional-maps/old-world-feature-v1/increments/F03-two-reference-rhone/inputs/sources.json --candidate /new/external-F03
python -B regional-maps/old-world-feature-v1/candidate.py verify --parent /new/exact-F02 --spec regional-maps/old-world-feature-v1/increments/F03-two-reference-rhone/inputs/sources.json --candidate /new/external-F03
python -B regional-maps/old-world-feature-v1/verify_f03_delivery.py --terrain-control /new/exact-C06
python -B -m unittest discover -s regional-maps/old-world-feature-v1/tests -v
```

Use a hydrated exact source checkout and task-local dependencies. Swiss source/terms and preserved independent Library review remain linked from [F02](../F02-upper-rhone-swiss/README.md). No game/editor/cache execution, installation, main merge/push, political/religious change, region redesign, Americas work or environment-setting change occurred. Castile remains unverified. PR11's denied expanded metadata update remains pending explicit approval; Library prepared upload remains paused after HTTP401. No retry or alternative route for either action occurs here.
