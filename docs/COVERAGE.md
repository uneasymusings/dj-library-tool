# Finding the right tests

Run `uv run --locked pytest -q` from the checkout. To focus on one workflow, append one or more paths from this table.

| Change | Tests | Check |
| --- | --- | --- |
| Tracklists and CSVs | [Playlist import](../tests/test_playlist_workflow.py), [matching](../tests/test_source_matching.py) | Row selection, ordering and alternate versions |
| Local browser | [Browser prep](../tests/test_browser_prep.py), [review page](../tests/test_review_page.py) | Folder access, audio, crate decisions and confirmation |
| Public demo | [Preview](../tests/test_public_preview.py), [browser controls](../tests/playlist_ui.cjs) | Deep links, search, read-only requests and BPM ordering |
| Smart playlists | [Rules](../tests/test_smart_playlists.py), [gig workflow](../tests/test_gig_workflows.py) | Filters, ordering, saved selections and snapshots |
| Device Library | [Parser](../tests/test_rekordbox_pdb.py), [export](../tests/test_usb_check.py), [two sticks](../tests/test_usb_batch_check.py) | Track order, changed audio and partial results |
| USB copy and merge | [Transfers](../tests/test_usb_transfer.py) | Conflicts, interrupted writes, duplicate audio and playlist paths |
| Installation | [Installer](../tests/test_installer.py), [wheel](../tests/test_installed_smoke.py), [artifacts](../tests/test_release_artifacts.py) | Startup, bundled resources and release contents |

Install Node to run the browser harnesses. Use the [validation guide](VALIDATION.md) for the manual checks that require real DJ software or a player. Earlier [distribution audits](https://github.com/uneasymusings/dj-library-tool/blob/0e2704afee45a849f0552a80b8626eaa72fb84e3/docs/COVERAGE.md) describe the specific versions tested.
