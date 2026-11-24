# Main Iberia opening ownership replay

The opt-in replays Granada #778, Málaga #120 and Almería #118 as a pair, then Vitoria #849. It reads Main `8a2cfd60268db90beb4c51dd726c4ddcfddd0c33`, tree `1a41e277c12237820d31b7118f3cdf5ba18b1a9b`. Main's Imperial scene differs from the approved legacy replay input only in the nonplayable selection key and faction header for `independents`. The replay keeps both Main keys. It also keeps Main's selected Byzantine Adrianos record and the existing default exporter.

| Main Imperial source step | Bytes | SHA-256 |
| --- | ---: | --- |
| Selected input and full inverse | 536,304 | `9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5` |
| Granada | 536,304 | `81db942f74a6e0a6fb25c5284c9647e6d522ff324dda2151a1c996447bd402d1` |
| Málaga and Almería | 536,262 | `dfd20641f27a79f098b43618882f53641278b5744eede3ce31afafafc023b69d` |
| Vitoria | 536,262 | `9891f7b24b295ab4d4a913f9a830e6ffd1f21187d503e069b0938fb3e3c9dfcf` |

Granada, Málaga and Almería move to the existing Almohads section with their original companies. The approved pair removes the `sub_faction almohads,` prefix from just those two resident records and changes Almería's `A_id` to `Miswar`. Granada preserves Jalaf's exact original record. Vitoria moves to Navarre with the existing Alvaro and his intact company. Each stage uses checked full-record cuts and verifies its own exact inverse. The final reverse transaction restores the complete Main input. Whole-scene and fragment guards reject stale or reordered inputs.

The unmodified Main scene reader checks all 93 slots, 1,613 settlements, 1,616 character headers and 1,628 unit records at all three steps. It sees exactly two fewer typed subfaction references after the paired stage. It requires the original crosswalk, applying the exact Vitoria owner expectation in memory only for the pinned terminal scene. Baza, Benta, Valencia and Pamplona remain as in Main. The source checks require one each of `almohads`, `navarre`, and `independents`, as well as the actual 336,952-byte name pool with SHA-256 `0ded65370a5172bf36467500e3c92b44051a502ebbabd910e10a0c1fd9fa680c`. It contains standalone `Miswar` under Almohads and `Alvaro` under Navarre. The intake relay omitted characters from the pool hash, so the recipe uses the hash read directly from the exact Git blob.

## Reproduce

```sh
python3 -B replay.py --repo EXACT_LOCAL_GIT_REPOSITORY --scenario imperial-summer-1180
DLVA_IBERIA_REPO=EXACT_LOCAL_GIT_REPOSITORY \
  DLVA_IBERIA_TERRAIN=EXACT_LOCAL_MAIN_MAP_GROUND_TYPES \
  python3 -B test_replay.py -v
```

The runner outputs a receipt only. Integration can call `review(read_inputs(repo), scenario=SCENARIO)` in a disposable process to reproduce the candidate in memory. For the exact inverse use `replay(candidate, inverse=True)`. Normal replay and focused checks use current Main. The terrain regression uses a locally hydrated Main body and skips if that path is omitted. The separate historical provenance witness runs only with `DLVA_IBERIA_VERIFY_LEGACY=1` and requires object `f1f8eaf7da8433f71e83235537598c4122d65967` already in the local object store. The normal replay and default export do not read that object.

For independent default-export comparison, export the hydrated base and the source with this recipe present to distinct scratch directories. Compare path sets and file SHA-256s. The recipe is deliberately unlisted in the selected-input manifest, and the default exporter still selects the original Imperial scene and the existing Guadalcanal terrain delta. No chosen scene body, stock asset or runtime output is part of this handoff.

These pins refer to Main source. The prior verified playable install has a separate MSI scene and receipt. No new native check or playable Navarre qualification follows from this source replay. Málaga militia stays parked. Integration owns any admission or publication.
