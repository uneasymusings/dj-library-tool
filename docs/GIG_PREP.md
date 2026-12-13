# Gig prep

## Browser workflow in the development build

Open the local app or run `djlib ui`. The hosted sample is read-only. A Mac developer can build a local Finder launcher with the build_mac_launcher Python script in the project’s scripts directory. Supply an unused app destination and use `--binary` to point at the installed djlib executable. The launcher uses that installation and your default workspace. It initializes an empty workspace if necessary. Keep the installation available.

- **Library** lets you choose a music folder, inspect the path, and allow a scan. Choosing alone grants no access. **View jobs** shows progress even if you leave the scan page.
- In **Sets**, preview your tracklist, check the matches and choose **Listen** or **Compare edits**. In **Library**, choose **Compare** on file A, search again and choose **Compare** on file B. **Switch here** keeps the elapsed time. Beat alignment depends on the music.
- The local player verifies the file hash before enabling playback. Browser support depends on the codec and each file must be at most 192 MiB. Use the terminal audition workflow below for larger files.
- Use **Recheck matches** after adding new music. **Use in separate crate** stages an alternate mix for this page. Save it before navigating away. **Undo** removes a staged choice. An alternate never marks the original request as satisfied.
- Open a crate and choose **Freeze gig & check both USBs**. Match the playlist name on the drives exactly. A freeze saves a snapshot. Export both drives through rekordbox separately. Check the actual decks and cue points after file verification.

## USB tab

Connect the drives and choose **Refresh drives**. The browser lists mounted external USB volumes on macOS, removable drives on Windows and removable or USB disks reported by lsblk on Linux. Some external SSDs appear as fixed disks. Unplugged drives and unrecognized mounts stay out of the list. Native rekordbox automation requires macOS.

**Check main and backup** compares both exports to a frozen gig. **Quick size inventory** is only an estimate. An incomplete check remains open for review. Classic Device Library order is supported. OneLibrary requires checking the order on the player.

**Copy to a backup** copies files from the source, including non-music files, to an empty destination or a matching partial backup. **Merge music and playlists** adds music and portable playlists without replacing the existing native database. Import the M3U8 files in rekordbox for native export.

Choose **Preview transfer** and check the destination, file list, warnings and available space. Only the write button starts copying. A new USB operation, changed transfer plan or missing drive invalidates the previous confirmation. Leave both drives connected until the operation finishes. An interrupted copy can leave completed files in place. Review a fresh preview before resuming.

These terminal workflows use the selected djlib workspace. Start with a scanned library. Supply `--workspace` to select another one. Each command supports `--help` and the global `--json` option.

## Pick the edit

Run `djlib edits search 'artist title'` to see file references, duration, tempo and key. The terminal shows the first 50 files and a command to audition the first pair. Use `--limit` to change the count. JSON output includes all matches by default. Copy two references into the commands below in place of REF_A and REF_B.

```bash
djlib edits audition REF_A REF_B
djlib edits choose REF_A REF_B --pick b --crate 'Friday shortlist' --save 'Friday final'
```

The audition opens two local players. **Intro** starts at the beginning, **Last 30 seconds** jumps to the ending and **Switch here** plays the other file at the same elapsed time. Native controls support scrubbing. Cue counts appear when saved rekordbox analysis is available. The page uses the browser’s audio codecs. Use `--no-open` to print its location.

Choose `a`, `b` or `both`. Add `--remember` to remember the choice for this exact pair, or use it on its own with `--pick`. Omit `--pick` on a future choice to use that preference. A crate holds one revision of each recording. Different mixes cataloged as separate recordings can both enter the crate.

## Keep a rule, freeze an edition

```bash
djlib rules set 'Warm-up' '20 house tracks from 118 to 126 BPM, sorted by BPM'
djlib rules set 'Warm-up' --pin REF_A --exclude REF_B
djlib rules review 'Warm-up'
djlib rules freeze 'Warm-up' 'Friday warm-up'
```

Each review runs the rule against the current catalog. The first saved selection is its baseline. Later reviews show additions, removals and moves since the last freeze. Pins take the first slots in the order supplied. Repeat `--pin` or `--exclude` to replace that list. Use `--clear-pins` or `--clear-excludes` to empty it. Pass a new prompt to edit the rule. Use `--model` with an installed Ollama model for free-form interpretation.

Both `rules set` and `rules review` show the selection and a freeze command. Replace the example crate name in that command and keep its `--preview-id` to require the order you saw. If the selection changes, review it again. A freeze creates an ordinary crate for the existing rekordbox export workflow.

## Check the main and backup USBs

```bash
djlib gig freeze 'Friday at Room 2' --crate 'Friday warm-up' --venue 'Room 2' --date 2026-12-11 --deck cdj-3000
djlib gig check 'Friday at Room 2' "/Volumes/Main" "/Volumes/Backup" --quick
djlib gig check 'Friday at Room 2' "/Volumes/Main" "/Volumes/Backup"
djlib gig status 'Friday at Room 2'
```

Freeze records the ordered file fingerprints, crate, venue, date and deck. When the player displays a different playlist name, pass its exact name with `--playlist`. To recreate that edition later, use `djlib gig crate 'Friday at Room 2'`. Each USB needs its own rekordbox export.

Quick inventory counts candidate file sizes. Full readback checks native playlist order, hashes the referenced audio and reports the positions that failed on either stick. If a drive drops out, its positions show as unchecked alongside any mismatches on the other drive. An extra entry, ambiguous playlist name, incompatible audio, or unknown required volume detail keeps the result open for review.

The full result includes the time of the check and whether the OS identified separate physical disks. The command exits with code 4 for incomplete full verification. Omit both paths to reuse the last full check’s pair, or the inventory pair if you have only run a quick check.

Profiles cover CDJ-2000NXS, CDJ-3000, XDJ-RX3 and OPUS-QUAD. Native order readback currently supports the classic Device Library. An OPUS-QUAD OneLibrary export therefore requires a player-side check. Filesystem and partition information depends on the OS. Hardware playback and cues need a booth check even when file readback passes. `gig status` can flag a changed volume or library timestamp. A new full check supplies fresh audio evidence.

## Learn from the night

```bash
djlib gig history 'Friday at Room 2' friday-history.csv
djlib gig rotation 'Room 2'
djlib rules set 'Warm-up' --skip-played 'Friday at Room 2'
djlib gig note 'Friday at Room 2' 'Try the quieter kick on the next bounce' --track REF_A
djlib edits log REF_A
```

Import a CSV or tab-delimited export with artist and title columns, optionally a mix/version column, or an ordered Artist - Title tracklist. UTF-8 and BOM-marked UTF-16 are supported. Repeated plays retain their positions. Label matching connects a unique packed edit to a history row. Unmatched or ambiguous rows stay visible. Use `--replace` when correcting an imported history. Venue rotation counts plays and distinct gigs for each label. `--skip-played` adds the packed edits matched in that gig to the rule’s exclusions. The edit log keeps booth notes and USB check history attached to the selected file fingerprint.

## Receive purchases and promos

```bash
djlib inbox add "$HOME/Music/Incoming"
djlib inbox check
djlib inbox watch --set 'Tracks to buy'
```

A saved set can serve as a wishlist, including a set created from Shazams. Each check indexes the registered folders, rechecks outstanding named tracks and reports newly satisfied requests by set. Use `inbox recent` to review newly indexed purchases and promos, including tracks outside your wishlists. Matching uses the catalog’s exact-version rules and local file verification. Watch runs while the terminal stays open. It checks on startup and polls for changed audio files. Stop with Ctrl+C. Use `inbox list` and `inbox remove` to manage folders.

## Prepare a B2B

```bash
djlib b2b export 'My B2B shortlist' my-shortlist.json
djlib b2b compare 'My B2B shortlist' partner-shortlist.json
```

Each DJ exports the chosen crate and sends the file to their partner. The file contains the crate name, ordered artist/title/version labels and SHA-256 fingerprints. The comparison shows shared files and their positions in both lists, same-label files with different fingerprints, alternate edits and each person’s unique tracks. This works between independent workspaces. Your local paths, audio, notes and the rest of your library stay private.
