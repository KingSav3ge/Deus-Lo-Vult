# M2EX Studio: protect signed heightmaps

The Windows Studio edits the legacy TGA, not the signed HGT. When both files exist, saving only the TGA can cause M2EX to select it instead of the HGT. This patch refuses such a save during planning and again immediately before applying the save. It leaves legacy-only projects and non-height edits available. It does not add signed-height editing or change the playable data.

Apply the adjacent patch from the root of the separate M2EX Studio checkout, only when the editor is closed and `m2studio/edit/save.py` matches the original hash. Run `git -c core.autocrlf=false apply --check <patch>` first, then the same command without `--check`. Reverse with `git -c core.autocrlf=false apply -R <patch>` only against the exact patched file.

- Original SHA-256: `76a3c57a302b482e4d99500332acff63af91dbd050bc865d9b45ec0daaf8e092`
- With guard SHA-256: `4b028265a844872abefc82e5ab95d34112940386ac4165c0f2a9049250ed200b`

Validated with Studio's packaged Python: legacy-only save, paired-height refusal before cache/history writes, unchanged non-height save, and signed sibling introduced after preview. The patch applied and reversed byte-for-byte. No game launch is needed for this tool change.
