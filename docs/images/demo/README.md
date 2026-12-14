# GitHub walkthroughs

[Back to djlib](../../../README.md) · [Try the interactive demo](https://uneasymusings.github.io/dj-library-tool/preview/)

These five terminal clips use djlib 0.1.0a22 and short excerpts from published tracklists. Each one checks a set and opens its crate. The files are generated tones. Ownership, BPM and key are examples. The recordings show real command output, edited for pacing.

| DJ | Selection source | What this demo shows |
| --- | --- | --- |
| Avalon Emerson | [Artist-linked 9000Streams Studio Mix](https://www.avalonemerson.com/) · [video](https://www.youtube.com/watch?v=zn-Mpr9CPkc) | Four exact matches, one other mix, two missing, one ID |
| Ben UFO | [Official Boiler Room London mix, 21 September 2010](https://music.apple.com/us/album/boiler-room-ben-ufo-in-london-sep-21-2010-dj-mix/1549936423) | Three exact matches, one other mix, two missing, two IDs |
| Four Tet | [Official Lollapalooza 2024 upload](https://www.youtube.com/watch?v=C2f_OA2Ce14) | Four exact matches, two other mixes, two missing |
| Floating Points | [NTS, 10 February 2025](https://www.nts.live/shows/floating-points/episodes/floating-points-10th-february-2025) | Four exact matches, one other mix, three missing |
| Skrillex | [Official QUEST FOR FIRE Basement Set chapters](https://www.youtube.com/watch?v=hb0XLX0b4Y4) | Five exact matches; three unavailable recordings remain out of the crate |

Selections are intentionally short and are not complete set tracklists. Four Tet's selection also uses the earlier recorded identification run documented in the [a20-tagged README](https://github.com/uneasymusings/dj-library-tool/blob/v0.1.0a20/README.md). Avalon uses published description entries preserved in the repository. Apple Music's `[Mixed]` suffixes are omitted. NTS timestamps behind supporter access are neither used nor inferred. NTS's spelling of Minnie Riperton and Source Direct's “Secret Liaisons” is corrected using [Apple Music](https://music.apple.com/us/song/1444020200) and [Source Direct's Bandcamp](https://sourcedirectmusic.bandcamp.com/album/secret-liaisons).

The [video downloads](https://github.com/uneasymusings/dj-library-tool/releases/tag/v0.1.0a22) have playback controls. See the [reproduction scripts](../../../scripts/showcase/README.md) for recording details and the JetBrains Mono license.

## Watch the walkthroughs


<p align="center">
  <a href="https://github.com/uneasymusings/dj-library-tool/releases/download/v0.1.0a22/gray-demo-avalon-emerson.mp4"><img src="avalon-emerson.gif" width="100%" alt="Avalon Emerson walkthrough: check an eight-track selection, distinguish owned records and another mix, find missing tracks, then inspect crate prep."></a>
</p>

**Avalon Emerson / 9000Streams.** Exact mixes, missing records, and a crate with a clear next step. [Watch MP4](https://github.com/uneasymusings/dj-library-tool/releases/download/v0.1.0a22/gray-demo-avalon-emerson.mp4) · [Still image](avalon-emerson-poster.png) · [Set source](https://www.youtube.com/watch?v=zn-Mpr9CPkc) · [Open this set in the demo](https://uneasymusings.github.io/dj-library-tool/preview/#/sets/request_db35a700d0a1417993a2a99689ff919c)

<details>
<summary><b>Ben UFO</b> — an ID stays an ID; another mix stays out</summary>
<br>
<img src="ben-ufo.gif" width="100%" alt="Ben UFO walkthrough: two unknown IDs remain unnamed, the Cassy remix stays distinct from the original, and only exact owned tracks enter the crate.">

Selected tracks from **Boiler Room London, 21 September 2010**. The demo leaves the two IDs unnamed and keeps the wrong mix out of the crate. [Watch MP4](https://github.com/uneasymusings/dj-library-tool/releases/download/v0.1.0a22/gray-demo-ben-ufo.mp4) · [Still image](ben-ufo-poster.png) · [Published tracklist](https://music.apple.com/us/album/boiler-room-ben-ufo-in-london-sep-21-2010-dj-mix/1549936423) · [Open this set in the demo](https://uneasymusings.github.io/dj-library-tool/preview/#/sets/request_a7020bcbf173494cae3a8ba42824a486)
</details>
<details>
<summary><b>Four Tet</b> — a festival tracklist becomes a practical crate</summary>
<br>
<img src="four-tet.gif" width="100%" alt="Four Tet walkthrough: selected Lollapalooza tracks checked against a demo library, with two alternate mixes excluded and a prep view for the exact matches.">

Selected tracks from **Lollapalooza 2024**. The original recordings of “Goblin” and “In Your Head” do not substitute for the requested edits. [Watch MP4](https://github.com/uneasymusings/dj-library-tool/releases/download/v0.1.0a22/gray-demo-four-tet.mp4) · [Still image](four-tet-poster.png) · [Set source](https://www.youtube.com/watch?v=C2f_OA2Ce14) · [Open this set in the demo](https://uneasymusings.github.io/dj-library-tool/preview/#/sets/request_724ec0dd443844eda5e00cf12a981714)
</details>
<details>
<summary><b>Floating Points</b> — radio discoveries, missing records, saved BPM/key</summary>
<br>
<img src="floating-points.gif" width="100%" alt="Floating Points walkthrough: selected NTS tracks become an ownership check and a crate with explicit saved-analysis gaps.">

Selected tracks from **NTS, 10 February 2025**, supplied as a copied text file. The clip shows ownership and saved-analysis gaps; it does not imply direct NTS-link import. [Watch MP4](https://github.com/uneasymusings/dj-library-tool/releases/download/v0.1.0a22/gray-demo-floating-points.mp4) · [Still image](floating-points-poster.png) · [Published tracklist](https://www.nts.live/shows/floating-points/episodes/floating-points-10th-february-2025) · [Open this set in the demo](https://uneasymusings.github.io/dj-library-tool/preview/#/sets/request_9c6f4b54af5948dfbd61a2f19946d9e2)
</details>
<details>
<summary><b>Skrillex</b> — prep the exact recordings you own</summary>
<br>
<img src="skrillex.gif" width="100%" alt="Skrillex walkthrough: a selection from the official Quest For Fire Basement Set, with five exact demo-library matches and the unavailable VIP excluded.">

Selected chapters from **QUEST FOR FIRE Basement Set**. Five exact matches enter this demo crate; the unavailable VIP is not replaced with another recording. [Watch MP4](https://github.com/uneasymusings/dj-library-tool/releases/download/v0.1.0a22/gray-demo-skrillex.mp4) · [Still image](skrillex-poster.png) · [Official set and chapters](https://www.youtube.com/watch?v=hb0XLX0b4Y4) · [Open this set in the demo](https://uneasymusings.github.io/dj-library-tool/preview/#/sets/request_c5e238332f1b4d8dbec7b6a206184e48)
</details>
