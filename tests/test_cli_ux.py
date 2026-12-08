"""What a DJ meets first: the command map, short handles, doctor, defaults and messages."""

import json
import shutil
import sys

import pytest
from pydantic import BaseModel, ValidationError, field_validator
from typer.testing import CliRunner

from djlib import __version__
from djlib.application import identification
from djlib.domain.contracts import ControlRequest
from djlib.domain.errors import AppError
from djlib.domain.request_contracts import RequestResolution
from djlib.interfaces import cli, handles, upgrade_cli
from djlib.interfaces.cli import app as cli_app
from djlib.interfaces.validation import validation_message
from tests.test_delivery_transports import assert_envelope
from tests.test_headline_workflow import build

PANELS = {
    "Start here": ["init", "scan", "set", "identify", "status", "doctor"],
    "Your library": [
        "library",
        "crates",
        "crate",
        "playlist",
        "requests",
        "rip",
        "shop",
        "shazam",
        "ui",
        "rules",
        "edits",
        "inbox",
        "b2b",
    ],
    "rekordbox and USB": ["gig", "rekordbox", "usb"],
    "Settings": ["use", "roots", "upgrade"],
    "Assistants": ["setup-agent", "mcp"],
    "More": ["jobs", "service", "reviews"],
}
HIDDEN = [
    *("plan", "start", "export", "import-rekordbox", "usb-preflight", "delivery", "organize"),
    *("reconcile", "download", "source-inspect", "schemas", "capabilities", "version"),
    *("collections", "collection", "demo", "completion", "sets"),
]


def run(*arguments, workspace=None, pretty=False, columns=120):
    # CI runners (GITHUB_ACTIONS, FORCE_COLOR) make Rich colour help text; tests read plain text.
    env = {
        "DJLIB_OUTPUT": "pretty" if pretty else None,
        "COLUMNS": str(columns),
        "NO_COLOR": "1",
        "FORCE_COLOR": None,
        "GITHUB_ACTIONS": None,
        "TTY_COMPATIBLE": None,
        "TTY_INTERACTIVE": None,
    }
    prefix = ["--workspace", str(workspace)] if workspace is not None else []
    return CliRunner(env=env).invoke(cli_app, [*prefix, *map(str, arguments)])


def visible_panels(*path: str) -> dict[str, list[str]]:
    """Help panels and their commands, in help order, read from the CLI itself.

    Independent of how a platform's console draws the boxes.
    """
    import click
    import typer.main

    group = typer.main.get_command(cli_app)
    context = click.Context(group)
    for name in path:
        group = group.get_command(context, name)
        context = click.Context(group, parent=context)
    found: dict[str, list[str]] = {}
    for name in group.list_commands(context):
        command = group.get_command(context, name)
        if not command.hidden:
            panel = getattr(command, "rich_help_panel", None) or "Commands"
            found.setdefault(panel, []).append(name)
    return found


# -- the command map --------------------------------------------------------------------------


def test_help_shows_only_what_a_dj_needs_in_journey_panels():
    reply = run("--help", columns=80)
    assert reply.exit_code == 0
    found = visible_panels()
    assert found == PANELS and list(found) == list(PANELS)
    listed = {name for names in found.values() for name in names}
    assert listed.isdisjoint(HIDDEN)
    assert "--install-completion" not in reply.output
    assert "--version" in reply.output
    epilog = " ".join(reply.output.split())
    # The headline jobs first: a set link, your Shazams, a tracklist you copied.
    # djlib set paste on a Mac; elsewhere djlib set -, which asks for what was copied.
    assert f"New here? djlib set 'LINK' · djlib shazam status · {cli.COPIED}" in epilog
    assert f"More commands: {cli.ADVANCED_URL}" in epilog
    assert cli.ADVANCED_URL.startswith("https://github.com/")
    tagline = "Every track in a set, checked against your music, into rekordbox and onto USB."
    lines = [line.strip() for line in reply.output.splitlines()]
    # Windows runners draw Rich one column narrower (no VT console), so it may wrap there.
    assert "⣠⣴⣿⣦⣄ djlib" in lines and tagline in epilog
    assert max(len(line) for line in reply.output.splitlines()) <= 80


def test_set_help_says_when_a_link_is_listened_to():
    reply = run("set", "--help", columns=80)
    assert reply.exit_code == 0, reply.output
    said = " ".join(reply.output.split())
    assert (
        "A link whose tracklist is missing, has IDs or names too few songs is listened to "
        "(see djlib identify)." in said
    )
    assert max(len(line) for line in reply.output.splitlines()) <= 80


@pytest.mark.parametrize("command", HIDDEN)
def test_hidden_commands_still_work(command):
    reply = run(command, "--help")
    assert reply.exit_code == 0, reply.output
    assert "Usage:" in reply.output


def test_sets_is_another_name_for_requests(live_workspace):
    """Every screen calls them sets; `djlib sets` lists them as `djlib requests` does."""
    workspace = live_workspace.root
    assert run("init", workspace=workspace).exit_code == 0
    listed = json.loads(run("sets", workspace=workspace).stdout)["result"]
    same = json.loads(run("requests", "list", workspace=workspace).stdout)["result"]
    assert {**listed, "snapshot_at": None} == {**same, "snapshot_at": None}
    pretty = run("sets", pretty=True, workspace=workspace).stdout
    assert pretty == run("requests", pretty=True, workspace=workspace).stdout
    assert "No sets checked yet" in pretty
    assert run("sets", "get", "--help").exit_code == 0


def test_advanced_doc_lists_every_hidden_command():
    from pathlib import Path

    text = (Path(__file__).parents[1] / "docs" / "ADVANCED.md").read_text(encoding="utf-8")
    for command in HIDDEN:
        assert f"djlib {command}" in text, command


def test_version_flag_and_hidden_completion_command():
    reply = run("--version")
    assert reply.exit_code == 0 and reply.output.strip() == f"djlib {__version__}"
    script = run("completion", "zsh")
    assert script.exit_code == 0 and "_DJLIB_COMPLETE" in script.output


def test_requests_subcommands_follow_the_workflow_and_keys_are_hidden():
    found = visible_panels("requests")
    assert found["Commands"] == ["create", "get", "collect", "refresh", "report", "resolve", "list"]
    for command in (["scan"], ["export"], ["start"], ["delivery", "prepare"]):
        text = run(*command, "--help").output
        assert "--key" not in text, command
    assert "idempotency" not in run("--help").output.lower()


def test_help_text_wraps_cleanly_on_every_platform():
    """Summaries fit one line of the command list, and no paragraph is hard-wrapped.

    Hard line breaks inside help paragraphs leave orphan words wherever the console's width
    differs (Windows consoles use one column less); short single-line paragraphs don't.
    """
    import click
    import typer.main

    def visit(group, context, path=()):
        for name in group.list_commands(context):
            command = group.get_command(context, name)
            if command.hidden:
                continue
            text = (command.help or "").strip()
            paragraphs = [part.strip() for part in text.split("\n\n") if part.strip()]
            summary = paragraphs[0] if paragraphs else ""
            assert len(summary) <= 60, (*path, name, summary)
            assert all("\n" not in part for part in paragraphs), (*path, name)
            for parameter in command.params:
                if not getattr(parameter, "hidden", False) and parameter.help:
                    assert "\n" not in parameter.help.strip(), (*path, name, parameter.name)
            if isinstance(command, click.Group):
                visit(command, click.Context(command, parent=context), (*path, name))

    group = typer.main.get_command(cli_app)
    visit(group, click.Context(group))


def test_json_and_workspace_options_work_after_the_subcommand(tmp_path, monkeypatch, capsys):
    hoisted = cli.hoisted
    assert hoisted(["library", "-w", "lib", "--json"]) == ["-w", "lib", "--json", "library"]
    assert hoisted(["--json", "version", "--json"]) == ["--json", "version"]
    assert hoisted(["scan", "--workspace=lib", "music"]) == ["--workspace=lib", "scan", "music"]
    assert hoisted(["-w", "lib", "scan"]) == ["-w", "lib", "scan"]
    assert hoisted(["set", "x", "--", "-w", "y"]) == ["set", "x", "--", "-w", "y"]
    monkeypatch.setenv("DJLIB_OUTPUT", "pretty")
    missing = tmp_path / "elsewhere"
    monkeypatch.setattr(sys, "argv", ["djlib", "library", "--workspace", str(missing), "--json"])
    with pytest.raises(SystemExit) as exited:
        cli.main()
    assert exited.value.code == 2
    error = json.loads(capsys.readouterr().out)["error"]
    assert error["code"] == "WORKSPACE_REQUIRED" and str(missing.resolve()) in error["message"]


# -- crates and short handles -----------------------------------------------------------------


class FakeLists:
    """The saved-list endpoints, newest first, paged two at a time, and ``/latest`` (the newest
    one unless ``latest`` names another: a set checked again)."""

    def __init__(self, kind, rows, latest=None):
        self.kind, self.rows, self.calls, self.latest = kind, rows, [], latest

    def request(self, method, path, *, params=None, data=None):
        if path == "/latest":
            newest = self.latest or (self.rows[0][f"{self.kind}_id"] if self.rows else None)
            return {"result": {f"{self.kind}_id": newest}}
        self.calls.append(params)
        terms = (params or {}).get("query", "").casefold().split()
        field = f"{self.kind}_id"
        hits = [
            row
            for row in self.rows
            if all(term in row["name"].casefold() or term in row[field] for term in terms)
        ]
        start = int(params.get("after") or 0)
        limit = min(int(params["limit"]), 2)
        page = hits[start : start + limit]
        more = start + limit < len(hits)
        key = "collections" if self.kind == "collection" else "requests"
        return {"result": {key: page, "next_cursor": str(start + limit) if more else None}}


def crates(*named):
    return FakeLists(
        "collection",
        [{"collection_id": f"collection_{hexa:0<32}", "name": name} for hexa, name in named],
    )


def test_handles_accept_ids_last_names_and_prefixes():
    lists = crates(
        ("bbb222", "Warm-up"),
        ("eee555", "Friday Early"),
        ("bbb333", "Friday Late"),
        ("aaa111", "Friday"),
    )

    def full(hexa):
        return f"collection_{hexa:0<32}"

    assert handles.resolve(lists, "collection", full("c" * 32)) == full("c" * 32)
    assert lists.calls == []  # a full ID needs no lookup
    assert handles.resolve(lists, "collection", "last") == full("bbb222")
    # "friday" matches three crates; the exact name is on the second page of results.
    assert handles.resolve(lists, "collection", "friday") == full("aaa111")
    assert lists.calls[-1]["after"] == "2"
    assert handles.resolve(lists, "collection", "WARM-UP") == full("bbb222")
    assert handles.resolve(lists, "collection", " Friday late ") == full("bbb333")
    assert handles.resolve(lists, "collection", "bbb333") == full("bbb333")
    assert handles.resolve(lists, "collection", "collection_BBB222") == full("bbb222")
    # `last` is what /latest names: the crate of the set checked again, not the newest made.
    lists.latest = full("aaa111")
    assert handles.resolve(lists, "collection", "last") == full("aaa111")


def test_handles_report_unknown_and_ambiguous_values():
    lists = crates(("abc123", "Friday"), ("abc124", "Friday"), ("ddd444", "Sunday"))
    with pytest.raises(AppError) as error:
        handles.resolve(lists, "collection", "Friday")
    assert error.value.code == "AMBIGUOUS"
    # The IDs as the terminal prints them, not the long ones.
    assert "Friday (abc12300); Friday (abc12400)" in error.value.message
    assert "collection_" not in error.value.message and "2 crates" in error.value.message
    with pytest.raises(AppError) as error:
        handles.resolve(lists, "collection", "abc12")
    assert error.value.code == "NOT_FOUND"  # five characters is too short to be a prefix
    with pytest.raises(AppError) as error:
        handles.resolve(lists, "collection", "Saturday")
    assert error.value.code == "NOT_FOUND" and "djlib crates" in error.value.message
    requests = FakeLists("request", [])
    with pytest.raises(AppError) as error:
        handles.resolve(requests, "request", "last")
    assert error.value.code == "NOT_FOUND"
    with pytest.raises(AppError) as error:
        handles.resolve(requests, "request", "Tonight")
    assert error.value.message.startswith(
        "No set matches “Tonight”. List them with: djlib requests."
    )
    assert "request list" not in error.value.message
    # IDs alike in their first 8 characters show as many as tell them apart.
    alike = FakeLists(
        "request",
        [
            {"request_id": f"request_{hexa:0<32}", "name": "Shazam"}
            for hexa in ("5bd95c9b1", "5bd95c9b2")
        ],
    )
    with pytest.raises(AppError) as error:
        handles.resolve(alike, "request", "Shazam")
    assert "matches 2 sets: Shazam (5bd95c9b1000); Shazam (5bd95c9b2000)" in error.value.message


def test_crates_and_crate_render_like_collections(application, library_http, audio_factory):
    built = build(library_http, [audio_factory("crate.wav", frequency=510)], [("Lumen", "Halo")])
    collection_id = built["result"]["collection_id"]
    root = application.workspace.root
    listed = json.loads(run("crates", workspace=root).stdout)["result"]
    legacy = json.loads(run("collections", workspace=root).stdout)["result"]
    assert listed["collections"] == legacy["collections"]
    for handle in ("last", "owned", collection_id[len("collection_") :][:6], collection_id):
        reply = run("crate", handle, workspace=root)
        assert reply.exit_code == 0, (handle, reply.output)
        assert json.loads(reply.stdout)["result"]["collection_id"] == collection_id
    assert json.loads(run("collection", "last", workspace=root).stdout)["ok"] is True
    pretty_crates = run("crates", pretty=True, workspace=root).stdout
    pretty_legacy = run("collections", pretty=True, workspace=root).stdout
    assert "Owned" in pretty_crates and "Tracks" in pretty_crates
    assert pretty_crates == pretty_legacy
    pretty_crate = run("crate", "last", pretty=True, workspace=root).stdout
    assert "Lumen" in pretty_crate and "AUDIO" in pretty_crate
    if sys.platform == "darwin":
        assert "Put it in rekordbox" in pretty_crate
    else:
        assert "Review this crate" in pretty_crate
        assert "controls require macOS" in pretty_crate
        assert "rekordbox push" not in pretty_crate
    missing = run("crate", "Nothing like it", workspace=root)
    assert missing.exit_code == 2
    assert json.loads(missing.stdout)["error"]["code"] == "NOT_FOUND"


def test_request_commands_take_handles_and_default_to_the_current_revision(
    application, library_http, tmp_path
):
    ledger = assert_envelope(
        library_http.post(
            "/requests",
            json={
                "name": "Tonight",
                "idempotency_key": "tonight-handles",
                "items": [{"artist": "Nobody", "title": "Nothing"}],
            },
        ).json()
    )
    root = application.workspace.root

    def cli_result(*arguments):
        reply = run(*arguments, workspace=root)
        assert reply.exit_code == 0, reply.output
        return json.loads(reply.stdout)["result"]

    assert cli_result("requests", "get", "tonight")["request_id"] == ledger["request_id"]
    refreshed = cli_result("requests", "refresh", "last")
    # Nothing changed since the list was created, so the revision is kept.
    assert refreshed["revision"] == ledger["revision"]
    prefix = ledger["request_id"].removeprefix("request_")[:8]
    assert cli_result("requests", "report", prefix)["report_path"]
    resolution = tmp_path / "resolution.json"
    resolution.write_text(
        json.dumps({"action": "select_source", "source_url": "https://soundcloud.com/a/b"}),
        encoding="utf-8",
    )
    item_id = ledger["items"][0]["item_id"]
    resolved = cli_result("requests", "resolve", "Tonight", item_id, "--file", resolution)
    assert resolved["revision"] > refreshed["revision"]
    stale = run(
        "requests",
        "resolve",
        "Tonight",
        item_id,
        "--file",
        resolution,
        "--revision",
        1,
        workspace=root,
    )
    assert stale.exit_code == 2  # an explicit revision still guards against stale edits
    assert json.loads(stale.stdout)["error"]["code"] == "REQUEST_STALE"


# -- everyday lookups and group commands ------------------------------------------------------


def test_lookups_and_groups_do_the_obvious_thing(application, library_http, audio_factory):
    built = build(
        library_http, [audio_factory("mirage.wav", frequency=520)], [("Antdot", "Mirage")]
    )
    root = application.workspace.root
    # `library QUERY` searches like --query, and the hidden `search` is the same command.
    for arguments in (
        ("library", "mirage"),
        ("search", "Antdot", "mirage"),
        ("library", "-q", "mirage"),
    ):
        reply = run(*arguments, workspace=root)
        assert reply.exit_code == 0, (arguments, reply.output)
        assert [t["title"] for t in json.loads(reply.stdout)["result"]["tracks"]] == ["Mirage"]
    nothing = run("library", "daft", "punk", pretty=True, workspace=root)
    assert nothing.exit_code == 0 and 'No tracks match  "daft punk"' in nothing.stdout
    assert all("search" not in names for names in visible_panels().values())
    # `djlib crate` is the newest crate.
    crate = run("crate", workspace=root)
    assert crate.exit_code == 0, crate.output
    assert json.loads(crate.stdout)["result"]["collection_id"] == built["result"]["collection_id"]
    # A group on its own runs its everyday command; --help still lists the others.
    for group, command in (("requests", "list"), ("roots", "list"), ("jobs", "list")):
        alone, explicit = run(group, workspace=root), run(group, command, workspace=root)
        assert alone.exit_code == 0, (group, alone.output)
        assert (
            json.loads(alone.stdout)["result"].keys()
            == json.loads(explicit.stdout)["result"].keys()
        )
    assert "list" in run("requests", "--help").output


def test_crate_before_any_crate_is_the_crates_empty_state(application, library_http):
    root = application.workspace.root
    reply = run("crate", pretty=True, workspace=root)
    assert reply.exit_code == 0, reply.output
    assert "No crates yet" in reply.stdout and "Not found" not in reply.output
    # Scripts still get the error they branch on.
    reply = run("crate", workspace=root)
    assert reply.exit_code == 2 and json.loads(reply.stdout)["error"]["code"] == "NOT_FOUND"


def test_set_commands_speak_of_sets_not_request_lists():
    assert "tracks, sets and crates" in run("--help", columns=200).output
    for command in ("get", "refresh", "report", "collect", "create", "resolve"):
        text = run("requests", command, "--help", columns=200).output
        assert "request list" not in text.lower() and "LIST" not in text, command


def test_shazam_alone_shows_where_your_shazams_are(tmp_path):
    reply = run("shazam", workspace=tmp_path / "w")
    assert reply.exit_code == 0, reply.output
    assert "sources" in json.loads(reply.stdout)["result"]
    assert "Shazam" in run("shazam", pretty=True, workspace=tmp_path / "w").stdout


def test_typos_suggest_only_commands_that_help_lists():
    reply = run("stauts")
    assert reply.exit_code == 2
    assert "Did you mean 'status'?" in reply.output and "'start'" not in reply.output
    hidden_only = run("dmeo")  # close to the hidden `demo` only
    assert (
        "No such command 'dmeo'." in hidden_only.output and "Did you mean" not in hidden_only.output
    )
    assert "Did you mean 'list'?" in run("requests", "lsit").output


def test_help_opens_on_the_journey_not_on_global_options():
    text = run("--help", columns=100).output
    assert "--workspace" not in text and "--json" not in text.split("New here?")[0]
    assert text.index("Options") < text.index("Start here")
    # Still accepted everywhere.
    assert run("--json", "--workspace", "x", "version").exit_code == 0


# -- sets and their crates --------------------------------------------------------------------


def test_a_set_points_at_its_crate_once_it_is_built(
    application, library_http, audio_factory, tmp_path
):
    build(
        library_http,
        [audio_factory("a.wav", frequency=410), audio_factory("b.wav", frequency=420)],
        [("Antdot", "Mirage"), ("Antdot", "Stay")],
    )
    root = application.workspace.root
    tracklist = tmp_path / "Friday.txt"
    tracklist.write_text("Antdot - Mirage\nAntdot - Stay\nSomeone - Not Owned\n", encoding="utf-8")
    assert run("requests", "create", "--text", tracklist, workspace=root).exit_code == 0
    before = run("requests", "get", "last", pretty=True, workspace=root, columns=160).stdout
    assert "Build the crate from the 2 songs you own" in before and "See the crate" not in before
    assert "Revision" not in before and "request_" not in before  # short IDs only

    # Followed while it builds, then found again when asked twice: the same crate card.
    for _ in range(2):
        built = run("requests", "collect", "last", pretty=True, workspace=root, columns=160)
        assert built.exit_code == 0, built.output
        assert built.stdout.startswith("✓ Crate “Friday”  2 tracks, in set order")
        assert "Idempotency" not in built.stdout and "not_tracked_here" not in built.stdout
    collection = json.loads(run("crate", workspace=root).stdout)["result"]["collection_id"]
    steps = built.stdout.split("Next\n", 1)[1]
    short = collection.removeprefix("collection_")[:8]
    assert f"rekordbox push {short}" in steps and f" crate {short}" in steps

    after = run("requests", "get", "last", pretty=True, workspace=root, columns=160).stdout
    assert "See the crate" in after and f" crate {short}" in after
    assert "Build the crate" not in after
    # JSON readers get the set's crate too (additive since 0.1.0a16).
    listed = json.loads(run("requests", "get", "last", workspace=root).stdout)["result"]
    assert listed["crate"]["collection_id"] == collection and listed["crate"]["tracks"] == 2

    # Another set with the same name (every Shazam import is "Shazam") has no crate yet.
    other = tmp_path / "other" / "Friday.txt"
    other.parent.mkdir()
    other.write_text("Antdot - Mirage\nNobody - Else\n", encoding="utf-8")
    assert run("requests", "create", "--text", other, workspace=root).exit_code == 0
    newest = run("requests", "get", "last", pretty=True, workspace=root, columns=160).stdout
    assert "Build the crate from the 1 song you own" in newest and "See the crate" not in newest

    listed = run("requests", pretty=True, workspace=root, columns=120).stdout
    assert "Friday" in listed and "2 sets" in listed


# -- doctor -----------------------------------------------------------------------------------


@pytest.fixture
def no_rekordbox(monkeypatch):
    """Fail loudly if anything reaches for rekordbox off macOS."""
    from djlib.native import rekordbox_mac
    from djlib.sources import runtimes

    def touched(*_):
        raise AssertionError("doctor touched rekordbox off macOS")

    monkeypatch.setattr(rekordbox_mac, "installed", touched)
    monkeypatch.setattr(rekordbox_mac, "automation_allowed", touched)
    monkeypatch.setattr(runtimes, "javascript_runtimes", lambda: {"youtube_runtime_ready": True})


def test_doctor_works_before_init_and_says_how_to_start(tmp_path, monkeypatch, no_rekordbox):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}")
    reply = run("doctor", workspace=tmp_path / "nothing-yet")
    assert reply.exit_code == 0, reply.output
    envelope = json.loads(reply.stdout)
    result = envelope["result"]
    assert result["workspace_initialized"] is False and result["workspace_id"] is None
    assert result["coordinator_url"] is None and result["rekordbox"] is None
    assert result["required_checks_passed"] is True
    # conftest: song recognition is not installed, so its row says how to install it.
    assert result["fixes"] == {
        "workspace": "djlib init ~/Music",
        "song_recognition": identification.INSTALLER,
    }
    assert envelope["warnings"] == []  # the view renders the row; JSON readers get the fields
    assert envelope["result"]["fixes"]["workspace"] == "djlib init ~/Music"
    pretty = run("doctor", pretty=True, workspace=tmp_path / "nothing-yet")
    # The doctor view shows a "not set up yet" row with the init command under it.
    assert "not set up yet" in pretty.stdout and "djlib init" in pretty.stdout
    assert not (tmp_path / "nothing-yet").exists()  # doctor changes nothing


@pytest.mark.parametrize(
    ("platform", "fix"),
    [
        ("darwin", "brew install ffmpeg"),
        ("linux", "sudo apt install ffmpeg"),
        ("win32", "winget install ffmpeg"),
    ],
)
def test_doctor_fails_without_ffmpeg_and_names_the_fix(
    application, monkeypatch, no_rekordbox, platform, fix
):
    from djlib.interfaces.client import LocalClient

    monkeypatch.setattr(sys, "platform", platform)
    monkeypatch.setattr(shutil, "which", lambda name: None)
    monkeypatch.setattr(LocalClient, "discover", lambda self: None)
    if platform == "darwin":
        from djlib.native import rekordbox_mac

        monkeypatch.setattr(rekordbox_mac, "installed", lambda: None)
        monkeypatch.setattr(rekordbox_mac, "automation_allowed", lambda: True)
    reply = run("doctor", workspace=application.workspace.root)
    assert reply.exit_code == 1
    envelope = json.loads(reply.stdout)
    result = envelope["result"]
    assert result["workspace_initialized"] is True and result["workspace_id"]
    assert result["required_checks_passed"] is False
    assert result["fixes"]["ffmpeg"] == result["fixes"]["ffprobe"] == fix
    assert envelope["result"]["fixes"]["ffmpeg"] == fix


@pytest.mark.parametrize(
    ("plugin", "fix", "hint"),
    [
        ("0.1.0a1", upgrade_cli.PLUGIN_UPDATE, f"older than djlib {__version__}"),
        (__version__, None, None),
        ("99.0.0", "djlib upgrade", f"newer than djlib {__version__}"),
    ],
)
def test_doctor_flags_a_claude_code_plugin_from_another_release(
    tmp_path, monkeypatch, no_rekordbox, plugin, fix, hint
):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}")
    cache = tmp_path / "claude" / "plugins/cache/dj-library-tool/djlib"
    (cache / plugin).mkdir(parents=True)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    reply = run("doctor", workspace=tmp_path / "nothing-yet")
    assert reply.exit_code == 0, reply.output  # the plugin is never a required check
    result = json.loads(reply.stdout)["result"]
    assert result["claude_plugin"] == plugin
    assert result["fixes"].get("claude_plugin") == fix
    pretty = run("doctor", pretty=True, workspace=tmp_path / "nothing-yet", columns=200).stdout
    row = next(line for line in pretty.splitlines() if "Claude Code plugin" in line)
    assert plugin in row
    if fix:
        assert "✗ Claude Code plugin" in row and hint in row and fix in pretty
    else:
        assert "✓ Claude Code plugin" in row


def test_doctor_has_no_plugin_row_without_the_plugin(tmp_path, monkeypatch, no_rekordbox):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}")
    assert (
        json.loads(run("doctor", workspace=tmp_path / "w").stdout)["result"]["claude_plugin"]
        is None
    )
    assert "Claude Code plugin" not in run("doctor", pretty=True, workspace=tmp_path / "w").stdout


@pytest.mark.parametrize(
    ("environment", "installed", "value", "fix"),
    [
        ({}, True, "Shazam, unofficial", None),
        ({}, False, "not installed", identification.INSTALLER),
        ({"DJLIB_RECOGNIZER": "audd", "DJLIB_AUDD_TOKEN": "t"}, False, "AudD, licensed", None),
        ({"DJLIB_RECOGNIZER": "audd"}, True, "AudD: AudD needs an API token.", "export"),
        ({"DJLIB_RECOGNIZER": "acrcloud"}, True, "ACRCloud: ACRCloud needs", "DJLIB_ACRCLOUD_HOST"),
    ],
)
def test_doctor_says_which_song_recognition_listens(
    tmp_path, monkeypatch, no_rekordbox, environment, installed, value, fix
):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}")
    for name, setting in environment.items():
        monkeypatch.setenv(name, setting)
    monkeypatch.setattr(identification, "shazam_installed", lambda: installed)
    reply = run("doctor", workspace=tmp_path / "w")
    assert reply.exit_code == 0, reply.output  # never a required check
    result = json.loads(reply.stdout)["result"]
    row = result["song_recognition"]
    assert row["licensed"] is (environment.get("DJLIB_RECOGNIZER", "shazam") != "shazam")
    if fix:
        assert fix in result["fixes"]["song_recognition"] and row["ready"] is False
    else:
        assert "song_recognition" not in result["fixes"] and row["ready"] is True
    pretty = run("doctor", pretty=True, workspace=tmp_path / "w", columns=200).stdout
    line = next(line for line in pretty.splitlines() if "Song recognition" in line)
    assert value in line
    assert ("✓ Song recognition" in line) is (fix is None)
    if fix:
        assert row["fix"] in pretty  # the exact command, under the row


# -- messages ---------------------------------------------------------------------------------


def test_validation_lists_choices_limits_and_validator_reasons():
    with pytest.raises(ValidationError) as error:
        ControlRequest(action="stop")
    assert validation_message(error.value) == (
        "Invalid input: action: choose 'pause', 'resume', 'cancel' or 'retry'"
    )
    with pytest.raises(ValidationError) as error:
        RequestResolution.model_validate({"revision": 0, "action": "satisfy"})
    message = validation_message(error.value)
    assert "revision: below allowed minimum; use at least 1" in message
    with pytest.raises(ValidationError) as error:
        RequestResolution.model_validate({"revision": 1, "action": "satisfy"})
    assert validation_message(error.value) == (
        "Invalid input: input: Satisfaction requires a recording ID and explicit evidence notes."
    )


def test_validator_messages_that_repeat_the_input_stay_private():
    class Leaky(BaseModel):
        name: str

        @field_validator("name")
        @classmethod
        def check(cls, value):
            raise ValueError(f"{value} is not allowed")

    with pytest.raises(ValidationError) as error:
        Leaky(name="PRIVATE_INPUT")
    message = validation_message(error.value)
    assert "PRIVATE_INPUT" not in message
    assert message == "Invalid input: name: value violates this field's constraints"


def test_missing_input_file_is_named(application, tmp_path):
    missing = tmp_path / "wanted.json"
    reply = run("requests", "create", "--file", missing, workspace=application.workspace.root)
    assert reply.exit_code == 2
    error = json.loads(reply.stdout)["error"]
    assert error["code"] == "INPUT_INVALID"
    assert error["message"] == f"Can't open {missing}: no such file."
    folder = run("plan", "--file", tmp_path, workspace=application.workspace.root)
    assert json.loads(folder.stdout)["error"]["message"].startswith(f"Can't open {tmp_path}:")
