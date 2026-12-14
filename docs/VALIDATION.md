# Validation guide

Use a separate [development workspace](INSTALL.md#development-build), a few tracks you can identify by ear and spare drives. Record the commit, operating system and DJ software version with your results.

## Automated checks

Install uv, Node, FFmpeg and ffprobe. From the checkout on Python 3.12, run

```sh
uv sync --locked --python 3.12 --extra download --extra recognize
uv run --locked ruff check src scripts tests
uv run --locked ruff format --check src scripts tests
uv run --locked python scripts/showcase/build_preview.py --check
uv run --locked pytest -q
uv run --locked python scripts/check_recognition.py
uv build
uv run --locked python scripts/check_distribution.py
uv run --locked python scripts/release_artifacts.py
```

[CI](../.github/workflows/quality.yml) also runs on Python 3.13 without the recognition extra. Check skipped tests for missing dependencies. [Find tests by workflow](COVERAGE.md).

## First crate

1. Open the [sample set](https://uneasymusings.github.io/dj-library-tool/preview/). Expect four exact matches, two other mixes and two missing tracks. Filter to other mixes. The original *Goblin* stays out of the crate.
2. Sort the crate both ways. *Flight FM* has no sample tempo and stays last in both sorts. Restore crate order and confirm it returns to second place.
3. In the local app, scan a test folder. Request a version you have, a different edit and a missing title. Check each result, audition the alternate and save a separate crate. Reopen both crates.
4. Make a smart playlist with known BPM bounds. Include tracks on the bounds and one with no tempo. Check the saved order against the preview.

## USB and player checks

- **Copy.** Preview a backup to an empty test volume. Verify the source and destination labels, file list and space. Confirm the copy, then compare relative paths and file hashes. A second preview should reuse completed files.
- **Merge.** Use a populated test destination. Include one renamed but byte-identical file and one different mix. Check that both mixes survive and the repeated entries in the M3U8 playlist play in sequence. Compare the original destination databases before and after.
- **Two exports.** Freeze a gig. Export each stick through rekordbox. Run a full check against the snapshot. Try one deliberately incomplete test export to confirm the affected track and drive appear in the report.
- **Playback.** Eject cleanly. On the intended player, load both sticks separately. Check playlist order, the first and last tracks, a transition, a hot cue and a loop. Note the player model, firmware and library format. Check OneLibrary order manually.

For Serato, follow the [native delivery guide](DJ_DELIVERY.md). For release checks, follow [Contributing](../CONTRIBUTING.md). [Historical trial logs](https://github.com/uneasymusings/dj-library-tool/blob/0e2704afee45a849f0552a80b8626eaa72fb84e3/docs/VALIDATION.md) remain available by commit.
