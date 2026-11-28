# Imperial quarterly cadence replay

This isolated component is based on selected source36 Main
`f95ae9889f9b9ff943c17a49fd84b83854045b2a`. It changes the unique Imperial
header from `timescale 0.50` to `timescale 0.25` and appends
`turns_per_year 4` and `seasons spring summer autumn winter` in that order.
The start and end date lines and the rest of the scene are copied exactly.
In particular the source token is still `start_date 1180 summer`. The
operator separately observed the engine opening in spring. This patch does
not encode a day or qualify global aging, timers, or chronology.

The component has no default caller. Forward and inverse both verify the
complete selected scene, the unique atom, the exact result, and the round
trip. By default it reports without writing. An optional new scratch file
must be outside the input tree. To reverse a staged postimage, put that file
at the same fixed scene-relative path in a separate scratch root and use
`--inverse`.

```sh
python3 -B replay.py --source-root /path/to/exact/dlva
python3 -B replay.py --source-root /path/to/scratch-postimage --inverse
python3 -B -m unittest -v test_replay
```

## End Turn runtime delta

The release opt-in admits two exact historical providers for this narrow edit.
They remain outside the selected source36 inputs. The current default exporter
only consumes the selected map and its own explicit terrain recipe, so this
component stages its two files independently.

| Provider path relative to the repository | Target relative to the DLVA mod |
| --- | --- |
| `data/text/strat.txt` | `data/text/strat.txt` |
| `runtime-overlay/files/data/text/english/strat.txt` | `data/text/english/strat.txt` |

Both provider bodies are 191,458-byte UTF-16LE with BOM, Git blob
`86d4c9b55d4fcd6213369c454bd5a76873da5fc5` and SHA-256
`f078370f398688b6245bafb36b8395d949b8f41226eca3a4dc63a3199e55a5ae`.
Both outputs are 191,432 bytes at SHA-256
`9792b9704bb3ed33c947a1faef38425311a67f17c22f0098da6ebcb5f235fd51`.
Only the value of `{SMT_END_TURN}` changes from `Pass Time: Six Months`
to `End Turn`. The tools and the patch carry only the scoped recipes, tests
and notes.

For source-only review, omit `--output-new`. To assemble and independently
reverse the two-file delta, provide disjoint scratch directories that do not
exist yet. The forward command reads only the two provider paths listed
above and the inverse expects the two projected files at the mod targets.

```sh
python3 -B end_turn.py --provider-root /path/to/exact/dlva \
  --output-new /path/to/scratch/end-turn-delta
python3 -B end_turn.py --provider-root /path/to/scratch/end-turn-delta --inverse \
  --output-new /path/to/scratch/end-turn-inverse
python3 -B -m unittest -v test_replay test_end_turn
```

The output root contains a mod-relative `data/` directory for later review.
This command stages scratch output only. The default source export,
historical root and overlay providers, game installation, scene cadence
inputs, and both canonical manifests stay intact.

The historical repositories, Editing, Plan30 and campaign descriptions
are outside this component.

## Full source export with opt-in runtime deltas

The wrapper calls the existing canonical source exporter. With no flags it
produces the same file set and bytes, including the original export receipt.
Existing standalone cadence and End Turn commands also remain available.

```sh
python3 -B export.py --root /path/to/dlva --output-new /scratch/normal-export
python3 -B export.py --root /path/to/dlva --output-new /scratch/quarterly-export \
  --cadence --end-turn --picker-v2 --jerusalem
python3 -B export.py --root /path/to/dlva --output-new /scratch/exact-originals \
  --reverse-export /scratch/quarterly-export --cadence --end-turn --picker-v2 --jerusalem
```

The flags independently opt in to the cadence scene, End Turn pair, and v2
picker pair. `--jerusalem` requires `--picker-v2`. Enabled outputs live under
`runtime-delta/` relative to one DLVA mod. `QUARTERLY-OPT-IN.json` records the
exact source and projected signatures. The inverse checks the same selection
and each staged postimage against the source witnesses, then emits the
restored files in a separate sparse mod-relative tree.

Both picker providers are the selected source36
`data/text/campaign_descriptions.txt` and `data/text/english/campaign_descriptions.txt`
under `authoring/current-source36/`. They are Git blob
`d85737dfa2b4a3d2f64c0856be984e00a78107bf` and match the unchanged source
receipts supplied by Systems. The source mirror SHA-256 is
`fe5b3075b65378f7fde376e917390f9b09e30a1548a315743bf8d0046d166719`.
The v2 and Jerusalem stages pin the intermediate
`8bb165e9b99a471b397bb5774b4ca9bbee4c113f5055d5efe25110b0ff5ad62c` and final
`d48bc868110c655d56a29bd3aee75cef1509873466f81760b296263efb18ed93` hashes.
The checked-in span receipt carries 28 exact v2 replacements and four exact
Jerusalem replacements. No whole picker, strat, or scene bodies are included.

The prior MSI B9/B10 evidence covers the Spring opening, reviewed neutral
Castile, England, Poland and Ayyubids wording, and the first Ayyubid turn.
Jerusalem menu visibility remains unverified. B2–B4 separately covered
four turns to the next spring, one-turn militia recruiting, and a
current-quarter save/reload. These observations do not qualify legacy
saves, an exact civil day, all timer families, or the pre-existing
Byzantine collapse. This wrapper consumes the authoring evidence only,
including its separate Poland preimage, and performs no native check.
