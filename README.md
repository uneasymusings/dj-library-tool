# djlib

Check a DJ tracklist against the music on your computer. Find the exact edits you own, copy the missing titles and build a crate in set order.

[**Try the Four Tet demo**](https://uneasymusings.github.io/dj-library-tool/preview/) · [Filter by BPM](https://uneasymusings.github.io/dj-library-tool/preview/#/smart-playlist) · [Install](#install) · [USB and smart playlists](#development-build)

[![Four Tet sample tracklist. Four matches, two missing tracks and two other mixes. Open the interactive demo.](docs/images/four-tet.png)](https://uneasymusings.github.io/dj-library-tool/preview/)

Track 7 calls for the **Hamdi Edit** of Coki’s *Goblin*. The sample library has the original. djlib flags the difference and leaves it out of the [four-track crate](https://uneasymusings.github.io/dj-library-tool/preview/#/collections/collection_5356ed2eac8d4027b4c0b5406a1842c6). The demo uses sample ownership, BPM and key.

## Install

For the [published alpha (a23)](https://github.com/uneasymusings/dj-library-tool/releases/tag/v0.1.0a23), open Terminal on macOS or Linux and run

```sh
curl -LsSf https://raw.githubusercontent.com/uneasymusings/dj-library-tool/main/install.sh | DJLIB_PLUGIN=0 sh
```

Choose a small music folder for your first scan. djlib indexes the files in place. The installer sets up uv and can install missing media helpers through Homebrew. This command skips assistant plugins.

[Windows and manual setup](docs/INSTALL.md) · [Read the installer](install.sh) · [Troubleshooting](docs/TROUBLESHOOTING.md)

## From tracklist to crate

1. Run `djlib ui` and choose **Import playlist or tracklist**.
2. Paste one `Artist - Title (Mix)` per line or select a playlist CSV. Preview the selection and choose **Check against my music**.
3. Review other mixes, copy the missing titles and build your crate. On macOS, send it to rekordbox and check the exported USB. Test playback on your player before the gig.

Prefer the terminal? [Watch the 15-second walkthrough](https://github.com/uneasymusings/dj-library-tool/releases/download/v0.1.0a22/gray-demo-four-tet.mp4) or [browse five example sets](docs/images/demo/README.md#watch-the-walkthroughs).

```sh
djlib set paste --no-rekordbox
djlib crate last
```

## Development build

The current source includes features beyond a23. [Run it in a separate workspace](docs/INSTALL.md#development-build).

| Before a gig | What to try |
| --- | --- |
| Choose the right edit | [Compare two files](docs/GIG_PREP.md#browser-workflow-in-the-development-build) and save your picks to a separate crate. |
| Build a warm-up | In **Crates → Make a smart playlist**, try “20 house tracks from 118 to 126 BPM, sorted by BPM”. [Check the filters](docs/QUICKSTART.md#build-a-smart-playlist) before saving. Only tracks with known BPM qualify. |
| Back up or combine USBs | [Preview a copy or merge](docs/QUICKSTART.md#copy-or-merge-a-usb-library). Copy preserves the file layout. Merge reuses identical audio and creates portable M3U8 playlists. Export through rekordbox for native player browsing. |
| Check both sticks | [Freeze a gig](docs/GIG_PREP.md) and compare both exports to the same track order and file fingerprints. |

[Compatibility](docs/STATUS.md) · [Privacy and permissions](SECURITY.md) · [Report a problem](https://github.com/uneasymusings/dj-library-tool/issues/new?template=first-crate.yml) · [Contribute](CONTRIBUTING.md) · [CI](https://github.com/uneasymusings/dj-library-tool/actions/workflows/quality.yml) · [Changelog](CHANGELOG.md)

[MIT licensed](LICENSE). Use music you have rights to. Independent of AlphaTheta and rekordbox.
