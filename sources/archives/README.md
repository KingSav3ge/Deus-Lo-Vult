# Supplied Sources.zip

This stores the supplied ZIP as an opaque archive. Its inner mod files have not been validated.

After cloning, retrieve the full ZIP or numbered parts with:

```bash
git lfs install --local
git lfs pull
```

GitHub-generated source archives may contain LFS pointers instead of these large files.
For a split upload, reconstruct the original ZIP in Git Bash or Linux:

```bash
cd sources/archives
cat Sources.zip.part[0-9][0-9][0-9] > Sources.zip
sha256sum -c Sources.zip.sha256
```

For a single-file upload, only the final checksum command is needed.
Parts preserve the ZIP byte for byte; they do not extract or repair files inside it.
