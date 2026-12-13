# djlib · DJ tracklist matcher for rekordbox

[![Tests, quality, and packaging](https://github.com/uneasymusings/dj-library-tool/actions/workflows/quality.yml/badge.svg)](https://github.com/uneasymusings/dj-library-tool/actions/workflows/quality.yml)

**Which tracks do you already own, and are they the right edits?**

Paste a tracklist or import a playlist CSV. djlib checks artist, title and mix against your local files, flags other versions, and builds a crate from matches in set order. Free and open source. Your catalog stays on your computer.

[**Try the Four Tet demo**](https://uneasymusings.github.io/dj-library-tool/preview/) · [Install](#install) · [First crate guide](https://uneasymusings.github.io/dj-library-tool/#install)

Look at track 7. The sample library has Coki’s *Goblin*. The set calls for the *Hamdi Edit*, so djlib flags the other mix and leaves it out. Open the crate to see which four tracks made it.

## From tracklist to crate

Watch the 15-second walkthrough or [open the sample library](https://uneasymusings.github.io/dj-library-tool/preview/).

[![Four Tet terminal walkthrough: check eight tracks, then inspect the four-track crate](docs/images/demo/four-tet.gif)](https://github.com/uneasymusings/dj-library-tool/releases/download/v0.1.0a22/gray-demo-four-tet.mp4)

```bash
djlib set four-tet.txt --name 'Four Tet / Lollapalooza 2024' --no-rekordbox
djlib crate last
```

**8 tracks → 4 owned · 2 other mixes · 2 missing.** Only the four exact matches enter this example crate. [Tracklist](docs/images/demo/four-tet.txt) · [Watch MP4](https://github.com/uneasymusings/dj-library-tool/releases/download/v0.1.0a22/gray-demo-four-tet.mp4)

The clip uses generated audio and illustrative BPM/key, with real CLI output paced for readability. [All five DJ walkthroughs](docs/images/demo/README.md#watch-the-walkthroughs): Avalon Emerson, Ben UFO, Four Tet, Floating Points and Skrillex.

## Install

In Terminal on macOS or Linux:

```bash
curl -LsSf https://raw.githubusercontent.com/uneasymusings/dj-library-tool/main/install.sh | sh
```

Start with a small folder containing a few tracks you know. djlib indexes files in place. The installer sets up uv, adds plugins to supported AI assistants if present, and uses Homebrew for missing media helpers when available. [Windows, manual installation and plugin controls](docs/INSTALL.md).

Then open your library:

```bash
djlib ui
```

Choose **Import playlist or tracklist**, paste your tracks or select a CSV, and **Preview selection**. Click **Check against my music**, then open the set and build its crate. If `djlib` is not found, open a new terminal. [Install help](docs/INSTALL.md) · [Optional Claude Code / Codex setup](docs/AGENTS.md).

## How it works

1. **Start with a tracklist, playlist CSV or set link.** YouTube and SoundCloud links can use Shazam to help identify songs. Unknown tracks stay IDs.
2. **Check what you own.** Exact mixes enter the crate. Other mixes and missing tracks stay visible. **Rip** and **Shop** are separate, optional choices.
3. **Prepare the set.** Read saved BPM/key from rekordbox. On macOS, import the crate and export through rekordbox, then check the USB files and playlist order.

Already use the terminal? Copy a tracklist, then run `djlib set paste` on a Mac. A saved text file works on every platform. `djlib crate last` shows the next unfinished prep step; `djlib upgrade` updates the installed tool.

The catalog and background jobs stay on your computer. Scans reuse unchanged files, and interrupted jobs can resume. Set identification contacts the chosen web providers; an hour-long mix usually takes 5–10 minutes, sometimes longer. [Workflow details](docs/QUICKSTART.md).

## Prepare a gig in the browser

**Development preview** · The public installer above delivers a23. The browser workflow and commands below need the a24 development build.

1. **Library** → **Scan a music folder**. Choose a folder on Mac or enter its full path. Review the folder before granting read access. To bring in local analysis, choose **Read rekordbox BPM and cues**.
2. **Sets** → **Import playlist or tracklist**. Preview the order and check the tracks against your music. **Listen** plays the local file. **Compare edits** switches between files at the same elapsed time.
3. **Build crate** keeps matched files in set order. Want a different remix? Select **Use in separate crate**, review your choices and save that version under a new name. The requested remix stays on your list.
4. **Crates** → open the crate and select **Export to USB and check** on Mac. Choose the destination and follow the rekordbox prompt. Repeat for your backup.
5. **Freeze gig & check both USBs** records the venue, player, playlist and running order. Choose **Run full check** after both exports. Test playback on the player.

The **USB** tab also offers backup and merge previews. [Drive requirements, audition limits and gig prep](docs/GIG_PREP.md).

## Build a smart playlist

Open **Crates → Make a smart playlist** in `djlib ui`. Try “20 house tracks from 118 to 126 BPM, sorted by BPM”. Check the track order and total playing time when all durations are known. **Fastest first** and **Slowest first** sort all matches before taking the first 20, so switching direction can change which tracks make the cut. Review the selection, then name and save the crate.

Basic requests work offline. For a free-form request, ask your connected DJ assistant or enter an installed Ollama model on the playlist page. Changing the tempo order reuses the filters without calling the model again.

```bash
djlib playlist '20 house tracks from 118 to 126 BPM, sorted by BPM' --save 'Friday warm-up'
```

## Prepare a gig

The development build adds a weekly prep workflow. Save a rule once, review the tracks it finds today, then freeze a named crate for rekordbox.

```bash
djlib rules set 'Room 2 opener' '20 house tracks from 118 to 126 BPM, sorted by BPM'
# Use rules review later to see what changed since the last edition.
djlib rules freeze 'Room 2 opener' 'Friday opener'
djlib gig freeze 'Friday at Room 2' --crate 'Friday opener' --venue 'Room 2' --date 2026-12-11 --deck cdj-3000
```

After exporting the playlist to both USBs in rekordbox, run the full check. It compares each stick with the gig’s frozen order and exact files, and lists any differences by position.

```bash
djlib gig check 'Friday at Room 2' "/Volumes/Main" "/Volumes/Backup"
```

Use `edits` to audition and choose versions, `inbox` to match incoming purchases to outstanding sets, and `b2b` to compare a shortlist with another DJ. After the show, import the played history and review rotation by venue. [Gig prep walkthrough](docs/GIG_PREP.md)

## Copy or merge USB drives

For a backup, use `usb copy` with an empty destination. For a drive that already has music, use `usb merge`. Both commands preview the transfer. Add `--apply` to write the files.

```bash
djlib usb copy "/Volumes/Set USB" "/Volumes/Backup USB"
djlib usb merge "/Volumes/Guest USB" "/Volumes/Set USB"
```

Merge reuses byte-identical music and rebuilds supported source playlists as portable M3U8 files. Import those playlists in rekordbox for native player export. [Transfer and playlist details](docs/QUICKSTART.md#copy-or-merge-a-usb-library)

## Help test djlib

Try three lines from a set you know, including one alternate mix. Did the right versions make the crate? [Tell us what happened](https://github.com/uneasymusings/dj-library-tool/issues/new?template=first-crate.yml). Use made-up track names for private edits.


## For developers

Python, FastAPI and SQLite power the CLI, authenticated local service and MCP tools. Durable jobs, immutable audio revisions and explicit workflow records keep matching, analysis and USB checks traceable. The same frontend runs the local review page and the read-only public demo.

CI checks Linux, macOS and Windows on Python 3.12 and 3.13, including fresh installed packages. [Architecture](docs/ARCHITECTURE.md) · [Contributing](CONTRIBUTING.md) · [Validation](docs/VALIDATION.md) · [Security](SECURITY.md).

> **Alpha (0.1.0a23).** Native rekordbox and USB controls require macOS. Shazam is unofficial and may slow down or stop working. USB file checks do not prove CDJ playback; test your player before a gig. [Limits](docs/QUICKSTART.md#limits).

MIT licensed. Bring your own music and download rights. Not affiliated with AlphaTheta/rekordbox, Shazam/Apple, MixesDB or 1001Tracklists.
