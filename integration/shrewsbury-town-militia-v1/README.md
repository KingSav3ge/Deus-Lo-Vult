# Shrewsbury starts with Town Militia

This source-only replay binds Main `eaf02f077189240b3d8da8463a00b689cabe9848` and replaces the one Peasants token in Roger's English starter at (2288, 1147). It preserves every other scene byte in its corresponding profile. No default exporter uses the recipe automatically. The native acceptance and permanent readback remain separate.

| Profile | Exact input | Exact output | Offset / line |
|---|---|---|---|
| `authoring` | 536304 bytes, SHA-256 `9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5` | 536308 bytes, SHA-256 `323ed645a1ecb853c24a3992ba1931c5b1bc759d6d7bb461490e174d21553ae0` | 42195 / 2877 |
| `authoring-after-leicester` | 536308 bytes, SHA-256 `6c845c796b4242b4d03882f80425bbeb9fe20fff81a560885798ee6a4c1e2d0b` | 536312 bytes, SHA-256 `50aaf1be0f9d196a83c360ad85b3c55c46a359a3637e83e4e3ecf6054d6544a2` | 42199 / 2877 |
| `runtime` | 536935 bytes, SHA-256 `562fa5322c75fdd6dd0f4664f484c78cd429ac1917129780fa7337ae1517dd68` | 536939 bytes, SHA-256 `1523cc952bf984996dd92a6285cad085c5f28c8b5c5dcced4a4f0b97e9af486e` | 42377 / 2881 |

Canonical source Git blob is `f2b245714d03fb0310b1bed18e5b16fcb7c31ef5`, with result `7f8afc1ace508510af62dcf716805b8bc5d9d993`. The explicit Leicester-then-Shrewsbury result is `ce30f0b9a528341566718399a649231327d377e9`. Both authoring paths were independently inverted to their own inputs. Runtime pins are from the coordinator's local preflight. The recipe does not verify runtime providers or qualify the native campaign by itself.

Run `python -B replay.py EXACT_CANONICAL_SCENE --profile authoring --output-new NEW_SCRATCH`. For a reviewed source composition, supply the exact Leicester source result and `--profile authoring-after-leicester`. To invert, use the same profile with `--inverse` and a new scratch output. To run the source tests, set `SHREWSBURY_SOURCE_TEST` to the exact Main scene and `SHREWSBURY_LEICESTER_SOURCE_TEST` to the exact authoring result of the prior Leicester recipe.
