# Compatibility

The [installer](INSTALL.md) follows the published alpha, currently [a23](https://github.com/uneasymusings/dj-library-tool/releases/tag/v0.1.0a23). The [source build](INSTALL.md#development-build) also includes smart playlists, edit comparison, gig snapshots and USB transfers.

| Workflow | What to expect |
| --- | --- |
| Scan and match | The local browser and CLI use files on your computer. Import tracklists or CSVs. A Spotify CSV is a snapshot. |
| [Public demo](https://uneasymusings.github.io/dj-library-tool/preview/) | Five short set excerpts, sample ownership and illustrative BPM and key. No audio or access to your drives. |
| Smart playlists | Rules use existing tags, annotations or imported analysis. A BPM range skips tracks with unknown tempo. Free-form prompts can use an installed Ollama model. |
| Listen and compare | The local browser verifies file contents before playback. Codec support depends on the browser. Use the CLI for files over 192 MiB. |
| Native rekordbox controls | macOS only. The app must be open with the required permissions. Follow the selection prompts and check the playlist in rekordbox. |
| File backup | Copy a mounted library to an empty destination or resume a matching partial copy. Formatting and partitioning stay unchanged. |
| Merge | Add audio and portable M3U8 playlists. Existing native databases stay in place. Import into rekordbox and use its export for native browsing. |
| Verify exports | A full check reads audio hashes and can check playlist order on classic Device Library. Quick inventory only checks sizes. Verify OneLibrary order on the player. |
| Serato | [Prepare working copies](DJ_DELIVERY.md) and complete native import, analysis and export in the app. |

## Evidence and limits

[CI](https://github.com/uneasymusings/dj-library-tool/actions/workflows/quality.yml) covers Linux, macOS and Windows on Python 3.12 and 3.13. Tests use fixtures for devices and external services. Recognition and online listings depend on third-party availability. See [privacy and permissions](../SECURITY.md).

An [earlier physical trial](https://github.com/uneasymusings/dj-library-tool/blob/0e2704afee45a849f0552a80b8626eaa72fb84e3/docs/STATUS.md#L140-L147) with rekordbox 7.2.19 and an existing FAT32 library confirmed all 28 playlist entries in order and matched their audio hashes. That trial predates the two-drive workflow. Check cue points and playback on the intended player before relying on either stick.

[How to test](VALIDATION.md) · [Release history](../CHANGELOG.md)
