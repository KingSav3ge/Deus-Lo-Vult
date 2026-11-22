# Installed change replay, 2026-11-22 through 07:31 UTC

Two independently selectable lanes reproduce changes already verified on the installed Summer 1180 build:

- `captions`: Burgos and Florence, in both region name tables. These inputs continue directly from the previous packet's Antioch output.
- `art`: two city-card routes and three original TGAs (Northern European city, Southern European city, Brittany NE Bodyguard information). This lane starts from the exact cultures descriptor after the Middle Eastern town card. It does not recreate that earlier card or any missing historical input.

```text
python -I -S -B replay.py forward DATA_ROOT --lane captions
python -I -S -B replay.py reverse DATA_ROOT --lane art
```

Verification is read-only by default. Optional `--out OFFLINE-NAME` creates new packet-local scratch. Reverse verifies the added images and returns absent-path declarations without deleting them. This is not an installer, full source sync, native test, or release. No vendor asset or save is included.
