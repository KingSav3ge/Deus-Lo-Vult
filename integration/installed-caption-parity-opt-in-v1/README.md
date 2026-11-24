# Installed caption parity opt-in

This is the sparse history for 42 previously installed caption updates.
Each of the generic and English routes has 66 anchored rows and its own
full-file size and SHA-256 at every step. The evidence covers only the
named UTF-16LE operands and their line and byte coordinates. It carries
no whole caption table.

Reviewed against Main `6da313a841f0041e902dcc9595349ea8ae6d7a8a`.
Both locale routes are absent from Main's selected input and provider
manifests. This tool takes two explicit paths. The default exporter
does not load it or replace either locale.

| Explicit input | Forward start bytes | Inverse start bytes |
| --- | ---: | ---: |
| Generic | 488,750 | 488,464 |
| English | 488,620 | 488,334 |

The embedded evidence is the original 34,386-byte sparse record, SHA-256
`b5c2c1af6e78c312de7d666c09acefa684444c153a351820d2cb2c72f99d8fe7`.
For each locale and step the tool checks the pinned whole file, finds the
unique anchored brace key on its expected line, verifies the complete
caption and exact UTF-16LE operand at its byte offset, and verifies the
resulting whole-file pin before moving on. It repeats the verification
in the opposite direction in memory to prove the round trip. Existing
BOM, line endings, caption padding and unrelated bytes are preserved.

## Run

On the MSI, point to the exact terminal tables for the default
read-only check. A changed or exchanged input fails the check.

```sh
python -B replay.py --generic GENERIC_TERMINAL --english ENGLISH_TERMINAL --direction inverse
```

Use `--direction forward` with both pinned earliest inputs. To retain a
successful result, optionally pass `--output-new ABSENT_SCRATCH_DIRECTORY`
outside the install. The new files are `generic.txt` and `english.txt`.
The program does not overwrite its inputs or make an installed change.

Run `python -B test_replay.py -v` to verify the parser and genuine
metadata pins without acquiring either game table. The original MSI
evidence reports a successful real-byte forward and inverse. The new
CLI was exercised on synthetic tables in cloud scratch and can be run
separately on the exact MSI bytes. No native execution or launch is
part of the source review.
