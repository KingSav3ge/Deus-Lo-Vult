# England opening garrison parity

This opt-in successor stages a selected-source scene and the corresponding four-turn projection from Main `11e81c1e1e94a0bfbe1a2f85f900a195152ee3a3`. Main's plain export still copies the selected Imperial scene. The existing nine-file selection calls the quarterly producer for its Imperial output and that producer only changes the header. Both currently contain two Peasants companies and zero Town Militia at each of these three armies.

| Holding | Existing England commander | Company replaced | Company count |
| --- | --- | ---: | ---: |
| London #25, `London_Province` | Henry of Normandy, age 47, (2330,1127) | 7 | 7 |
| York #14, `Yorkshire_Province` | Roger, age 30, (2302,1168) | 2 | 2 |
| Rouen #55, `Normandy_Province` | Henry, age 30, (2358,1091) | 2 | 2 |

Each edit swaps the second `Peasants` token for `Town Militia`. The retained first company and its slot stay the same. The three replacements retain `exp 0 armour 0 weapon_lvl 0`. The exact diffs change no other scene bytes, unit definitions, assets or recruitment. The source header retains `start_date 1180 summer`. The quarterly projection retains `timescale 0.25`, `turns_per_year 4` and `seasons spring summer autumn winter`.

The reviewed York post-Chur assignment `0a5036d4d923d58be8afd7b6fe949cadcde367a1100386488a41d93669ba7fc0` was the Rouen preimage. The Rouen postimage `8fb8375271dfae03ffb5a4227f51ebec75ad4bf2fc8569a11c2761621e488706` was the London preimage. The London handoff records the initial all-three postimage `84600c7aa8f29bf5e36e34980ead516850256d3088b09c477c107ff13bd54920`. The three assignments match the coordinator's installed-scope observations and the prior readback at `ed2737edf932710e35401e9a7f13b01ed0492ec87106d3500ca6b3a751179d80`. Their exact historical records are linked below. The November 10 England20 experiment records a separate older Peasants endowment and supplies no company substitutions here.

- [York company handoff](https://chatgpt.com/api/library/files/libfile_fde3_f-719d5984e0f08191a9741bd6c9ab444b_6e81b2cc0e688191a916b233f7c00954/download)
- [Rouen company handoff](https://chatgpt.com/api/library/files/libfile_fde3_f-d6c395f94e308191bc4dca16fcef03ed_6e81b2cc0e688191a916b233f7c00954/download)
- [London company and provider handoff](https://chatgpt.com/api/library/files/libfile_fde3_f-7c79612d4d68819196dad0e58fd2b89e_6e81b2cc0e688191a916b233f7c00954/download)
- [Main's quarterly and Ayyubid selection](https://github.com/KingSav3ge/Deus-Lo-Vult/tree/11e81c1e1e94a0bfbe1a2f85f900a195152ee3a3/integration/quarterly-ayyubids-selection-v1)

## Scratch replay

Run from this directory. `MAIN_ROOT` is a verified checkout or read-only fixture containing the two pinned Main inputs. `FORWARD` and `REVERSE` are absent, disjoint scratch directories.

```sh
DLVA_GARRISON_TEST_ROOT="$MAIN_ROOT" python3 -B -m unittest -v test_replay
python3 -B replay.py --source-root "$MAIN_ROOT"
python3 -B replay.py --source-root "$MAIN_ROOT" --output-new "$FORWARD"
python3 -B replay.py --source-root "$FORWARD" --inverse --output-new "$REVERSE"
```

The selected artifact is under `authoring/current-source36/` and the quarterly artifact is under `quarterly/` at the same mod-relative target. `PINS` in `replay.py` records every input and output. The original selected scene is Git blob `f2b245714d03fb0310b1bed18e5b16fcb7c31ef5`. Its candidate is blob `97552f2c743e11f284b49e8a1ebad26ba3cae6e4`. The existing cadence producer is blob `c247ff6cbb0af7218e9aebd5560ab13be418e9bf`. The replay checks its bytes before invoking it. All nine tests use the exact scene and producer in a two-file scratch fixture. Both replay directions validate the file identities and re-read staged bodies.

The canonical export and historical producer pins remain historical inputs for this successor. Integration can use `replay(body, "quarterly")` on the existing composer's exact Imperial output and `replay(body, "selected")` on the selected profile's exact Imperial input. Promoting the staged selected scene to the default requires a new selected-input receipt and a successor to the pinned historical cadence acceptance. The projected quarterly scene intentionally omits unrelated installed-only changes. It is a reproducible source projection for this three-company scope. Any later live transition needs a fresh exact receiving scene and a separately reviewed sparse transition that preserves its other bytes. Native acceptance belongs to the separately run operator test.
