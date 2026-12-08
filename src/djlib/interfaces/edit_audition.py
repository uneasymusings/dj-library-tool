"""Build a local two-deck listening page from catalog-verified audio."""

import html
import tempfile
from pathlib import Path

from djlib.application.gig_book import title
from djlib.audio.file_identity import is_cloud_placeholder
from djlib.audio.inspection import checksum
from djlib.domain.errors import AppError


def card(workspace, track, side):
    for value in track["locations"]:
        try:
            path = workspace.authorize(value)
            if not is_cloud_placeholder(path) and checksum(path) == track["sha256"]:
                break
        except (OSError, AppError):
            continue
    else:
        raise AppError("FILE_UNAVAILABLE", f"Scan or reconnect the exact file for edit {side}.")
    dj, analysis = track["dj"], track["analysis"]
    details = [
        f"{track['properties']['duration_seconds']:.1f} s",
        f"{dj['bpm'] or '—'} BPM",
        f"Key {dj['key'] or '—'}",
    ]
    for field, label in (("hot_cues", "hot cues"), ("memory_cues", "memory cues")):
        value = analysis.get(field)
        if value is not None:
            details.append(f"{len(value) if isinstance(value, list) else value} {label}")
    return f"""<section><h2>{side} · {html.escape(title(track))}</h2>
    <p>{html.escape(" · ".join(details))}</p><code>{track["sha256"][:12]}</code>
    <audio controls preload="metadata" src="{html.escape(path.as_uri(), quote=True)}"></audio>
    <button data-from="intro">Intro</button><button data-from="outro">Last 30 seconds</button>
    <button data-from="switch">Switch here</button></section>"""


def audition_page(workspace, tracks):
    sections = "".join(
        card(workspace, track, side) for side, track in zip(("A", "B"), tracks, strict=True)
    )
    folder = workspace.exports / "auditions"
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=folder, suffix=".html", prefix="edits-", mode="w", encoding="utf-8", delete=False
    ) as out:
        out.write(
            """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Compare edits · djlib</title><style>
body{max-width:56rem;margin:5vh auto;padding:1.2rem;font:16px Inter,system-ui,sans-serif;
background:#16181a;color:#eee}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(20rem,100%),1fr));gap:1rem}
section{padding:1.2rem;border:1px solid #777;border-radius:.4rem}
audio{display:block;width:100%;margin:1rem 0}
button{font:inherit;padding:.5rem;margin:.2rem}code{color:#febd54}</style>
<h1>Compare edits</h1><main>"""
            + sections
            + """</main><p role="status"></p><script>
const players = Array.from(document.querySelectorAll('audio'));
for (const player of players) {
  player.addEventListener('play', () => players.filter(p => p !== player).forEach(p => p.pause()));
}
document.querySelectorAll('button').forEach(button => button.onclick = async () => {
  const player = button.closest('section').querySelector('audio');
  const other = players.find(p => p !== player);
  const at = button.dataset.from;
  try {
    await player.play();
    const t = at === 'intro' ? 0 : at === 'outro' ? player.duration - 30 : other.currentTime;
    player.currentTime = Math.max(0, Math.min(player.duration, t));
    document.querySelector('[role=status]').textContent = '';
  } catch {
    document.querySelector('[role=status]').textContent = 'Unable to play this local audio file.';
  }
});
</script></html>"""
        )
    return Path(out.name)


def edit_choice(tracks, pick, crate):
    revisions = [row["asset_revision_id"] for row in tracks]
    chosen = {"a": revisions[:1], "b": revisions[1:], "both": revisions}[pick]
    existing = [row["asset_revision_id"] for row in crate["tracks"]]
    if not set(existing).intersection(revisions):
        raise AppError(
            "EDITS_OUTSIDE_CRATE", "Choose a base crate containing at least one of these edits."
        )
    if pick == "both" and set(revisions).issubset(existing):
        return existing
    position = next(i for i, ref in enumerate(existing) if ref in revisions)
    return (
        existing[:position] + chosen + [ref for ref in existing[position:] if ref not in revisions]
    )
