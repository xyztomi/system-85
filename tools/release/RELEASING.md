# Releasing SYSTEM 85

Keep the NOVA archive names and the `name` identifier in `NOVA-MANIFEST.json` for compatibility. The `project` field identifies SYSTEM 85 builds. Older manifests without it are displayed as NOVA.

Version numbers follow semantic versioning: `MAJOR.MINOR.PATCH`, with pre-releases like `0.9.0-dev`
or `1.0.0-rc.1`. Raise `--api-level` whenever the payload needs a newer loader on the camera
(the integer `loader_api_level` in `NOVA-MANIFEST.json`), and mention it in the changelog.

## 1. Build
- [ ] From `developer/`, run `CARD=1 ./build.sh` for the dual-firmware release. Check that
      `out/card/` contains `GX80LDR.BIN`, `NOVA12.BIN` and `NOVA13.BIN`.
- [ ] Collect `NOVALUTS.BIN`, `THEME2UI.BIN`, `THEMEDCW.BIN` and optional `NOVALANG.BIN`.
      See [card data files](../../developer/DEVELOPERS.md#7-card-data-files) for sources.
      Set `DATA_DIR` to the absolute path of this folder.
- [ ] Test the build on a real camera, including cold start, hold-MENU classic menu, S9 menu, a LUT from `LUTS\`,
      4K 24.00p and open-gate recording on a V60 card, webcam mode, DISP-at-power-on skip,
      start with the card removed (stock).
- [ ] Update with an existing `NOVA.CFG` from the previous release: settings still load.

## 2. Tests
- [ ] From the repository root, run `make setup-spring` once before `make typecheck` and `make check`. Use `make test-packaging` for a focused rerun.
- [ ] Check the packaged Mac README instructions against the launcher messages for both apps.
      The archive tests cover Intel and Apple Silicon with simulated signing and quarantine tools.
      Record real Mac app launches separately.

## 3. Package

Run these commands from `tools/release/`. Replace the version, API level and UTC timestamp with release values.
- [ ] Update `CHANGELOG.md` (move items from Unreleased, set the date, api level).
- [ ] Build the archive (fixed build date makes it reproducible):
      ```
      python3 make_release.py ../../developer/out/card "$DATA_DIR" \
          --version X.Y.Z --api-level N --build-date YYYY-MM-DDTHH:MM:SSZ --out out
      ```
      Add `--include-luts` to ship sample LUTs, `--extra FILE` for per-language files.
- [ ] Note the printed SHA-256 (also in `out/NOVA-X.Y.Z.zip.sha256`).
- [ ] Rebuild once more with the same arguments and confirm the identical SHA-256.
- [ ] `python3 nova_card.py verify out/NOVA-X.Y.Z.zip`
- [ ] `python3 nova_card.py install out/NOVA-X.Y.Z.zip <real card>`, then `status`, then boot the camera.
- [ ] Unpack the zip by hand onto a second card and boot it (the manual path must work too).

## 4. Tag
- [ ] Commit the changelog and tag `vX.Y.Z` (signed tag if possible) on the commit the build came from.
- [ ] Record the tag, the build command and the SHA-256 in the release notes.

## 5. Publish
- [ ] Upload `NOVA-X.Y.Z.zip`, `NOVA-X.Y.Z.zip.sha256`, `nova_card.py` and `../../README.md`.
- [ ] Put the SHA-256 in the release notes and the changelog, so users can compare it.
- [ ] Build and publish the installers that carry this release following [developer/INSTALLER.md §15](../../developer/INSTALLER.md#15-releasing-the-installers) (four archives + `SHA256SUMS`).
- [ ] Link the [installation guide](../../docs/installation-first-time.md) in the announcement.
