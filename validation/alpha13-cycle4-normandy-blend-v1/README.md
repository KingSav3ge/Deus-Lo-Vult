# Normandy one-node height fallback

Map’s Cycle 4 review uses Alpha 1.3 commit `15c717beca42acafc4f2a7b1f1126d73d89587dd`, tree `7b040f183e1e13959ffb4ef2cbceb5252ef4d768`. Integration owns candidate admission. This routine returns one four-byte HGT operation or keeps A. It takes a bounded JSON observation and prints JSON. The staged whole-map A/R comparison remains held.

## Selection rule and result

The only target is raw bottom-left high-grid node `(4663,2182)`, top-origin `(4663,898)`, byte offset `59377788`. The prior staged observation puts it on the shared edge of authored Normandy land tiles `(2331,1090)` and `(2331,1091)`. The known A word is `01e843c1` (−12.244141578674316) and the full R word is `49321542` (+37.29910659790039). These are the prior witness values. The neighboring heights in tests are synthetic. [Prior Cycle 2 witness](../alpha11-cycle2-height-risk-v1/README.md).

1. Require the two incident tiles to share ordinary authored land. Keep A if a one-tile halo reaches authored water, a town or port marker, or a nonempty feature. Keep A if any of the eight immediate neighboring A heights is nonpositive.
2. Choose the farthest positive float32 toward R within the neighboring A height range. Limit it on each adjacent edge to the A step, `abs(candidate − neighbor) ≤ abs(A − neighbor)`. This applies to the four cardinal and four diagonal neighbors. Round the upper bound inward when necessary and check the resulting per-edge steps. Keep A if the interval is empty.
3. Return only the centre word and its exact inverse. The eight other heights stay at their A values. All coast signs remain A because the only eligible edit is the interior shared edge. This is an offline step limit on the supplied grid, with units encoded by the inputs.

In the uneven synthetic window, direct R would steepen the edge to the height-8 neighbor from `20.2441416` to `29.2991066`. The fallback chooses `28.244140625` (`00f4e141`), keeping every adjacent step at or below A and reducing the maximum local step from `62.2441416` to `21.7558594`. Another fixture accepts the exact R word when it falls inside the bounds. A clipped HGT value leaves a residual mismatch with the shared TGA at that node. Treat it as a candidate hypothesis until the actual compiled height response is measured. The tool generates no HGT or TGA file.

## Bounded receiver input

```text
python -I -B normandy_blend.py <normandy-window.json>
python -B -m unittest -v test_normandy_blend.py
```

The test module has a portable `window()` fixture with the complete schema. For a real offline readback, the authorized operator first verifies the full input hashes in `PINS`. Use `evidence: staged_a_readback` and include those exact pins in `input_sha256`. Record the qualified reader and root in the original receipt. The tool compares supplied pin fields. Independent provenance of those values stays with the receiver.

| Field | Exact slice or value |
| --- | --- |
| `schema` | `dlva-normandy-blend-window/1` |
| `node_bottom_xy` / `r_at_node_hex` | `[4663,2182]` / exact float32 word from full R at that coordinate |
| `high_window_bottom_left` / `a_heights_hex` | `[4662,2181]` / 3×3 A words, high x `4662–4664`, y `2181–2183`, raw little-endian float32 hex |
| `tile_halo_bottom_left` / `regions_rgb` / `features_rgb` | `[2330,1089]` / independent 3×4 tile windows, x `2330–2332`, y `1089–1092`, RGB triples |

For every grid, rows increase bottom-to-top and columns increase west-to-east. The receiver should report any discrepancy at the known A or R node. The math test ran with synthetic windows only. The pinned full A/R height inputs and current mask remain unavailable on this authoring executor, so the real four-byte candidate and its whole-file hash are pending.

## Town and port support limits

The per-edge bound can be reused as a local guard. A town or port needs its own measured support. Town geometry can depend on actual model footprint and interpolation. Port geometry additionally depends on the authored shore, water clearance and access across the harbour entrance. The 12-tile exclusion is a protective check for this one inland edit. It does not establish a universal footprint or engine slope limit.

The later executable measurement must bind the actual M2EX executable, loaded modules and effective configuration by hash, and prove that a cold A control finished in its own cache and save scope. Use a compatible read-only geometry or cache measurement to capture the same registered height node and eight neighboring heights from A and the candidate, including units, origin and vertical transform. For a later authored-support assessment also record the compiled platform corners and adjoining land approach, or the compiled port-to-water edge and navigable clearance. Keep marker coordinates fixed. Rouen town’s four high-grid corners are `(4716,2182)`, `(4718,2182)`, `(4716,2184)` and `(4718,2184)`. The previously identified Canterbury and Rouen port shared edges are `(4714,2225)` and `(4694,2185)`. The executable must demonstrate actual contact and access at those locations before extending this rule to them. An open-file trace or overall cache hash cannot supply these measurements. [Prior native comparison controls](../alpha11-cycle2-height-risk-v1/README.md).

The eight tests exercise clipping, exact R, unchanged neighbors, exact four-byte inverse, coast and marker preservation, features, infeasible windows and pin or witness refusal. All production inputs, native activation and region edits remain held.
