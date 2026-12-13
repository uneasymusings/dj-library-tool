# Changelog

## 0.1.0a24.dev3 (unreleased)

- Launch a local install from Finder, scan music folders and read rekordbox analysis from Library.
- Listen to verified files, compare edits and save alternate versions in a separate crate while keeping the original requests intact.
- Choose the native export drive on Mac. Freeze a gig, check both USBs and preview backups or merges from the browser.
- Bind transfer confirmation to the selected drives and the planned file contents. Reject stale confirmations before writes.

## 0.1.0a24.dev2 (unreleased)

- Show the track order, edit references, changes and a freeze command as soon as you save a rule.
- Read fewer catalog fields when building a playlist. Show total playing time and switch tempo direction in the browser without a second model request.
- Keep track-level mismatches visible when one USB is unavailable. Recheck the main drive’s identity after reading the backup.
- Limit terminal edit searches to the first 50 results by default and skip completed sets during inbox checks.

## 0.1.0a24.dev1 (unreleased)

- Freeze exact gig editions, verify both USB exports against one running order and check the age and identity of the last readback.
- Save reusable smart rules with pins and exclusions. Review changes, freeze editions and use a previous gig’s played tracks as exclusions.
- Audition two local edits at their intros and endings, remember a preferred version and create a gig-specific crate.
- Import played histories, review rotation by venue and attach booth notes to individual bounces.
- Check or watch incoming folders for purchases and promos that fill saved requests. Exchange metadata-only B2B shortlists and compare exact files, other edits and handoff positions.

## 0.1.0a24.dev0 (unreleased)

- Preview and save smart playlists in the review page, CLI and connected assistants. Filter cataloged music by saved metadata and sort it by tempo, key, energy, title or artist.
- Copy a USB library to a backup, or add music and portable playlists to another drive with duplicate detection and verified file writes.

## 0.1.0a23

- Simplify the README to one terminal walkthrough, one install path and the first-use steps; keep all five DJ examples in the gallery.
- Open the read-only public demo directly on the Four Tet example while preserving deep links.
- Reuse supported YouTube helpers, install missing Deno through Homebrew and finish setup with `djlib ui`.
- Preserve workspace paths in copied commands, render USB drive labels correctly and search demo artist/title/mix words independently.
- Preserve existing releases when tag drafting runs again. Refresh the status and validation summaries so historical observations are clearly dated.


## 0.1.0a22

- A light-gray software interface: compact sans-serif controls, inset fields, muted status colours and small instrument readouts. It stays light regardless of OS appearance.
- A public, read-only GitHub Pages preview uses the actual review-page frontend and generated demo fixtures. Download and device actions explain that they require the local app.
- The five walkthroughs now focus on two real commands: check a tracklist, then inspect crate preparation. No help-screen detour or presentation framing.
- Historical Claude coauthor trailers were removed from public branches/tags with backed-up, verified history rewrites. Future attribution remains disabled.

## 0.1.0a21

- Missing tracks have separate Rip and optional Shop actions. `djlib rip` previews YouTube sources or downloads an explicitly selected video as MP3; completed set downloads recheck ownership. Existing `--fetch` also accepts `--rip`.
- The review page uses Lattice-inspired paper/ink colours, sparse blue accents, square rules and mono labels.
- Five GitHub previews now show the actual terminal without title cards or presentation framing.
- Disable future Claude commit/PR attribution in the project settings.

## 0.1.0a20

- **Studio-style terminal screens.** Status, library and crates share a quiet amber identity. Crate prep shows whole-crate AUDIO and BPM + KEY meters, import history, last USB evidence and an explicit Needs attention block. The first next action follows missing files, import, analysis and export in order. Active actions point back to their progress instead of offering duplicates.
- **Readable small terminals.** Below 60 columns, catalog tracks stack so artist, title, mix and BPM/key remain readable. Long pagination commands move onto their own line. Live progress preserves the operation and counts while decorative bars yield space. Missing metadata uses explicit dashes and ASCII terminals retain the same information.
- **One prep record across Terminal and the review page.** New native CLI receipts are tied to the exact crate fingerprint. An edited crate cannot reuse old import/USB evidence, and starting another USB attempt clears the prior check immediately. Older unbound receipts do not become readiness claims.
- **Named startup progress.** An identification job claimed before its first phase now emits `queued` instead of a null phase. The race caught intermittently in 0.1.0a18's separate main-branch test is covered by a deterministic regression.
- Terminal preview generation uses fictional data and the real views, producing SVG/HTML/text without accessing a library, native app, web source or device. JSON results and MCP tools retain their contracts.

## 0.1.0a18

- **MixesDB is opt-in.** Automatic lookups remain off pending maintainer confirmation with the wiki admins. Existing saved tracklists and copied tracklists still work. Explicit `DJLIB_MIXESDB=on` enables the bounded lookup after restarting the background service.

- **Playlist import on the review page.** Choose a Spotify playlist CSV, another CSV/TSV with artist and title columns, or paste a tracklist. Preview the selection before checking ownership. Latest songs are selected by Added At timestamps with timezones, newest first; release dates and custom order are never treated as dates added. Missing dates, malformed rows and oversized all-track selections get an actionable error rather than silently dropping songs. Live Spotify account sync is not included.
- **From crate to USB, on screen.** Each crate shows available local files, saved BPM/key coverage, native import status and the last successful USB file/order check. Import and USB buttons on macOS use the existing rekordbox CLI, show its selection prompt and verification progress, and preserve failures or interrupted actions. Changing the crate invalidates the recorded result. Hardware playback is never implied. Terminal commands remain available.
- **Safer cloud-file scans and matching.** iCloud-only files and bundled application sound assets are skipped before reading. Vanished files leave a useful partial result, and provisional matching retains version and identity constraints.
- **Less USB I/O.** Batch verification hashes each shared track once per run while preserving exact playlist order checks. Database fingerprints catch edits even when FAT timestamps and sizes stay unchanged.


## 0.1.0a17

**Fixed:**
- **Boiler Room sets are listened to.** Boiler Room describes nearly every upload in one line: “Mura Masa – live from Boiler Room x Cupra at Primavera Sound Barcelona.” djlib read that line as a song, so `djlib set 'LINK'` showed one made-up song after 14 seconds and never listened. A line about the set itself is not a song any more: who played where or when (“live from …”, “DJ set at …”, “recorded live at …”, “Glastonbury 2019”, the set's date), a set or show (“Kaytranada - Boiler Room Montreal”), or, in a note of one or two lines, the uploader beside a venue (“Four Tet - Lollapalooza” on Four Tet's channel). A full tracklist on an artist's own channel keeps their songs, such as “Blur - Parklife” or “Sigur Rós - Festival”. A show's own channel naming itself beside the place (“Cercle - Château de Chambord” from Cercle) is never a song. “Main Source - Live at the Barbeque” is still a song, and so is a mix in brackets such as “(Live at Alive 2007)”. The upload's own title written again, a quote with its speaker (“"Felt so good to be back, London." - RÜFÜS DU SOL”, as Mixmag writes), a ticket line (“General on sale - Friday May 20”) and a paragraph with a dash in it are not songs either. Only the set's page is read this way: a tracklist you give djlib is read as you wrote it.
- **A set whose tracklist names too few songs is listened to.** When the description or chapters name one song, or fewer than one for every 12 minutes of the set (four or fewer for an hour), `djlib set 'LINK'` says “The description names only 1 song, so djlib is listening to the set to find the rest.” and listens. With `--no-identify`, or when djlib can't listen, it uses the list and warns “The description names only 2 songs for this 57-minute set: songs may be missing.” Both say where the list came from: “The chapters name only …” for the set's chapters, “MixesDB lists only …” for MixesDB's. When djlib can't listen, the warning that it uses the published tracklist now says “in its chapters” for chapters too (it said “in its description”).
- **A tracklist written “Title - Artist” agrees with what Shazam heard.** Avalon Emerson's YouTube description lists “Desert Hike - Tibi Dabo”. Where Shazam heard Tibi Dabo's “Desert Hike”, that line is now the song Shazam heard, shown as “Tibi Dabo - Desert Hike”, instead of two ✗ conflicts, and its notes say “the description lists it title first”. When Shazam heard at least three lines of a list the other way round and none as written, the whole list is written title first, so the lines Shazam didn't hear are read artist first too (“Vitess - Vibin Check”): they show that way, and the songs you own among them are found. Any other list's unheard lines stay as written, and so does the whole list when djlib doesn't listen.
- **Listening survives a refused download.** YouTube turns away about one set download in five on its very first request (HTTP 403), and the YouTube helper djlib uses gives up on that at once, so djlib used the description or MixesDB tracklist instead of listening. Now djlib tries the download once more after 5 seconds, which works, and keeps anything that already arrived. Meanwhile the progress line says “Downloading the set's audio… trying again”. Rate limits, logins and removed uploads are not tried again.
- **A piece that doesn't arrive is no removed upload.** SoundCloud sends some sets and songs in pieces. When one piece didn't arrive, djlib said the recording “isn't available here (removed, region-locked or DRM-protected)”, threw away what had arrived and never tried again. Now that download is tried once more, like a refused one, and what arrived is kept. A song that `--fetch` downloads is tried again from the same upload instead of being swapped for another.
- **Why a download failed is written down.** Each failed try goes into `runtime/downloads.log` in djlib's folder (`djlib doctor` shows where it is), with the last thing YouTube or SoundCloud said. Links (they carry tokens), cookies and your home folder are left out, and only the newest 64 kB are kept.
- **The plugin says when Claude Code can't start djlib.** The installer puts djlib in `~/.local/bin`. When that folder wasn't on Claude Code's PATH, djlib's tools didn't start and nothing said why. Now the plugin tells the assistant at the start of a session, with the fix (usually `uv tool update-shell`) and a restart from a new terminal window. On Windows, the plugin's script now keeps Unix line endings, which sh needs to run it, and a djlib from the same release no longer reads as another one.
- **The docs open the right pages and say what leaves your computer.** The SETUP.md link in the quick start, install and assistant pages opened a missing page; it works now. The README put `--fetch` next to `djlib requests report`, which doesn't have it (it is `djlib set 'LINK' --fetch`), and now says which services djlib asks. [SECURITY.md](SECURITY.md) says what stays on your computer, what leaves it and to whom, and which macOS permissions djlib uses. The install page has the PowerShell lines for adding djlib's MCP server by hand on Windows. The README opens with four real runs of `djlib set` against a demo library (Caribou's Essential Mix, then Four Tet, Avalon Emerson and Mura Masa), and its review-page picture is from this release.
- **CI checks song recognition.** On Python 3.12 CI installs it, as the installer does, and checks on Linux, macOS and Windows that it makes a Shazam fingerprint, without asking Shazam anything.

**Upgrading:**
- **A set that showed one made-up song** (most Boiler Room uploads) is listened to when you check it again. Its songs are new, so it becomes a new set and crate; if the old one is in rekordbox, the new playlist comes in as “Name (2)”. Delete the older one.
- **For scripts and assistants:** JSON changes are additions (listed in [CONTRACT](docs/CONTRACT.md)): the `identify_started` event's `identify_reason` can be `sparse`, and a listing's evidence for a line read the other way round has `turned: true`, with the line as written in `label`. `djlib set` warns when it uses a tracklist with too few songs without listening. Identify progress has `download_retry` (`try`, `of`, `after`) while the second try runs, and `djlib identify --json` writes an `identify_progress` event for it at once. A download that failed both tries has `details.tries: 2`; its code and message are unchanged.

## 0.1.0a16

**New:**
- **The whole set on screen.** `djlib set 'LINK'` shows every track in set order: its time, how sure djlib is, and whether you own it (✓ owned, ✗ missing, ? maybe yours, ≈ another mix you own, such as “≈ Radio Edit”, or an ID). The headline adds it up: “14 of 22 owned · 1 in another mix · 7 missing”. In a terminal that shows links, a time opens the set at that moment.
- **A shopping list for the rest.** The set ends with “Your shopping list (7)”. `djlib requests report` lists each missing song by its time, with Beatport, Bandcamp and Traxsource searches, and saves it as “<set> - to buy.txt” in the Shopping lists folder of djlib's folder (a later set with the same name adds its code, so lists never replace each other). These are store searches, not purchases: check it's the right mix before you buy.
- **`djlib set paste`.** Copy a set link or a tracklist (from 1001Tracklists, a message, or spreadsheet cells with their header row), then run `djlib set paste`. No file needed. `djlib set -` reads it from a pipe. `paste` reads the clipboard on a Mac; elsewhere `djlib set -` asks you to paste it into the terminal (end with Ctrl-D, or Ctrl-Z then Enter on Windows), and help and first steps suggest that instead.
- **Your recent Shazams first.** With more than 100 Shazams, `djlib shazam status` suggests the last 30 days (`djlib set shazam:2026-09-14`, with the right date) before your whole history, which comes oldest first, 1,000 at a time. The setup steps are rewritten for macOS 26.
- **Your sets on the review page.** `djlib ui` opens on Sets: each set as a strip of owned, missing, other mix and IDs. A set's page lists every track with its time (a link into the set), how sure djlib is and what you own, with store searches for the missing ones, and opens the set's crate with the commands that put it in rekordbox and on your USB.
- **Maybe yours.** A Shazam list has no tracklist to spell “Robert Glasper” for Shazam's “Robert Glasper Experiment”. A file with the same title and mix whose artist credit is shorter or longer (or has some of the names) now shows “? maybe yours” instead of “✗ missing”, stays off the shopping list, and counts as owned once you pick Use this on the review page. Another mix or another artist is never offered.
- **Honest listening.** While djlib listens it shows where it is in the set (“Listening… 15:30 of 42:05 · 5 songs so far”) and says when Shazam is slow (“Shazam is slow, waiting (Ctrl-C is safe)”). There is no countdown any more, because it was wrong. An hour-long set usually takes 5–10 minutes, up to half an hour when Shazam is busy. Before a long listen, `djlib set LINK` says why it is listening and how long that takes, in those words.

**Upgrading:**
- **Sets you checked keep their crate and playlist.** Checking a set again that you checked with 0.1.0a15 updates that set when its name and songs are the same, so its crate and rekordbox playlist stay. Spelling the songs another way (“ft.” for “Feat.”, other capitals) or a tracklist's new times don't count. Three cases still make a new one:
  - 0.1.0a16 finds more songs you own (Kaytranada's Boiler Room: 14 of 22, was 12). The new crate goes into rekordbox as “Name (2)”, as for any set that gained songs. Delete the older playlist if you don't need it.
  - A tracklist file, checked without `--source`, with untimed “ID - ID” lines, which 0.1.0a15 left out. It has more lines now, so it becomes a new set, crate and “(2)” playlist, even when you own the same songs.
  - Shazam sets have new names (“Shazam 26 Sep – 12 Oct”). A Shazam set checked again becomes a new set under the new name, so no “(2)”.
- **Upgrading from 0.1.0a15:** `djlib upgrade` runs 0.1.0a15's own upgrade. When that moves djlib to Python 3.12, it can end with a `ModuleNotFoundError` traceback after 0.1.0a16 is installed. The upgrade worked: run `djlib doctor` to check. From 0.1.0a16 on, the upgrade finishes in the djlib it just installed.
- **`djlib init FOLDER`** now adds the folder to an existing setup. It used to stop with `ROOTS_NOT_UPDATED`.
- **For scripts and assistants:** JSON changes are additions (listed in [CONTRACT](docs/CONTRACT.md)), except these values:
  - Next steps. `djlib identify` suggests `djlib set URL --no-rekordbox` first, then `djlib identify URL --tracklist paste`; `djlib_job` gives the same first step, then `djlib_identify_set with tracklist_text` instead of the clipboard command, and adds `next_without_shell`. `SOURCE_BROWSER_ONLY` `details.next` is `djlib set paste` from `djlib set` and `djlib identify 'LINK' --tracklist paste` from `djlib identify` (on a Mac; a FILE form elsewhere). `TRACKLIST_NOT_FOUND` `details.tracklist_next` and `SET_PREVIEW_ONLY` `details.next` are `djlib set paste --source URL`.
  - Track notes read “Shazam heard it at 05:39 (4×)”, “Shazam heard it once at 01:09”, “MixesDB spells it …” and “also in your tracklist” (it was “the tracklist file”), no longer “Shazam: 11 windows from …”. The notice about failed windows reads “Shazam couldn't answer for 3 of 62 minutes; those parts count as not heard.” and comes only from the run that listened.
  - `SHAZAM_NOTHING_NEW`'s message and the 1,000-song Shazam warning no longer contain a command: read `details.next` and `result.shazam.next_spec`. `shazam list` and `djlib_shazam_history` list the latest Shazam first.
  - `djlib_identify_set`'s `tracklist_source` defaults to `file` (it was `1001tracklists`), and repeating a key returns the same summary as `djlib_job`.
  - The MCP tools for saved sets (`djlib_request`, `djlib_refresh_request`, `djlib_resolve_request`, `djlib_request_report`, `djlib_collect_request`) and `djlib_job` and `djlib_shazam_history` describe themselves in sets, crates and songs; their names and arguments are unchanged.
  - `WORKSPACE_REQUIRED` and `SOURCE_NOT_ALLOWED` have new messages; the codes are unchanged. The terminal no longer prints error codes.
  - Messages a DJ can meet speak of sets and crates: `NOT_FOUND` reads “That set was not found.” (it was “Request list …”), an unknown or ambiguous set name says “No set matches …” or “matches 2 sets: Shazam (5bd95c9b); …” with the IDs the terminal prints, and `COLLECTION_EMPTY` and `REQUEST_STALE` say what to do in those words. `djlib rekordbox push --help` shows `CRATE...` and `--request SET`; `--revision` and `djlib init --allow-root` still work but are left out of help; `djlib ui` and the review page say “This link is private to you; it works while djlib is running.”; `djlib use`, `DISK_FULL` and a failed listen speak of djlib's folder, and a pick that no longer works says to check the set again.
  - An ID line needs only its label; a time or link is optional. A named line of a pasted or file tracklist keeps its time (`timestamp`), so those lists get new keys; a set checked again stays the same set.
  - Captured output is one line of JSON (`--json` at a terminal stays indented).
  - `GET /requests` (`requests list`, `djlib_requests`, the review page) lists sets by when they were last checked (`updated_at`, which every check moves, also one that changes nothing), not made.
  - `requests create --text` names pasted spreadsheet cells after their first song, as `djlib set` does, and reads Shazam's CSV export. `requests report`'s `shopping_list` is in `<djlib folder>/Shopping lists/`. `SOURCE_FAILED`, `SOURCE_RATE_LIMITED` and `SOURCE_AUTH_REQUIRED` have new messages.
  - `own` can be `maybe`, and a candidate's `identity_match` `similar_credits`. `RequestItem.also` takes up to three spellings. `requests get` says “pick a copy”, “file unavailable” and “to check” where it said “ambiguous” and “unavailable”, and its columns read Own, Track and Your file (they were Status, Requested and Match), with “as Robert Glasper” under the file.
  - The terminal's first-run error reads “Tell it where your music is” with `djlib init ~/Music` and `djlib scan`; doctor's first row is “Music folders”.

**Details**

*Owned or missing*
- **A song heard under other credits counts as owned under the tracklist's spelling.** Shazam says “Robert Glasper Experiment”, MixesDB and your file say “Robert Glasper”: that's owned now, in the mix that was heard. Every tracklist's spelling counts, so pasting a 1001Tracklists list that spells it as Shazam did keeps MixesDB's. Under the table the set says “Owned under another spelling: #2 Robert Glasper”, and `djlib requests get` shows “as Robert Glasper” next to the file. A mix the tracklist names but the audio didn't hear stays another mix you own and never goes in the crate.
- **“and” matches “&”** in titles (“Me Myself and I”), and a remixer's country tag inside a mix name is ignored (“(Antdot & Maz (BR) Remix)”). This is a fallback only: when you own a file spelled exactly as asked, that file is the match. “VIP”, “Dub” and a “(BR)” at the end still count.
- **A song you own twice, or on a drive that isn't plugged in, is owned but to check.** `djlib set`, `djlib status`, `djlib requests`, `djlib requests get` and the review page all say “1 of 4 owned · 1 to check”, and what it needs: “! owned, pick a copy” (status and `requests get` point to the review page's Use this) or “! owned, file unavailable”. Only songs with one readable copy go in the crate, one file each: a song a set lists twice is in its crate once, and status no longer calls that crate outdated.
- **Another mix you own reads “≈ Radio Edit”** in amber, not a red “missing”. djlib still counts only the exact mix and says so under the table.

*Tracklists you paste or type*
- `paste` and `-` work for `djlib set`, `djlib identify`, `--tracklist` and `djlib requests create --text`, which also reads spreadsheet cells and Artist/Title CSVs as `djlib set` does. A copied link is used as the link, also with words around it; anything else is read as a tracklist (up to 1 MB). Off a Mac, pipe it in with `-`.
- A paste without a heading is named “Pasted 14 Oct · <first song> + N more”, so two pastes never share a name.
- TextEdit (RTF) tracklists are converted on a Mac. UTF-16 and Windows (cp1252) files read as they are. A missing, empty, binary or folder path says what's wrong. A set link typed without https:// gets it (“Reading it as https://…”), with your other options kept. Links in quotes, curly quotes included, and links zsh pasted with backslashes (`\?`, `\=`) work.
- A Shazam CSV given as a file (`djlib set shazamlibrary.csv`) is read as your Shazams. Any other CSV or TSV with Artist and Title columns (a spreadsheet, or a Serato or rekordbox history saved as CSV) is a song list named after the file, and a Mix or Version column keeps the versions exact.
- Untimed “ID - ID” and “Artist - ID” lines stay in place, so the numbers match your list. Every line keeps its time, so a timed paste gets a Time column; a time on a line of its own, as 1001Tracklists copies it, is the next track's time.
- A pasted name is your own: a pasted list is named after the day you paste it, so the same paste on another day is a new set.
- A tracklist added to a set link (`--tracklist`) is kept for the set, and the next `--tracklist` replaces it. Its skipped label lines are said when you give it, not on every later check. A partial paste no longer doubles a song nobody heard (“Poison” twice at 26:00).
- A 1001Tracklists copy cut short (“Save 12 more tracks”) says how many tracks it hid and how to get them, and the set stays marked as a partial list: in `requests get`, the shopping list, status and the review page.
- More than 3 skipped label or heading lines read as one line in the terminal. A list cut short, unreadable lines and lines with a loose dash are still quoted one by one.
- `djlib set` and `djlib identify` with nothing after them show the ways in.
- `djlib init FOLDER…` takes folders directly, and the installer takes a folder dragged into Terminal.
- `djlib --help` now opens with “Every track in a set, checked against your music, into rekordbox and onto USB.” It and the installer's closing lines show the three ways in: `djlib set 'LINK'`, `djlib shazam status` and `djlib set paste`.

*Set links and listening*
- Track names wrap instead of being cut, and at 80 columns most tracks fit on one line. The table has a Time column when the tracklist times its songs; otherwise an ID keeps its time beside it (“ID @ 06:20”). `djlib set --help` fits 80 columns.
- Above 60 songs (a long Shazam history) the table shows the first 25 songs you don't own, then “… and N more: djlib requests report <set>”.
- Big counts have thousands separators: “0 of 1,000 owned · 1,000 missing”, “Not owned yet (1,000 of 1,000)”, “Your shopping list (1,000)”, in `djlib requests` and on the review page too.
- One name for IDs: “ID”, or “ID — maybe <song>” when djlib heard something there. `djlib identify` reads “13 tracks · 8 heard by Shazam · 3 from tracklists only · 2 IDs”, with no percentages, and lists each song heard once, not placed, by its time. A song Shazam heard in one place and again in another counts as heard twice: an ID's guess reads “Shazam heard it at 51:09 and 56:39”, not “once”, and isn't listed again as heard once.
- After `--no-rekordbox` the next step is “Put it in rekordbox” (`djlib rekordbox push <crate>`) or “Or straight onto your USB”. After `djlib identify`, the first next step checks the set against your music without making a rekordbox playlist.
- A 1001Tracklists link (also 1001.tl) says what works: copy the tracklist, then `djlib set paste`; better, the set's own YouTube or SoundCloud link with `--tracklist paste`. A Mixcloud link says Mixcloud doesn't allow downloads and what to use instead; its JSON adds `details.next_for_assistants`, as the 1001Tracklists refusal does, so an assistant never runs `paste`.
- When YouTube or SoundCloud doesn't answer, a set djlib heard before comes back from what it read and heard, saying so; other page errors say the site didn't answer, not “the provider”.
- Every line counted as an ID says “○ ID” under Sure, its guess beside its name, and the spellings a file was owned under read in one form.
- MixesDB lookups wait 4 seconds between requests, as its robots.txt asks. Sets looked up at the same time each get their answer. `DJLIB_MIXESDB=off` (or `0`, `false`, `no`) turns the lookups off for `djlib set`, `djlib identify` and assistants; they stay on by default.

*Your Shazams*
- With more than 100 Shazams and none checked yet, `djlib shazam status` suggests the last 30 days first, then your whole history. A list cut at 1,000 says which days it covers, and “The next 520 Shazams” brings the rest; status keeps offering them until they are checked.
- Without Full Disk Access, status says so (“djlib can't open your Shazam history yet”) and its next step opens the setting, instead of showing the iCloud steps.
- “Nothing new” is calm (“○ Nothing new since Mon 12 Oct 15:20”) and points to your last Shazam crate.
- Names say which days a list covers (“Shazam 26 Sep – 12 Oct”) or which file it came from (“Shazam (shazamlibrary.csv)”). Notes keep place names but not bare coordinates, and a Shazam with only a date no longer shows a made-up midnight.
- `djlib shazam list` shows the latest Shazam first, with a × column for songs you Shazamed more than once. A Shazam list reads newest first in `djlib set` and the shopping list too, as on the review page, with the day of each Shazam, and says repeats: “1,000 Shazams · 983 different songs”.
- No history? Status and `djlib set shazam` also offer Apple Music's “My Shazam Tracks” (`djlib set shazam:apple-music`) and a CSV (`djlib set ~/Downloads/shazamlibrary.csv`).

*Status, sets and crates*
- `last` is the set you checked most recently (checking one again counts) and its crate, for `djlib requests report last` and `djlib rekordbox push last`.
- `djlib status` lists your sets with their crates, one line each: “Kaytranada … 14 of 22 owned · 1 in another mix · 7 missing · crate 14 · ✓ in rekordbox · ✓ on DJ_USB 1d ago”. Each crate sits on the line of the set it was made from; others go under “Other crates”. On a computer without rekordbox, status doesn't talk about rekordbox for your crates, and while rekordbox is closed it says once that it can't tell, not “not in rekordbox yet” on each line. A set checked again shows its crate even when that crate is older than the newest five. When nothing is checked yet, it suggests `djlib set paste` and, when this Mac has Shazams, your recent ones.
- `djlib requests` lists your sets with the same counts as `djlib set`, in the same order everywhere (`djlib set`, status, `djlib requests`, `requests get`, the review page): owned, to check, maybe yours, in another mix, missing, IDs. The set you checked last comes first, also when you checked it again and nothing changed, and so on the review page. At 80 columns it keeps every count and the set's name; in a narrower window IDs, Maybe and To check go before the name gets too short, and a note says so. The short code column is called Code, and two sets of one name say when each was checked. `djlib sets` works too. `requests get` shows an ID's guess (“ID — maybe …”) and, with a crate, the rekordbox and USB steps.
- `djlib requests collect` shows “✓ Crate “Name” 12 tracks, in set order”. When owned songs were left out (files missing or unreadable), it says so with the reasons and offers “See what failed” and “Retry failed items” before the push.
- `djlib crates` shows what djlib did for each crate (“pushed 1d ago  ✓ on DJ_USB 1d ago”). Only `djlib status` says “✓ in rekordbox”, because only it reads rekordbox.
- `djlib library mirage` searches without `-q`. `djlib crate` alone shows your newest crate, and `djlib requests`, `djlib shazam`, `djlib roots` and `djlib jobs` alone do the obvious thing. “Did you mean” suggests only commands you can see in help.
- Before setup, djlib says “djlib isn't set up yet · Tell it where your music is” with `djlib init ~/Music` and `djlib scan` (`djlib set 'LINK'` says it at once, before reading the set); `djlib init` ends with “Ready” and your music folders. Errors in the terminal have a plain heading, no code, and list every way forward. Rescans say “✓ 22 tracks, 0 new”, counting songs as `djlib status` does (a second copy of a song is no new track), and with several music folders `djlib scan` says it once: “✓ 23 tracks in 2 folders, 0 new”, with one Next block (with a drive unplugged, it counts only the folders it scanned). A scan shows “Reading your music”. Doctor's rows read “Background service” and “YouTube helper”, and until the first `djlib rekordbox sync` it says to run that once. Status says “no BPM yet” instead of “BPM for 0”.
- `djlib upgrade` says “Installing djlib X…” while it works, finishes in the new djlib and restarts the background service if one was running. `djlib upgrade --check` offers “Add song recognition” when the upgrade can add it. It says the Claude Code plugin was updated only when it reached the new release; when the plugin marketplace doesn't offer it yet, it says so.
- A copy of your djlib folder (a backup or a test copy) starts its own background service and never writes into the original. The same folder typed another way (upper or lower case on a Mac) keeps using its service.
- Songs `--fetch` downloads say “Web rip from YouTube (stream quality) — buy before playing out · <link>” in rekordbox's Comments column.

*Review page*
- **Sets · Crates · Library.** Sets lists each set, newest first, with a strip of its tracks, its counts and, where djlib can tell, a YouTube, SoundCloud or Shazam badge. A set's page has the same strip (hover for the track, click to jump to it), then Time, how sure (“◐ likely”, “! weak”, “✗ conflict”, as in the terminal), the track with its notes, and Owned (with “as Robert Glasper” for another spelling), Maybe yours (with Use this), Other mix (“You own Poison (Radio Edit)”), Missing with Beatport, Bandcamp and Traxsource searches, or ID; a confirmed line says “✓ confirmed” quietly. “Copy 7 to buy” copies the missing songs as text; unreleased songs say “Not in stores yet”, on a phone too. Times link to that moment of the set, and a MixesDB tracklist is credited and linked. When djlib set already built the crate, the main button opens it, with its rekordbox and USB commands under the tally.
- A list over 60 tracks opens on the songs to act on (Missing, Maybe yours, Other mix, Owned, All), 50 rows at a time, and a Shazam list reads newest first.
- No IDs on hover and no error codes; a set or crate that's gone says so with a link back. The library shows BPM and Key once rekordbox's analysis is read, and says how to read it.
- A crate's page starts with “Put it in rekordbox” and “Or straight onto your USB”, each with its command. It no longer shows `djlib export`.
- On a phone (390 px wide) nothing scrolls sideways: rows stack, how sure keeps its word, missing songs keep their store searches, and the library shows BPM and key next to each track. Set names keep their dates whole, and two sets of one name show their code.
- `djlib ui` says when it opened the page in your browser.

*Assistants*
- `djlib_job` tells assistants to check a listen every 15 seconds (30 while Shazam makes djlib wait) instead of every 2, and `djlib_identify_set` answers a repeated key with the same summary as `djlib_job`.
- A tracklist given in any form counts as given, so `next` no longer asks for one the assistant already passed.
- Without a shell, `djlib_job`'s confirmed tracks carry `also` (the spellings they are owned under), so `djlib_create_request` owns the same songs `djlib set` does (14 of 22 for the Boiler Room set, not 12).
- The set JSON adds `counts` (with `missing`, which `missing[]` isn't: that also lists other mixes and IDs), `crate_tracks` and `source.duration_seconds`.
- For a 1001Tracklists or Mixcloud link, `djlib_identify_set` and `djlib_source_inspect` name the tool that works instead and never suggest `paste`, which reads the user's clipboard. In the CLI's JSON, `details.next_for_assistants` says the same.
- Tool descriptions are plain (“Find saved sets (each `djlib set` saves one) by name.”), and every 0.1.0a15 input still works.

## 0.1.0a15

**Find every song in a set.**
- **`djlib identify LINK`** listens to a YouTube or SoundCloud set and tells you what was played. It reads the set's description, chapters and listener comments and looks the set up on MixesDB, listens to a 12-second window every 30 seconds (every minute when a tracklist already times the songs, which halves the requests), listens again where songs change, and merges it all into one timestamped tracklist, with live progress. How long that takes depends on Shazam: live, a 62-minute set took 7 minutes on a quiet day and over 30 after a day of heavy testing, when Shazam kept asking djlib to slow down; djlib waits instead of failing, and the progress says when it is waiting. Each track says how sure djlib is (confirmed, likely, weak, conflict or unidentified) and why, e.g. “Shazam: 11 windows from 06:00; also in the description”. An ID stays an ID, shown as “ID — likely …” with its evidence; a song heard only once is never made a track. Where nothing could be heard (a breakdown, a long blend, an outro), the song before keeps playing instead of becoming an extra ID, and the result says how much of the set was heard as well as how much was named. When the audio and a tracklist spell a song differently (“Armand Val Helden” on MixesDB), the audio's spelling is kept and the other is noted, so a typo doesn't make a song you own look missing. The tracklist is saved, and `djlib set FILE` reads it.
- **`djlib set LINK` listens when it needs to**: when the set's tracklist is missing or has IDs. `--no-identify` uses the published list only, `--identify` always listens. Without song recognition it still uses the published list and says why. The result gains `identified` (how much of the set was named), and each missing song says why it is in the set.
- **MixesDB is checked automatically.** A set link without a tracklist in its description gets MixesDB's, when MixesDB has a page that is surely that set (it links the same upload, or names the same DJs and event with the same day or length). `djlib set LINK` uses it as the set's tracklist, also with `--no-identify` or without song recognition, and listens only when MixesDB doesn't call it complete or it has IDs; `djlib identify` merges it with what it hears. Both say “Tracklist from MixesDB: …” with the page's link, so you can check it. A doubtful page, an outage or a slow answer means no MixesDB tracklist, never an error.
- **Add a tracklist from 1001Tracklists** with `--tracklist FILE` on `identify` or `set`: djlib merges it with what it hears and remembers it for the set. djlib still doesn't fetch 1001Tracklists itself; your assistant can read it in your browser.
- **Stop and carry on.** Ctrl-C stops listening and keeps the download and what was heard, and running the same command again continues from there; so does a retry after the recognition service turned requests away. A set identified before comes back at once, also while another set is being listened to; `--again` listens again and keeps the earlier tracklist until the new one is made. A SoundCloud set that only plays a preview says so. A listen the recognizer refuses, or that fails on most of the set, stops with an error you can retry (`RECOGNITION_FAILING`) instead of an empty tracklist, and a disk without room for the set says so before downloading (`DISK_FULL`).
- **Shazam by default, licensed if you prefer.** djlib uses Shazam's recognition service the way the Shazam app does. Apple doesn't offer it to other apps, so it may slow down or stop working, and your first identification says so once. `DJLIB_RECOGNIZER=audd` with `DJLIB_AUDD_TOKEN`, or `DJLIB_RECOGNIZER=acrcloud` with `DJLIB_ACRCLOUD_HOST`, `DJLIB_ACRCLOUD_KEY` and `DJLIB_ACRCLOUD_SECRET`, use a licensed service with your own account; `--recognizer` picks one for a run. `djlib doctor` shows which one is used and what is missing.
- **Installed with djlib.** The installer and `djlib upgrade` now install song recognition (the `recognize` extra) on Python 3.12, where it has ready-made macOS and Windows packages. 0.1.0a14's `djlib upgrade` installs this release without it; run `djlib upgrade` once more and it adds it, or run the install line again.
- **Descriptions that time only their IDs** keep their other tracks too, also for `djlib set LINK` without listening.
- **Chapters YouTube names itself** (“Opening performance”, “Grand finale”, as on Kaytranada's Boiler Room) are no longer taken for a tracklist, which stopped `djlib set LINK` with “No “Artist - Title” lines were found”: djlib uses the description's tracklist, MixesDB's or what it hears, and doesn't list those chapters as skipped lines.

**Your Shazams as a set.**
- **`djlib set shazam`** makes a set of the songs you Shazamed, in the order you heard them, from your Mac's Music Recognition history (which has your iPhone's Shazams once Shazam syncs with iCloud) or the older Shazam app for Mac. `shazam:new` takes only those since your last import, `shazam:2026-10-01` those since a date, and `shazam:apple-music` or `shazam:PATH` (an iPhone backup, a Shazam database or a CSV export) read other sources. Each song's notes say when and where you Shazamed it.
- **`djlib shazam status`** shows where your history is, how many songs it has and what's new, with the iCloud steps when nothing is found; `djlib shazam list` shows the songs. `djlib doctor` has a Shazam history row on macOS.

**Assistants.** New MCP tools `djlib_identify_set` (a job to poll with `djlib_job`, which shows progress and then a compact tracklist) and `djlib_shazam_history` (read-only), both in the default profile, which also gains `djlib_control` so an assistant can stop an identification (22 tools). `djlib_source_inspect` and identify results name the MixesDB page used (`mixesdb`). The skill explains when djlib listens, how to report coverage and IDs, MixesDB, the 1001Tracklists path and the Shazam setup.

**Also:**
- **Set links stay set links.** djlib reads only YouTube, SoundCloud and Bandcamp pages, refuses links that carry another address, and cleans text from pages, comments and pasted tracklists of terminal control and invisible characters before it reaches your terminal, a crate name or an assistant, which sees it marked as publisher text.
- **Readable results.** Tables give track names the room and say why under the table when the Why column doesn't fit; commands in errors and under Next are quoted, so they paste into zsh as they are.
- **The USB step looks only when it's worth it.** rekordbox shows “N Tracks, M minutes, X MB” for the list on screen; djlib reads it without opening anything. Another list on screen is reported (`waiting` state `other_list_selected`) without flashing rekordbox's export dialog, and a list the size of the crate is checked the moment it appears. A list of another size is still checked after 8 s (rekordbox may have left a file out), copies of the same size are told apart by your click, and when the line can't be read djlib waits as before.
- **Old empty download crates are gone.** Before 0.1.0a14 every download made its “<set> — downloads” crate up front, so failed downloads left empty crates in `status` and `crates`. The catalog upgrade removes them once, after backing the catalog up: only crates a download made, with no songs, that nothing else uses. Crates you made yourself stay, whatever their name.
- **One song, one file.** A download joins the recording its labels name the way request matching compares them, so “Phoenix – Lasso (Original Mix)” and “Phoenix – Lasso” are one recording, as are “Antdot & Maz (BR)” and “Maz, Antdot”. When the audio is the same as a file djlib already stored for it, that file is reused (`reused: true`) instead of saving a second copy, so the song stays owned instead of ambiguous. Another mix or a live take stays separate. Recordings already in your catalog keep their IDs; scans are unchanged.

## 0.1.0a14

**Install in one line, for you or your assistant.**
- **One line sets everything up.** The installer (`curl -LsSf https://raw.githubusercontent.com/uneasymusings/dj-library-tool/main/install.sh | sh`) now also adds the djlib plugin to Claude Code and Codex when they're installed, and in a terminal asks where your music is and indexes it. Running it again updates everything. `DJLIB_PLUGIN=0`, `DJLIB_MUSIC=FOLDER` and `DJLIB_VERSION` control it.
- **Or paste one line to your assistant:** “Set up djlib for me by following <https://raw.githubusercontent.com/uneasymusings/dj-library-tool/main/SETUP.md>”. [SETUP.md](SETUP.md) walks it through install, indexing, the macOS permission, loading the plugin and a first set.
- **`djlib upgrade` updates the plugin too**, also when the engine is already current, so engine and plugin no longer drift apart (the cause of `COORDINATOR_VERSION_MISMATCH` in the plugin test).
- **The plugin checks itself.** At session start it tells the assistant when the djlib engine is missing or from another release, with the one command that fixes it; it is silent otherwise.
- **`djlib scan` works for scripts and assistants** without the hidden `--key` retry token it used to demand when not run in a terminal (a rescan is harmless; it only reads new bytes).
- **`--fetch` says which uploads it skipped** and why (`skipped`: removed, region-locked or DRM-protected), also in the confirmation prompt.

From a live `set --fetch` run where the official Phoenix – Lasso upload had become DRM-only:
- **Only uploads that play are trusted.** `--fetch` and `find_sources` check the best three uploads of a song (in parallel, 30 s at most) before calling one a clear match. Removed, region-locked and DRM-protected uploads are dropped and listed under `unavailable`, and the rest are ranked again.
- **Downloads fall back.** Each chosen song carries up to three other uploads of the same recording (`alternates`: the artist's or label's own, or the same length); when an upload turns out to be gone, the next one is downloaded. Download items say which URL arrived (`source_url`) and which were tried (`tried_urls`). `djlib_download` accepts `alternates` too.
- **Label uploads count.** SoundCloud's artist credit names the artist even when the title doesn't, and a label upload the length of the artist's own upload (e.g. Glassnote's Lasso) can be a clear match, also when the artist's upload is gone.
- **Gone is gone.** DRM-protected, region-locked and removed uploads fail as `SOURCE_UNAVAILABLE`, which is not retried; `--fetch` retries a download only when a failure is retryable.
- **No false metadata conflicts.** A file tagged “Lasso” is accepted for “Lasso (Original Mix)”, and “Antdot, Maz” for “Antdot & Maz (BR)”, as in request matching; another mix, a live take or another artist still asks for review.
- **No empty download crates.** A download's crate is made when its first song arrives, and repeated `--fetch` runs of one set add to one “<set> — downloads” crate.

From a live plugin test where the USB step timed out three times, created a duplicate “Name (3)” playlist and stopped on a menu hiccup:
- **The USB step tells you what to click, where you'll see it.** rekordbox is brought to the front and a macOS notification says “Click “Name” in rekordbox's playlist list…” (again after a wrong click and every 3 minutes). The terminal shows a countdown and why it is still waiting; assistants get `{"event": "waiting", "reason": …, "seconds_left": …}` and the exact `instruction` in `select_playlist`. A timeout says why nothing was exported (rekordbox wasn't in front, nothing selected, the stick wasn't listed, or another playlist was selected).
- **A crate keeps its playlist.** A new version imported as “Name (2)” stays “Name (2)”: `rekordbox usb` and later pushes reuse it instead of importing it again as “Name (3)”, and if you delete it in rekordbox it comes back under the same name. `replaces` names the newest earlier version (also top-level in `set` results), `rekordbox usb` reports whether the playlist had to be imported, and `status` shows each crate's playlist name.
- **Menu hiccups don't end the wait.** rekordbox greys its menus for a moment while you click around; that, a missing dialog or a slow menu is now waited through, the selection is read only once you pause, and names match however their accents are composed.
- **The stick is read when the export really starts and ends.** The before-snapshot is taken right before the export (a replugged stick is fine), and completion also waits for the stick's library to list the whole playlist.

From the same plugin test, where the assistant's djlib tools stopped working after an update:
- **Updates under a running assistant.** An MCP server started before an update no longer calls the newer background service “older” or stops it. It answers `CLIENT_OUTDATED` with how to restart the session (in Claude Code: `/mcp` → djlib → Reconnect), also when it notices a newer djlib was installed under it. An idle older service is still replaced automatically.
- `djlib upgrade` says how many assistant sessions still run the old djlib, and when the Claude Code plugin needs updating.
- `djlib doctor` flags a Claude Code plugin from another release, with the command that updates it.

## 0.1.0a13

From an end-to-end test run of the Claude Code plugin:
- **A locked Mac is handled quickly and clearly.** Assistants get `{"event": "unlock_mac"}` on stderr at once and `APP_SCREEN_LOCKED` after 30 s instead of a 10-minute silent wait (a terminal still waits visibly). A skipped rekordbox step carries `reason_code`, `set` results say `complete` and `next` (the exact command to finish), and `doctor` shows whether the screen is locked.
- **`--fetch` and `find_sources` agree.** Searches leave out “(Original Mix)” and country tags, which pushed official uploads out of the results (e.g. Phoenix – Lasso on SoundCloud).
- **Re-checks keep the revision** when nothing changed, so printed commands stay valid.
- **Sets without a tracklist** return what listeners named, in set order with times, in `error.details.named_in_comments`; `source-inspect --comments N` and `djlib_source_inspect` return the same list.
- **`crates` shows each crate's rekordbox/USB record**, matching `status`.

## 0.1.0a12

- **Updates just work.** After an update, an older background service that is idle is replaced automatically and the command goes through; only a busy one gets a short note saying to run `djlib service stop` when it's done.
- **Rerunning a set is safe and current.** The same tracklist is re-checked against your library (songs you added since count as owned); an unchanged set reuses its crate and playlist, and a set that gained or lost songs goes into rekordbox as “Name (2)” instead of clashing with the playlist djlib made before.
- **“(Original Mix)” means no special version**: it matches files tagged with the bare title and vice versa; a Radio Edit or remix is still another version.
- **USB failures are failures.** `rekordbox usb` and `set --usb` exit with code 4 when files are missing or out of order. In JSON mode, the click prompt is written to stderr as `{"event": "select_playlist", …}` so an assistant running djlib in the background can tell you which playlist to click.
- `set --when-idle SECONDS` defers the rekordbox import until you are away; `--yes` without `--fetch` and `--usb` with `--when-idle` or `--no-rekordbox` are explained instead of ignored. Titles containing `[` or `]` no longer break the terminal output.
- **`set` works without rekordbox.** Owned/missing, the crate and `--fetch` no longer need rekordbox: when it can't be driven (Linux/Windows, not installed, no Accessibility permission) the rekordbox step is skipped with the reason shown; `--no-rekordbox` skips it on purpose.
- **Faster.** Every command starts about 0.4 s sooner (`djlib version` 0.85 s → 0.2 s) because the CLI no longer loads server code; `--fetch` searches four songs at a time (a 13-track set: 31 s → 11.5 s).
- **Install and update in one line.** `curl -LsSf https://raw.githubusercontent.com/uneasymusings/dj-library-tool/main/install.sh | sh` installs uv if needed, the newest release (bytecode precompiled, so the first command is quick) and FFmpeg via Homebrew, then runs `doctor`. `djlib upgrade` installs the newest release and restarts the background service (`--check` only looks).
- **Claude Code and Codex plugin.** `claude plugin marketplace add uneasymusings/dj-library-tool` then `claude plugin install djlib@dj-library-tool` (or `codex plugin marketplace add …` / `codex plugin add djlib@dj-library-tool`) installs the MCP server and the skill together. The MCP server starts even before `djlib init` and answers with the init command.
- **Leaner for assistants.** MCP exposes 19 core tools by default (`DJLIB_MCP_TOOLS=full` for all 43): tool definitions shrink from 66k to 27.5k characters, and replies are compact JSON. The skill is about 1,100 words instead of 3,000, with details in references. `capabilities` now reports rekordbox automation, USB export, search and downloads accurately and lists the CLI-only commands.
- **A DJ-sized command line.** `djlib --help` shows about 15 commands in Start here / Your library / rekordbox and USB / Settings / Assistants / More; legacy commands still work and are listed in docs/ADVANCED.md. `crates` and `crate` are the names (`collections`/`collection` still work); `djlib --version`; `-w PATH` works anywhere.
- **Short handles.** Crates and request lists accept `last`, their name, or the first 6+ characters of the ID (`djlib crate last`, `djlib rekordbox usb "Friday"`); `--revision` is optional on `requests refresh` and `report`.
- **Onboarding.** `doctor` works before `init`, shows the fix for each failed check (e.g. `brew install ffmpeg`) and exits 1 when FFmpeg is missing; `init` and `scan` warn about FFmpeg up front; `scan` without a path scans every music folder; libraries up to 100,000 files scan in one go (was 10,000). Tracklists accept trailing timestamps (`Artist - Title @ 41:20`) and an unnumbered first line as the set's name.
- **Clearer output.** Errors open with a plain title (“djlib isn't set up yet”, “You didn't pick the playlist in time”) and the code dimmed; long lines wrap under their label; tables keep names and mix versions and show 8-character IDs; one Next block per screen, starting with the step that matters (build the crate, put it on USB); scan failures are grouped by reason; `status` flags crates that are older than their tracklist; a failed USB check is the headline (“don't take this stick yet”) with the unmatched tracks listed.
- The skill's CLI reference covers `set` (files and set links), `--fetch`, `--usb`, `rekordbox usb`, the new error codes and the MCP equivalents.

## 0.1.0a11

- **Sets from a link.** `djlib set https://soundcloud.com/…` or a YouTube set reads the tracklist from the upload's description or chapters, and reads up to 1,000 listener comments: for each “ID” with a time, the screen shows what listeners named around that moment (SoundCloud timed comments; timestamps written in YouTube comments). Hints are evidence only and are never added by themselves.
- **Uploads without a tracklist** (most Boiler Room videos) say so and list what listeners named in the comments, e.g. a fan's timestamped tracklist, as a pointer. Comment mining ignores reactions with a single timestamp, time ranges and sentences that merely contain a dash.
- **`--fetch`: missing songs as MP3.** Searches YouTube and SoundCloud for each missing song, ranks uploads (official artist uploads first; 30-second previews, live recordings, full sets, sped-up versions and unrequested remixes dropped or ranked down), shows the clear matches and downloads them as MP3 after you confirm (`--yes` for scripts). Unclear ones are listed with the best guess, not downloaded. The set is re-checked and the crate built with them.
- **Artist country tags.** Credits such as “Maz (BR)” or “Samm (BE)” match uploads and tags written without the tag, in search, ranking and request matching.
- **MP3 downloads.** Web downloads are saved as MP3 (VBR V0, or copied when the source already is MP3) instead of FLAC, so every CDJ plays them, and the library copy is tagged with the artist and title you asked for. A download the provider refuses is retried once. Quality is the source's; djlib labels them as unverified web audio.
- **1001Tracklists.** Its tracklist pages are only served to browsers, so djlib does not fetch them: paste the page's tracklist into a file (track-number lines and `w/` entries are understood), or let your assistant read it in your browser.
- **Assistants.** New MCP tool `djlib_find_sources` (43 tools); `djlib_source_inspect` can include comments.
- `rekordbox usb` and `set --usb` show how many tracks' key/BPM were read back from the stick.

## 0.1.0a10

- **`djlib set tracklist.txt [--usb]`: the whole workflow in one command.** Checks which songs you own, builds the crate in set order, imports it into rekordbox and, with `--usb`, exports it to your stick and verifies it. One screen shows what made it, what is missing and which other versions you own. Rerunning reuses the list, crate and playlist.
- **`rekordbox usb ID`: crate → USB stick (macOS).** Pushes the crate if rekordbox lacks it, asks you to click its playlist once (rekordbox's browser cannot be scripted), confirms the selection from rekordbox's own export dialog, runs Playlist > Export Playlist > your stick, waits until every file has arrived, then reads the playlist back from the stick's own device library (`export.pdb`, what CDJs load) and checks that each entry, in order, points to a file with your track's exact bytes. Nothing but the requested playlist is exported; djlib never writes the stick itself. The stick is found automatically, or pass `--device`.
- **Clearer next steps.** `status` suggests `set` for a new library, `rekordbox sync` when BPM is missing, and USB export for crates already in rekordbox, and remembers when djlib pushed each crate and last checked it on a stick. Scans, crates and collection views now point to `set`, `rekordbox push` and `rekordbox usb` instead of the older delivery and XML steps.
- **`doctor` checks rekordbox.** It shows the installed version, whether your terminal may control apps (with the setting to change if not), and whether rekordbox's analysis folder was found.
- **Artists in any order.** Request lists match owned songs when a tracklist credits the same artists in another order or with other separators (`A, B` / `B & A` / `A x B` / `A feat. B`, including `Title (feat. B)`); a subset of the artists never matches. Other versions are found the same way, so “you own: Jamie Jones Remix” appears for a reordered credit. A trailing `[ft. X]` in a tracklist is kept as a featured artist rather than dropped as a label.
- **Tracklists.** Lines numbered `03 Artist - Title` (no dot) parse when the numbers run in sequence, while artists like `2 Unlimited` stay intact. Rerunning a tracklist that a newer djlib parses differently creates a new list instead of an idempotency error.
- **Upgrades.** When an older background service is still running after an update, the message names the exact `service stop` command for your workspace.
- **Key from the stick.** A verified USB export also brings rekordbox's key and BPM for those tracks into your catalog, read from the stick's device library, so no XML export window is needed for them.
- **Never the wrong playlist.** A rekordbox playlist with the crate's name is trusted only if djlib pushed that crate there; otherwise its tracks and order are checked against one XML export first. If it differs (an older version of the set, or your own playlist), djlib stops with `APP_PLAYLIST_NAME_TAKEN` before importing or exporting anything.
- **Locked screen.** rekordbox automation reports `APP_SCREEN_LOCKED` instead of a confusing focus failure, and `--when-idle` waits until the Mac is unlocked as well as idle.
- **macOS download cleanup.** Stopping a finished download no longer fails with `PermissionError` when its process group has already exited (an intermittent macOS CI failure).
- **Unreadable menus.** When rekordbox's playlist menu cannot be read, `push` learns and confirms playlists from one XML export instead of importing again.

## 0.1.0a9

- **No more `--workspace`.** The first `init` becomes your default workspace; `djlib use PATH` switches it and `djlib use` shows it (`DJLIB_WORKSPACE` still wins). Stored in `~/.config/djlib/workspace` (Windows: `%APPDATA%\djlib\workspace`).
- **`djlib status`.** One screen with tracks, BPM/key coverage, recent request lists (owned/missing, lists needing a re-check), recent crates and whether each is already a rekordbox playlist (read from rekordbox's menu without focusing it), plus the next commands to run. Backed by `GET /summary`.
- **`rekordbox pull --when-idle SECONDS`** waits until you are away before the brief XML export that brings in musical key.

## 0.1.0a8

Background by default: less of the user's screen and time.

- **rekordbox analysis in the background.** `rekordbox sync` reads rekordbox's own analysis files (beat grid and cues, read-only, no window and no database access), matched by unique file name; after the first sync the coordinator repeats it every two minutes, incrementally (about 0.1 s for 1,160 files). On a real library its BPM matched rekordbox's XML for every comparable track. Key still comes from `rekordbox pull` (one brief XML export). `djlib_import_rekordbox_analysis` without a path performs the sync.
- **Faster, quieter `rekordbox push`.** One import per crate, confirmed by reading rekordbox's menu without focusing it; no XML polling (`--verify` adds a single export). Push several collections at once, push a request list directly with `--request`, and defer until the keyboard and mouse are idle with `--when-idle SECONDS`. Existing playlists are not imported twice; Unicode playlist names are kept. A request list became a rekordbox playlist in 9.5 s with rekordbox in front for 8.8 s.
- **Faster scans.** Each new file is decoded once instead of twice (validation and fingerprint share one decode), bytes already in the catalog are not decoded again, and up to four files are decoded ahead in parallel.
- **Untagged files.** Scans label untagged files from names like `03 - Artist - Title (Mix).mp3` (identity stays byte-based); rescans relabel earlier “Unknown artist” entries; request lists match them as `file_name_labels`.
- **Sturdier discovery.** A failed health probe is retried briefly (0.2 s, then 0.5 s) before djlib concludes the coordinator is gone, unless nothing is recorded or a different coordinator answered. Discovery now records why it failed, and the Windows lifecycle test reports that reason first. The intermittent Windows failure seen since a6 has no proven root cause yet.
- **Coordinator upkeep.** A coordinator started implicitly by a command exits after 30 idle minutes with no queued or running jobs; `service start` (used before assistant sessions) keeps running.
- **Assistant fast paths.** The skill now opens with one-command flows and computer etiquette (`--when-idle`, batching, no UI polling).

## 0.1.0a7

Tracklist-to-crate workflow, rekordbox analysis import, terminal experience, local review page and everyday catalog fixes. The JSON envelope, MCP tools and HTTP routes are unchanged for captured output.

- **Tracklist → crate.** `requests create --text FILE` turns a pasted tracklist into a request list (numbering, timestamps and labels stripped; headings name the list; skipped lines reported). Missing songs show which other versions you own. `requests collect ID` (MCP `djlib_collect_request`, `POST /requests/{id}/collection`) queues an ordered collection of the owned songs.
- **djlib drives rekordbox (macOS).** `rekordbox push COLLECTION_ID` imports a crate through rekordbox's own File > Import > Import Playlist (pointing at your original files, so existing analysis and cues are reused), waits for rekordbox's analysis, verifies the playlist's members from File > Export Collection in xml format, and pulls BPM/key into the catalog; `rekordbox pull` refreshes analysis. No direct database access; keystrokes are sent only when rekordbox and the expected dialog have focus. Verified live on rekordbox 7.2.19: a 28-track and a 55-track crate (55/55 analyzed).
- **rekordbox analysis import.** `import-rekordbox XML` (MCP `djlib_import_rekordbox_analysis`, `POST /analysis/rekordbox`) reads BPM/key from a rekordbox Collection XML export, matched by exact file path to originals or prepared working copies, as unverified `rekordbox_analysis` annotations that never overwrite values you set. Library rows and collection pages include a `dj` summary, and terminal tables show BPM/Key.
- **Large libraries:** `requests create/refresh` keep hash-checking matches in bounded batches until each is verified, instead of stopping at the per-call 1 GiB budget; the terminal shows such matches as “not checked” rather than unavailable. A real library of several hundred tracks (mostly 24-bit FLAC) indexed in 11 minutes with no failures.
- **`delivery plan` flags:** `--collection`, `--workflow`, `--app-version` (plus `--name`, `--player`, `--full`) replace the JSON file for the common case.
- **Readable terminal output.** In an interactive terminal, commands render tables, job cards, delivery stage checklists and copy-pasteable next steps; errors go to stderr with a recovery hint. Output stays the JSON envelope when piped or captured, with `--json` (before or after the subcommand) or with `DJLIB_OUTPUT=json`. Generated assistant sessions set `DJLIB_OUTPUT=json`.
- **Live job progress.** `scan`, `start`, `export`, `delivery prepare`, `delivery verify-app`, passed analysis observations and `organize collection` follow their job with a progress bar in a terminal; Ctrl-C detaches and the job keeps running. New `jobs watch ID` follows any job until it finishes.
- **Fewer manual steps in a terminal.** `--key` is generated when omitted (JSON output still requires it); `scan` without a path uses the only allowed root; `delivery observe ID` without `--file` asks what you saw and fills counts and recording IDs from the frozen manifest after you confirm.
- **Review page.** `djlib ui` opens a local browser page for the library (with BPM/key readouts), request lists (owned, missing, other versions, pick a version, build a crate), collections, delivery checklists and jobs. Only its static files load without the token; data calls use the existing authenticated routes under a strict Content-Security-Policy.
- **Grouped help** along the workflow (start here, library, requests, DJ app and USB, jobs, assistants) with shorter command descriptions.
- **Search** matches every word and ignores case and accents (`bjork` finds Björk, `royksopp` finds RØYKSOPP); the library is ordered by artist and title instead of internal IDs.
- **Mix names in titles.** “Rain (Extended Mix)” matches a request for “Rain” + “Extended Mix” (`equivalent_labels`), and building a collection from identical bytes with equivalent labels reuses the cataloged recording instead of failing. Different mixes still never match.
- **Scans** read WAV RIFF INFO artist/title, skip djlib's own workspace folders when the workspace sits inside a music root, and skip links that leave the allowed folders instead of failing the whole scan. Skipped counts appear in `result.skipped_files`.
- **Fixes:** a busy coordinator is no longer reported as absent: discovery waits up to 5 seconds for its health reply instead of 1 (a stopped coordinator still fails immediately), addressing intermittent Windows lifecycle-test failures; relative CLI paths resolve in the CLI's working directory rather than the coordinator's; `jobs wait` on a paused job exits 4 instead of 0; `jobs items --state` rejects unknown states; `demo` refuses to add tones to a real library; M3U labels keep the version; `usb-preflight` gives a next step that matches its result; clearer `WORKSPACE_REQUIRED`, `DELIVERY_STALE`, `EXISTING_IDENTITY_CONFLICT` and not-found messages; Ctrl-C prints a short note instead of a traceback; tracebacks no longer show local variables.

## 0.1.0a6

Published [v0.1.0a6](https://github.com/uneasymusings/dj-library-tool/releases/tag/v0.1.0a6) on **2026-10-05 at 07:14:53 UTC**. The [release matrix](https://github.com/uneasymusings/dj-library-tool/actions/runs/37275004527) passed all six OS/Python jobs and artifact packaging. An independent anonymous public installation verified package hashes, installed bytes, complete skill resources, actual MCP calls with all 40 tool schemas exposed and three original tones. An installed a3-to-a6 demo-copy compatibility check preserved all existing data; no schema migration was needed. Local source validation passed 518 tests with five Windows-only skips; Ruff passed 96 files. See [validation](docs/VALIDATION.md) for exact evidence and the earlier unresolved Windows discovery failure; subsequent passing matrices do not establish its cause.

- Startup waits for authenticated coordinator readiness for up to 30 seconds under a 45-second startup lock, instead of the earlier 12-second readiness window.
- Startup reports `SERVICE_START_BUSY`, `SERVICE_START_FAILED` or `SERVICE_START_TIMEOUT` with distinct recovery guidance. It does not resubmit a music operation or repeatedly spawn children within one attempt.
- Corrected the Windows MCP SDK error assertion and clarified that lossy compatibility encoding can reduce fidelity.

The 40-tool API and external Windows coordinator-start workflow are retained. a4 and a5 tags remain immutable, unpublished candidates; their historical tests are not final a6 release proof.

## 0.1.0a5 — unpublished candidate

Local validation passed 513 tests with five Windows-only skips; Ruff passed 96 files and the installed a5 wheel passed actual MCP calls with all 40 tool schemas exposed and three original tones. The release candidate failed Windows checks involving an incorrect SDK `is_error` assertion and the coordinator not becoming ready within the 12-second window. The underlying cause of the startup delays was not established. The tag is preserved and unpublished; no public artifact audit passed. The 40-tool API and catalog/delivery features below carry forward from the unpublished a4 candidate; its checks do not validate the Windows startup fix.

- Generated Windows `launch.py` starts the workspace coordinator before launching the assistant host. Manual MCP registration requires an external `djlib --workspace PATH service start` first.
- Windows MCP cold start returns `COORDINATOR_START_REQUIRED` rather than spawning a coordinator inside the host's Windows Job Object. The engine does not try to escape that job or its lifecycle controls.
- Delivery guidance requires the app's About version or native XML version rather than treating bundle build metadata as the actual app version.

The a4 tag is preserved but unpublished: its release was cancelled after confirming that MCP SDK cleanup could terminate a coordinator spawned inside the Windows job. See [validation](docs/VALIDATION.md) for historical candidate evidence and remaining gates.

## 0.1.0a4 — unpublished candidate

Local validation passed 498 tests with four Windows-only skips; Ruff checks passed for 95 files. The installed-wheel smoke check passed actual MCP calls with all 40 tool schemas exposed and three original tones. The production-change matrix passed all six jobs, but the later release candidate was cancelled after the Windows coordinator-lifetime blocker. Tag `039f1ca` remains unchanged and unpublished; no public a4 artifact audit passed. Historical a3 evidence is a separate baseline.

- Added paginated catalog and saved collection/request/delivery discovery, explicit additive music-root configuration, and field-level CLI input errors. Collection native state is `not_tracked_here`, not an inferred import/export result.
- Corrected new recording identity handling for symbol-only labels and untagged files. Existing incorrect merges are not automatically repaired.
- Added explicit durable reconciliation for changed catalog locations: `tag_only` checks decoded audio and stream properties; `replace_audio` preserves history and uses the new bytes' identity. Old collection revisions and annotations are not silently upgraded or inherited.
- Moved organization, passed analysis/native-export observations and app verification into durable jobs with item progress and generation-fenced evidence commits. Native-check retries derive their key from the complete intent; completed receipts point to saved delivery evidence, not a fresh readiness result.
- Allowed full local preparation without a physical pilot. Invalid supplied pilot claims still fail; native/device/playback readiness gates remain. Pilot and full working copies remain separate.
- Added bounded, read-only Windows partition-style queries; query failures preserve known volume identity and leave partition style unknown.
- Added checked catalog backups before automatic schema upgrades. This backs up the engine catalog only, not music or native DJ databases, and does not provide a one-command restore workflow.

No new native Serato, real-music, USB export or hardware playback validation is claimed. See [status](docs/STATUS.md) for pending release checks.

## 0.1.0a3

This alpha separates local library preparation, native app import, native USB export and hardware playback. A file transfer or M3U/XML artifact cannot mark a DJ USB ready.

- Added app-only rekordbox and Serato delivery workflows that need no player/controller model. Player-specific USB preparation remains a separate workflow.
- Added frozen collection/annotation snapshots, isolated working copies, format checks, explicit native observations, fresh app-file verification and read-only device identity/hash checks.
- Added read-only native rekordbox XML comparison for exact paths, playlist membership/order and exported app version. This compares a snapshot; it never advances readiness or opens media paths from XML.
- Added durable exact-recording requests, owned-file matching, explicit unknown/ambiguous versions, selected-source outcomes and missing-track reports.
- Added revisioned annotations, BPM/key provenance, notes/categories/roles/energy and ordered collections from existing catalog IDs. Explicit metadata travels to working-copy tags/comments; originals remain untouched.
- Added fair job scheduling, supported JavaScript runtime selection and 34 MCP workflow tools with corresponding JSON CLI commands and strict input contracts.
- Added explicit coordinator version checks before requests, preventing a new CLI from silently using an older running engine while preserving status/capabilities/shutdown access.
- Added database migrations preserving the a2 catalog and packaged assistant setup/skill resources. CI requires FFmpeg/ffprobe on Linux, macOS and Windows across Python 3.12/3.13; release drafting waits for this matrix.
- Corrected Windows temporary-copy flushing and file identity checks. USB readback uses held directory/file handles and rejects reparse points; filesystem and hardware validation remain separate from CI.

Before upgrading, stop the coordinator for the library workspace and preserve a backup of its engine catalog/configuration. Installation does not replace music or native DJ databases. Start the updated engine and run `doctor`; packaged migrations apply when its catalog opens. Regenerate a separate assistant session to receive the new tools and skill. Existing sessions/configuration remain unchanged.

Native import, musical BPM/key/grid review, cues, native export and eject remain actions in rekordbox/Serato. Serato native import, physical USB export and player playback need separate supervised validation. This release does not add automatic acoustic set recognition, exhaustive artist catalogs, Soulseek, automatic genre/energy inference or a standalone assistant model. See [coverage](docs/COVERAGE.md) and [validation](docs/VALIDATION.md).

## 0.1.0a2

Published the local engine, JSON CLI, 16 MCP tools, migrations, complete assistant skill, public selected-recording downloads, explicit collections, generic handoff artifacts and read-only USB preflight. The release included original-tone demos and separate Codex/Claude session setup.
