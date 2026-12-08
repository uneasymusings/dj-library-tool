"""djlib CLI. JSON output and exit codes are the public interface for captured output.

A terminal gets readable views instead (see ``terminal.py``); ``--json`` or
``DJLIB_OUTPUT=json`` keeps the envelope in a terminal too.
"""

import importlib.util
import os
import sys
from datetime import datetime
from difflib import get_close_matches
from functools import wraps
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import typer
import typer.core
from pydantic import ValidationError

from djlib import __version__
from djlib.domain.contracts import (
    CollectionRequest,
    DeliveryObservation,
    DeliveryRequest,
    DownloadRequest,
)
from djlib.domain.errors import AppError
from djlib.interfaces import handles, terminal, views
from djlib.interfaces.client import (
    LocalClient,
    default_workspace,
    remember_workspace,
    remembered_workspace,
)
from djlib.interfaces.envelope import envelope
from djlib.interfaces.library_cli import register_commands
from djlib.interfaces.validation import validation_message
from djlib.workspace import Workspace

START = "Start here"
LIBRARY = "Your library"
DELIVER = "rekordbox and USB"
SETTINGS = "Settings"
AGENTS = "Assistants"
MORE = "More"

ADVANCED_URL = "https://github.com/uneasymusings/dj-library-tool/blob/main/docs/ADVANCED.md"
# What the DJ copied: the Mac's clipboard (paste), else what they paste into the terminal (-).
COPIED = "djlib set paste" if sys.platform == "darwin" else "djlib set -"
EPILOG = (
    "[bold]New here?[/]  [bold]djlib set 'LINK'[/]  ·  [bold]djlib shazam status[/]  ·  "
    f"[bold]{COPIED}[/]\n\n"
    f"More commands: {ADVANCED_URL}"
)

# Help lists panels in command order, so keep the journey order explicit.
ORDER = [
    *("init", "scan", "set", "identify", "status", "doctor"),
    *("library", "crates", "crate", "playlist", "requests", "rip", "shop", "shazam", "ui"),
    *("rules", "edits", "inbox", "b2b"),
    "gig",
    "rekordbox",
    "usb",
    *("use", "roots", "upgrade"),
    *("setup-agent", "mcp"),
    *("jobs", "service", "reviews"),
    # Hidden from help but still working; docs/ADVANCED.md lists them.
    *("demo", "collections", "collection", "plan", "start", "download", "source-inspect"),
    *("reconcile", "organize", "delivery", "export", "import-rekordbox", "usb-preflight"),
    *("schemas", "capabilities", "version", "completion"),
]

# Commands that render with a view registered under another name.
VIEW_NAMES = {"crates": "collections", "crate": "collection", "search": "library"}

# Usual install commands for a missing tool, by platform.
INSTALL = {
    "ffmpeg": {
        "darwin": "brew install ffmpeg",
        "linux": "sudo apt install ffmpeg",
        "win32": "winget install ffmpeg",
    },
    "deno": {
        "darwin": "brew install deno",
        "linux": "curl -fsSL https://deno.land/install.sh | sh",
        "win32": "winget install DenoLand.Deno",
    },
}
FIRST_STEP = "djlib init ~/Music"


class VisibleSuggestions(typer.core.TyperGroup):
    """“Did you mean” names only commands that help lists, never hidden ones."""

    def resolve_command(self, ctx, args):
        try:
            return super().resolve_command(ctx, args)
        except Exception as error:  # Typer's own Click UsageError
            message = str(getattr(error, "message", ""))
            if not args or " Did you mean" not in message:
                raise
            visible = [name for name, command in self.commands.items() if not command.hidden]
            matches = get_close_matches(str(args[0]), visible)
            error.message = message.split(" Did you mean", 1)[0]
            if matches:
                error.message += f" Did you mean {', '.join(map(repr, matches))}?"
            raise


class JourneyGroup(VisibleSuggestions):
    def list_commands(self, ctx):
        names = super().list_commands(ctx)
        return sorted(names, key=lambda name: ORDER.index(name) if name in ORDER else len(ORDER))


class DefaultCommandGroup(VisibleSuggestions):
    """A group that runs one of its commands when given none; --help still lists them all."""

    default_command = ""

    def parse_args(self, ctx, args):
        return super().parse_args(ctx, args or [self.default_command])


# `djlib requests` (and `djlib sets`) is `djlib requests list`, `djlib shazam` is
# `djlib shazam status`.
DEFAULT_COMMANDS = {
    "requests": "list",
    "sets": "list",
    "shazam": "status",
    "roots": "list",
    "jobs": "list",
}


def print_version(value: bool) -> None:
    if value:
        typer.echo(f"djlib {__version__}")
        raise typer.Exit()


app = typer.Typer(
    cls=JourneyGroup,
    help=(
        "[bold #f59f00]⣠⣴⣿⣦⣄ djlib[/]\n\n"
        "Every track in a set, checked against your music, into rekordbox and onto USB."
    ),
    epilog=EPILOG,
    no_args_is_help=True,
    add_completion=False,
    rich_markup_mode="rich",
    pretty_exceptions_show_locals=False,
)
jobs = typer.Typer(help="Watch and control background jobs.", no_args_is_help=True)
reviews = typer.Typer(
    help="Songs whose tags disagree, found while reading your music.", no_args_is_help=True
)
service = typer.Typer(help="Start, stop or check the background service.", no_args_is_help=True)
mcp = typer.Typer(help="Serve djlib's tools to an assistant over MCP.", no_args_is_help=True)
delivery = typer.Typer(
    help="Prepare, record and verify rekordbox/Serato imports and USB delivery.",
    no_args_is_help=True,
)
roots = typer.Typer(help="Show or add the music folders djlib may read.", no_args_is_help=True)
app.add_typer(jobs, name="jobs", rich_help_panel=MORE)
app.add_typer(reviews, name="reviews", rich_help_panel=MORE)
app.add_typer(service, name="service", rich_help_panel=MORE)
app.add_typer(mcp, name="mcp", rich_help_panel=AGENTS)
app.add_typer(delivery, name="delivery", hidden=True)
app.add_typer(roots, name="roots", rich_help_panel=SETTINGS)

KEY_HELP = "Retry token for scripts: reusing it never runs the job twice."
CRATE_HELP = "Crate name, ID start (6+ characters) or last."


def install_hint(tool: str) -> str:
    """The usual install command for ``tool`` on this platform."""
    platform = sys.platform if sys.platform in {"darwin", "win32"} else "linux"
    return INSTALL[tool][platform]


def media_tool_warnings() -> list[str]:
    """Warn before indexing when MP3, FLAC, M4A and AIFF files can't be read yet."""
    import shutil

    missing = [tool for tool in ("ffmpeg", "ffprobe") if shutil.which(tool) is None]
    if not missing:
        return []
    return [
        f"{' and '.join(missing)} not found, so only WAV files can be read. "
        f"Install FFmpeg: {install_hint('ffmpeg')}"
    ]


def input_message(exc: Exception) -> str:
    """Why a named file can't be opened, without echoing what it contains."""
    if isinstance(exc, OSError) and exc.filename:
        if isinstance(exc, FileNotFoundError):
            reason = "no such file"
        elif isinstance(exc, IsADirectoryError):
            reason = "it is a folder, not a file"
        elif isinstance(exc, PermissionError):
            reason = "permission denied"
        else:
            reason = (exc.strerror or "it can't be read").lower()
        return f"Can't open {exc.filename}: {reason}."
    return "Check input JSON, paths, and the command schema."


def handled(function):
    """Keep actionable failures machine-readable, without logging private input."""

    @wraps(function)
    def wrapped(*args, **kwargs):
        token = terminal.bind(kwargs.get("ctx"))
        try:
            return function(*args, **kwargs)
        except (AppError, ValidationError, OSError, ValueError) as exc:
            error = (
                exc
                if isinstance(exc, AppError)
                else AppError("INPUT_INVALID", validation_message(exc))
                if isinstance(exc, ValidationError)
                else AppError("INPUT_INVALID", input_message(exc))
            )
            emit(envelope(error=error.as_dict()))
            raise typer.Exit(code=2) from exc
        finally:
            terminal.unbind(token)

    return wrapped


def emit(value: dict) -> None:
    term = terminal.current()
    if term.json:
        term.print_json(value)
        return
    name = terminal.command_name()
    if name.startswith("sets "):  # the hidden name of `djlib requests`
        name = "requests" + name.removeprefix("sets")
    if name in views.FOLLOW and value.get("warnings"):
        # Following a job ends with its card and exit code, so say the warnings first.
        print_warnings(term, value["warnings"])
        value = {**value, "warnings": []}
    workspace = _workspace()
    views.show(
        term,
        VIEW_NAMES.get(name, name),
        value,
        client_factory=(lambda: LocalClient(workspace)) if workspace else None,
    )


def print_warnings(term: terminal.Terminal, warnings: list[str]) -> None:
    from rich.text import Text

    for warning in warnings:
        term.err.print(
            Text.assemble((f"{term.glyph('warn')} ", "warn"), str(warning)), soft_wrap=True
        )


def _workspace() -> Workspace | None:
    ctx = terminal.active_context()
    root = ctx.find_root().obj if ctx is not None else None
    return root if isinstance(root, Workspace) else None


def client(ctx: typer.Context) -> LocalClient:
    return LocalClient(ctx.obj)


def local_path(path: Path) -> str:
    """Resolve here: the background service has its own working directory."""
    return str(path.expanduser().absolute())


def submission_key(key: str | None, kind: str, scripts_choose: bool = True) -> str:
    """Scripts must choose stable keys for jobs that act; an interactive terminal may get a
    fresh one. ``scripts_choose=False`` is for jobs that are harmless to repeat (a rescan
    only reads new bytes), so assistants and installers can just run them."""
    if key:
        return key
    if terminal.current().json and scripts_choose:
        raise AppError(
            "INPUT_INVALID",
            "Pass --key TOKEN, a retry token you choose: reusing it never runs the job twice.",
        )
    return f"{kind}-{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex[:6]}"


@app.callback()
def configure(
    ctx: typer.Context,
    workspace: Path = typer.Option(
        None,
        "--workspace",
        "-w",
        help="Workspace folder. Default: DJLIB_WORKSPACE, else the one set by djlib use or init.",
        # Help opens on the journey; scripts and assistants find these in docs/ADVANCED.md.
        hidden=True,
    ),
    json_output: bool = typer.Option(
        False,
        "--json",
        help="Print JSON (the default when piped).",
        hidden=True,
    ),
    show_version: bool = typer.Option(
        False,
        "--version",
        is_eager=True,
        callback=print_version,
        help="Print the version and exit.",
    ),
) -> None:
    ctx.obj = Workspace(workspace or default_workspace())
    explicit = workspace is not None and ctx.obj.root != Workspace(default_workspace()).root
    ctx.meta[terminal.META_KEY] = terminal.Terminal(
        json=terminal.wants_json(json_output), workspace=ctx.obj.root if explicit else None
    )


@app.command(rich_help_panel=START)
@handled
def init(
    ctx: typer.Context,
    folders: Annotated[
        list[Path] | None,
        typer.Argument(
            metavar="FOLDER...",
            help="Your music folders, e.g. ~/Music; drag a folder in to type it.",
        ),
    ] = None,
    # Kept for scripts from before folders were arguments.
    allow_root: list[Path] = typer.Option(
        None, "--allow-root", help="Same as a folder argument; repeatable.", hidden=True
    ),
) -> None:
    """Set up djlib and allow your music folders.

    djlib only reads inside these folders and never moves or retags your music.

    Run it again with another folder to add that one.
    """
    folders = [*(folders or []), *(allow_root or [])]
    # On an existing workspace the folders are added; say which ones are new.
    before = ctx.obj.config().allowed_roots if ctx.obj.config_path.is_file() else None
    config = ctx.obj.initialize(folders)
    added = [root for root in config.allowed_roots if before is None or root not in before]
    # The first workspace becomes the default, so later commands need no --workspace.
    remembered = False
    if not os.environ.get("DJLIB_WORKSPACE") and remembered_workspace() is None:
        remember_workspace(ctx.obj.root)
        remembered = True
    reply = envelope(
        {
            "workspace": str(ctx.obj.root),
            "config": config.model_dump(mode="json"),
            "default_workspace": remembered or ctx.obj.root == Workspace(default_workspace()).root,
            "created": before is None,
            "added": added,
        }
    )
    reply["warnings"] = media_tool_warnings()
    emit(reply)


@app.command(rich_help_panel=START)
@handled
def status(ctx: typer.Context) -> None:
    """Your library at a glance: tracks, sets and crates."""
    from concurrent.futures import ThreadPoolExecutor

    from djlib.exporting.rekordbox_anlz import default_root
    from djlib.interfaces.rekordbox_cli import playlist_file_name, rekordbox_playlists, remembered
    from djlib.native import rekordbox_mac as ui
    from djlib.sources.shazam_history import exists, mac_history

    local = client(ctx)
    # Reading rekordbox's menu takes about half a second; do it while the summary loads.
    with ThreadPoolExecutor(max_workers=1) as pool:
        reading = pool.submit(rekordbox_playlists)
        summary = local.request("GET", "/summary")["result"]
        playlists = reading.result()
    history = remembered(ctx.obj)
    for row in summary["recent_collections"]:
        done = history.get(row["collection_id"], {})
        # A set that changed may live in rekordbox as "Name (2)"; history knows which.
        name = done.get("playlist") or playlist_file_name(row["name"])
        row["playlist"] = name
        row["in_rekordbox"] = None if playlists is None else name in playlists
        row["pushed_at"] = done.get("pushed_at")
        row["usb"] = done.get("usb")
    summary["rekordbox_checked"] = playlists is not None
    summary["rekordbox_installed"] = default_root() is not None
    # djlib puts a crate in rekordbox through the app's menus: macOS, with the app installed.
    summary["rekordbox_app"] = ui.installed() is not None
    if summary["rekordbox_app"] and playlists is None:
        # Closed, or open with its playlists out of reach (no track selected, no permission).
        summary["rekordbox_open"] = ui.process_running()
    # Whether there are Shazams to check, without opening them (one stat).
    summary["shazam_history_found"] = exists(mac_history()) is True
    summary["service_url"] = local.discover()
    emit(envelope(summary))


@app.command(rich_help_panel=SETTINGS)
@handled
def use(
    ctx: typer.Context,
    path: Annotated[
        Path | None,
        typer.Argument(
            metavar="FOLDER",
            help="A djlib folder made by djlib init; leave it out to see which one is used.",
        ),
    ] = None,
) -> None:
    """Choose which djlib folder (your sets and crates) to use."""
    if path is not None:
        workspace = Workspace(path)
        workspace.config()  # only initialized workspaces can become the default
        remember_workspace(workspace.root)
    source = (
        "DJLIB_WORKSPACE"
        if os.environ.get("DJLIB_WORKSPACE")
        else "remembered"
        if remembered_workspace()
        else "built_in"
    )
    current = Workspace(default_workspace())
    emit(
        envelope(
            {
                "workspace": str(current.root),
                "source": source,
                "initialized": current.config_path.is_file(),
                "changed": path is not None,
            }
        )
    )


@roots.command("list")
@handled
def roots_list(ctx: typer.Context):
    """Show allowed music folders (no filesystem discovery)."""
    emit(client(ctx).request("GET", "/roots"))


@roots.command("add")
@handled
def roots_add(ctx: typer.Context, paths: Annotated[list[Path], typer.Argument()]):
    """Allow more music folders.

    Folders you already allowed stay allowed, and your music is never changed.
    """
    from djlib.domain.workspace_contracts import RootsRequest

    body = RootsRequest(paths=[local_path(path) for path in paths])
    emit(client(ctx).request("POST", "/roots", data=body.model_dump(mode="json")))


@app.command(hidden=True)
@handled
def version(ctx: typer.Context) -> None:
    """Print the version without starting the background service."""
    emit(envelope({"version": __version__}))


@app.command(hidden=True)
def completion(
    shell: Annotated[
        str | None, typer.Argument(help="bash, zsh, fish or pwsh; defaults to your shell.")
    ] = None,
    install: bool = typer.Option(False, "--install", help="Add it to your shell's startup file."),
) -> None:
    """Print the shell completion script, or install it with --install."""
    from typer._completion_shared import _get_shell_name, get_completion_script
    from typer._completion_shared import install as install_script

    shell = shell or _get_shell_name()
    if not shell:
        typer.echo("Name your shell: djlib completion zsh (or bash, fish, pwsh).", err=True)
        raise typer.Exit(2)
    if install:
        shell, path = install_script(shell=shell, prog_name="djlib", complete_var="_DJLIB_COMPLETE")
        typer.echo(f"Completion for {shell} added to {path}. Open a new terminal to use it.")
        return
    script = get_completion_script(prog_name="djlib", complete_var="_DJLIB_COMPLETE", shell=shell)
    typer.echo(script)


@app.command(rich_help_panel=AGENTS)
@handled
def setup_agent(
    ctx: typer.Context,
    output: Path = typer.Option(..., "--output", help="New folder for the session."),
) -> None:
    """Create a Claude Code or Codex session for djlib.

    The session folder gets the djlib skill, its MCP configuration and launch.py.
    """
    from djlib.application.agent_setup import create_agent_session

    emit(envelope(create_agent_session(ctx.obj, output)))


@app.command(hidden=True)
@handled
def demo(ctx: typer.Context) -> None:
    """Try the whole workflow on three generated tones.

    Uses no accounts, real music, DJ app databases or USB devices.
    """
    from djlib.application.demo import run_demo

    term = terminal.current()
    if term.json:
        emit(envelope(run_demo(ctx.obj)))
        return
    with term.err.status("[bold]Running the demo…", spinner_style="accent"):
        result = run_demo(ctx.obj)
    emit(envelope(result))


@app.command(hidden=True)
@handled
def schemas(ctx: typer.Context) -> None:
    """Print the strict JSON input schemas without starting the service."""
    from djlib.application.playlist_import import PlaylistImport
    from djlib.domain.contracts import (
        ControlRequest,
        DeliveryDeviceRequest,
        DeliveryNativeXMLRequest,
        DeliveryPrepareRequest,
        DeliveryVerifyRequest,
        DeviceRequest,
        ExportRequest,
        IdentifyRequest,
        Profile,
        ResolveRequest,
        ScanRequest,
        SourceRequest,
        StartRequest,
    )
    from djlib.domain.organization_contracts import AnnotationRequest, OrganizationRequest
    from djlib.domain.reconciliation_contracts import ReconcileRequest
    from djlib.domain.request_contracts import RequestCreate, RequestRefresh, RequestResolution
    from djlib.domain.workspace_contracts import RootsRequest
    from djlib.interfaces.desktop_workflow import DesktopAction

    emit(
        envelope(
            {
                contract.__name__: contract.model_json_schema()
                for contract in (
                    CollectionRequest,
                    DownloadRequest,
                    ControlRequest,
                    Profile,
                    ScanRequest,
                    SourceRequest,
                    IdentifyRequest,
                    DeviceRequest,
                    ExportRequest,
                    ResolveRequest,
                    StartRequest,
                    DeliveryRequest,
                    DeliveryPrepareRequest,
                    DeliveryDeviceRequest,
                    DeliveryObservation,
                    DeliveryVerifyRequest,
                    DeliveryNativeXMLRequest,
                    AnnotationRequest,
                    OrganizationRequest,
                    RequestCreate,
                    RequestRefresh,
                    RequestResolution,
                    ReconcileRequest,
                    RootsRequest,
                    PlaylistImport,
                    DesktopAction,
                )
            }
        )
    )


@app.command(hidden=True)
@handled
def capabilities(ctx: typer.Context) -> None:
    """List implemented and planned capabilities."""
    emit(client(ctx).request("GET", "/capabilities"))


@app.command(rich_help_panel=START)
@handled
def doctor(ctx: typer.Context) -> None:
    """Check FFmpeg, song recognition, rekordbox and the service.

    Works before init too. Changes nothing in DJ apps or on devices. Exits 1 when FFmpeg is missing.
    """
    import shutil

    from djlib.application.identification import recognition_status
    from djlib.exporting.rekordbox_anlz import default_root
    from djlib.interfaces.client import version_key
    from djlib.interfaces.upgrade_cli import PLUGIN_UPDATE, claude_plugin_version
    from djlib.sources.runtimes import javascript_runtimes

    initialized = ctx.obj.config_path.is_file()
    config = ctx.obj.config() if initialized else None
    rekordbox = automation = locked = shazam = None
    if sys.platform == "darwin":
        # Only macOS can drive rekordbox; elsewhere nothing here touches it.
        from djlib.native import rekordbox_mac
        from djlib.sources import shazam_history

        rekordbox = rekordbox_mac.installed()
        automation = rekordbox_mac.automation_allowed()
        locked = rekordbox_mac.screen_locked()
        shazam = shazam_history.mac_summary()
    analysis = default_root()
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    runtimes = javascript_runtimes()
    plugin = claude_plugin_version()
    # Which service listens to sets (djlib identify), and whether it can here.
    recognition = recognition_status()

    fixes = {}
    if not initialized:
        fixes["workspace"] = FIRST_STEP
    if not ffmpeg:
        fixes["ffmpeg"] = install_hint("ffmpeg")
    if not ffprobe:
        fixes["ffprobe"] = install_hint("ffmpeg")  # ffprobe ships with FFmpeg
    if not runtimes.get("youtube_runtime_ready"):
        fixes["javascript_runtime"] = install_hint("deno")
    if locked:
        fixes["screen"] = "Unlock your Mac; rekordbox can't be driven while it is locked."
    if shazam and shazam["fix"]:
        fixes["shazam"] = shazam["fix"]  # optional: only `djlib set shazam` needs it
    if recognition["fix"]:
        fixes["song_recognition"] = recognition["fix"]
    # The plugin brings the skill; one from another release describes other commands.
    if plugin and version_key(plugin) < version_key(__version__):
        fixes["claude_plugin"] = PLUGIN_UPDATE
    elif plugin and version_key(plugin) > version_key(__version__):
        fixes["claude_plugin"] = "djlib upgrade"
    required = bool(ffmpeg and ffprobe)
    reply = envelope(
        {
            "workspace_id": config.workspace_id if config else None,
            "workspace": str(ctx.obj.root),
            "workspace_initialized": initialized,
            # The music folders djlib reads (djlib init FOLDER adds one).
            "music_folders": list(config.allowed_roots) if config else [],
            "ffmpeg": ffmpeg,
            "ffprobe": ffprobe,
            "yt_dlp_installed": importlib.util.find_spec("yt_dlp") is not None,
            "deno": shutil.which("deno"),
            "node": shutil.which("node"),
            "javascript_runtimes": runtimes,
            "coordinator_url": client(ctx).discover() if initialized else None,
            "rekordbox": rekordbox,
            "rekordbox_automation_allowed": automation,
            # A locked Mac blocks every rekordbox step; worth seeing before a long wait.
            "screen_locked": locked,
            "rekordbox_analysis_folder": str(analysis) if analysis else None,
            # The background sync starts after the first `djlib rekordbox sync`.
            "rekordbox_analysis_synced": (ctx.obj.runtime / "rekordbox-anlz.json").is_file()
            if initialized
            else None,
            # The Mac's Music Recognition history, for `djlib set shazam` (macOS only).
            "shazam_history": shazam,
            "song_recognition": recognition,
            "native_app_compatibility": "not_verified",
            "claude_plugin": plugin,
            "required_checks_passed": required,
            "fixes": fixes,
        }
    )
    # The doctor view shows each failed check with its fix; JSON readers get `fixes`.
    emit(reply)
    if not required:
        raise typer.Exit(1)


@app.command(rich_help_panel=LIBRARY)
@handled
def ui(
    ctx: typer.Context,
    open_browser: bool = typer.Option(
        True, "--open/--no-open", help="Open the page in your browser (terminal only)."
    ),
) -> None:
    """Open the review page: your sets, crates and library.

    The link is private to you; it works while djlib is running.
    """
    from urllib.parse import urlencode

    url = client(ctx).start()
    term = terminal.current()
    handoff = {"token": ctx.obj.token()}
    if term.workspace is not None:
        handoff["ws"] = terminal.shell_path(term.workspace)
    page = f"{url}/ui/#{urlencode(handoff)}"
    opened = False
    if not term.json and open_browser:
        import webbrowser

        opened = bool(webbrowser.open(page))
    emit(envelope({"url": page, "opened": opened}))


@app.command(hidden=True)
@handled
def plan(
    ctx: typer.Context,
    file: Path = typer.Option(..., "--file", help="JSON tracklist (see: djlib schemas)."),
) -> None:
    """Plan a collection from a JSON tracklist of local files."""
    request = CollectionRequest.model_validate_json(file.read_text(encoding="utf-8"))
    emit(client(ctx).request("POST", "/plans", data=request.model_dump(mode="json")))


@app.command(hidden=True)
@handled
def start(
    ctx: typer.Context,
    plan_id: str,
    revision: int = typer.Option(1, "--revision"),
    key: str | None = typer.Option(None, "--key", help=KEY_HELP, hidden=True),
) -> None:
    """Build a planned collection."""
    emit(
        client(ctx).request(
            "POST",
            "/jobs",
            data={
                "plan_id": plan_id,
                "revision": revision,
                "idempotency_key": submission_key(key, "start"),
            },
        )
    )


def folder_key(key: str, folder: Path) -> str:
    """One retry token per music folder, so an unplugged drive never shifts the others'."""
    import hashlib

    digest = hashlib.sha256(local_path(folder).encode()).hexdigest()[:16]
    return f"{key[:180]}:{digest}"


@app.command(rich_help_panel=START)
@handled
def scan(
    ctx: typer.Context,
    path: Annotated[
        Path | None,
        typer.Argument(help="Folder to index; defaults to all your music folders."),
    ] = None,
    key: str | None = typer.Option(None, "--key", help=KEY_HELP, hidden=True),
) -> None:
    """Index your music so djlib knows which songs you own.

    Files are never renamed, moved or retagged; songs are known by their tags.
    """
    term = terminal.current()
    warnings = media_tool_warnings()
    if path is not None:
        folders, allowed = [path], [path]
    else:
        allowed = ctx.obj.config().allowed_roots
        if not allowed:
            raise AppError(
                "INPUT_INVALID", "No music folders are allowed yet. Add one: djlib roots add PATH"
            )
        # An unplugged drive should not stop the other folders from being indexed.
        folders = [Path(root) for root in allowed if Path(root).is_dir()]
        warnings += [
            f"Skipped {root}: it isn't there (unplugged drive?)."
            for root in allowed
            if not Path(root).is_dir()
        ]
        if not folders:
            raise AppError(
                "FILE_UNAVAILABLE",
                "None of your music folders can be found. Plug the drive back in, "
                "or add another folder: djlib roots add PATH",
            )
    key = submission_key(key, "scan", scripts_choose=False)
    local = client(ctx)
    replies = [
        local.request(
            "POST",
            "/scans",
            data={
                "path": local_path(folder),
                # A single folder keeps the token as given, as before several were scanned.
                "idempotency_key": key if len(allowed) == 1 else folder_key(key, folder),
            },
        )
        for folder in folders
    ]
    if len(replies) > 1 and term.json:
        replies = [envelope({"scans": [scanned["result"] for scanned in replies]})]
    replies[0]["warnings"] = [*replies[0].get("warnings", []), *warnings]
    if len(replies) == 1:
        emit(replies[0])
        return
    # In a terminal, follow each folder's scan in turn, then say it once: one result and one
    # Next block, exiting with the worst outcome.
    print_warnings(term, [warning for reply in replies for warning in reply.get("warnings", [])])
    views.follow_scans(
        term, local, [reply["result"] for reply in replies], whole=len(folders) == len(allowed)
    )


@app.command(hidden=True)
@handled
def download(
    ctx: typer.Context,
    file: Path = typer.Option(..., "--file", help="JSON download request (see: djlib schemas)."),
) -> None:
    """Download selected public YouTube, SoundCloud or Bandcamp recordings.

    The JSON file names each recording and a retry token (idempotency_key).
    """
    request = DownloadRequest.model_validate_json(file.read_text(encoding="utf-8"))
    emit(client(ctx).request("POST", "/downloads", data=request.model_dump(mode="json")))


@app.command("source-inspect", hidden=True)
@handled
def source_inspect(
    ctx: typer.Context,
    url: str,
    comments: int = typer.Option(
        0, "--comments", min=0, max=2000, help="Also read up to this many listener comments."
    ),
) -> None:
    """Read a set's description and chapters (else its MixesDB tracklist), and optionally its
    comments."""
    data = {"url": url, "comments": comments, "mixesdb": True}
    emit(client(ctx).request("POST", "/sources/inspect", data=data))


@app.command(rich_help_panel=LIBRARY)
@handled
def library(
    ctx: typer.Context,
    words: Annotated[
        list[str] | None, typer.Argument(metavar="[QUERY]", help="Artist, title or mix.")
    ] = None,
    query: str = typer.Option("", "--query", "-q", help="Match artist, title or mix."),
    limit: int = typer.Option(20, min=1, max=100),
    after: str | None = typer.Option(None, help="Cursor from the previous page."),
) -> None:
    """Browse and search indexed tracks."""
    query = " ".join([*(words or []), query]).strip()
    # The view and its "more" command read the query from here.
    ctx.params["query"] = query
    params = {"query": query, "limit": limit}
    if after is not None:
        params["after"] = after
    emit(client(ctx).request("GET", "/library", params=params))


app.command("search", hidden=True)(library)


@handled
def collections(
    ctx: typer.Context,
    query: str = typer.Option("", "--query", "-q", help="Match a name or ID."),
    limit: int = typer.Option(20, min=1, max=100),
    after: str | None = typer.Option(None, help="Cursor from the previous page."),
):
    """Your crates, newest first."""
    from djlib.interfaces.rekordbox_cli import remembered

    params = {"query": query, "limit": limit}
    if after is not None:
        params["after"] = after
    reply = client(ctx).request("GET", "/collections", params=params)
    # The same rekordbox/USB record `status` shows: what djlib pushed and last checked.
    history = remembered(ctx.obj)
    for row in reply["result"].get("collections") or []:
        done = history.get(row.get("collection_id"), {})
        row["rekordbox"] = {
            "playlist": done.get("playlist"),
            "pushed_at": done.get("pushed_at"),
            "usb": done.get("usb"),
        }
    emit(reply)


app.command("crates", rich_help_panel=LIBRARY)(collections)
app.command("collections", hidden=True)(collections)


@app.command("reconcile", hidden=True)
@handled
def reconcile(
    ctx: typer.Context,
    file: Path = typer.Option(..., "--file", help="JSON reconcile request (see: djlib schemas)."),
):
    """Update the catalog after files moved or changed on disk; the file lists each change."""
    from djlib.domain.reconciliation_contracts import ReconcileRequest

    request = ReconcileRequest.model_validate_json(file.read_text(encoding="utf-8"))
    emit(client(ctx).request("POST", "/reconciliations", data=request.model_dump(mode="json")))


@handled
def collection(
    ctx: typer.Context,
    collection_id: Annotated[
        str,
        typer.Argument(
            metavar="[CRATE]",
            help="Crate name, ID start (6+ characters) or last (the default).",
            show_default=False,
        ),
    ] = "last",
    after: int = typer.Option(0, min=0, help="Offset from the previous page."),
    limit: int = typer.Option(50, min=1, max=100),
) -> None:
    """Show the tracks in a crate."""
    local = client(ctx)
    try:
        collection_id = handles.resolve(local, "collection", collection_id)
    except AppError as error:
        newest = collection_id.strip().lower() == "last"
        if error.code != "NOT_FOUND" or not newest or terminal.current().json:
            raise
        # Nothing made yet: the same friendly start as `djlib crates` (JSON keeps the error).
        views.show(terminal.current(), "collections", envelope({"collections": [], "total": 0}))
        return
    emit(
        local.request(
            "GET", f"/collections/{collection_id}", params={"after": after, "limit": limit}
        )
    )


app.command("crate", rich_help_panel=LIBRARY)(collection)
app.command("collection", hidden=True)(collection)


@app.command(hidden=True)
@handled
def export(
    ctx: typer.Context,
    collection_id: Annotated[str, typer.Argument(metavar="CRATE", help=CRATE_HELP)],
    key: str | None = typer.Option(None, "--key", help=KEY_HELP, hidden=True),
) -> None:
    """Write a hash-checked manifest, M3U playlist and experimental rekordbox XML."""
    key = submission_key(key, "export")
    local = client(ctx)
    collection_id = handles.resolve(local, "collection", collection_id)
    emit(
        local.request(
            "POST", "/exports", data={"collection_id": collection_id, "idempotency_key": key}
        )
    )


@app.command("import-rekordbox", hidden=True)
@handled
def import_rekordbox(
    ctx: typer.Context,
    path: Annotated[Path, typer.Argument(help="rekordbox File > Export Collection in xml format.")],
) -> None:
    """Bring rekordbox's BPM and key analysis into your catalog.

    Tracks match by exact file location. Values you set yourself are never overwritten.
    """
    import shutil

    ctx.obj.config()
    source = path.expanduser().absolute()
    if not source.is_file():
        raise AppError("FILE_REQUIRED", "Choose the exported rekordbox XML file.")
    if source.stat().st_size > 32 * 1024 * 1024:
        raise AppError("NATIVE_XML_LIMIT", "Native XML is limited to 32 MiB.")
    # The coordinator only reads allowed folders; this explicit choice is copied into the
    # workspace instead of widening that permission.
    target = ctx.obj.incoming / "rekordbox" / f"collection-{datetime.now():%Y%m%d-%H%M%S}.xml"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    emit(client(ctx).request("POST", "/analysis/rekordbox", data={"path": str(target)}))


@app.command("usb-preflight", hidden=True)
@handled
def usb_preflight(
    ctx: typer.Context,
    path: Path,
    required_bytes: int = typer.Option(0, min=0, help="Space you expect to need, in bytes."),
) -> None:
    """Check a mounted drive's free space without writing to it."""
    emit(
        client(ctx).request(
            "POST",
            "/devices/preflight",
            data={"path": local_path(path), "required_bytes": required_bytes},
        )
    )


@jobs.command("list")
@handled
def job_list(
    ctx: typer.Context,
    limit: int = typer.Option(20, min=1, max=100),
    query: str = typer.Option("", "--query", "-q", help="Match a name or ID."),
    after: str | None = typer.Option(None, help="Cursor from the previous page."),
) -> None:
    """List recent jobs, newest first."""
    params = {"limit": limit, "query": query}
    if after is not None:
        params["after"] = after
    emit(client(ctx).request("GET", "/jobs", params=params))


@delivery.command("list")
@handled
def delivery_list(
    ctx: typer.Context,
    query: str = typer.Option("", "--query", "-q", help="Match a name or ID."),
    limit: int = typer.Option(20, min=1, max=100),
    after: str | None = typer.Option(None, help="Cursor from the previous page."),
):
    """List saved deliveries. Stored observations are not a fresh verification."""
    params = {"query": query, "limit": limit}
    if after is not None:
        params["after"] = after
    emit(client(ctx).request("GET", "/deliveries", params=params))


@delivery.command("targets")
@handled
def delivery_targets(ctx: typer.Context) -> None:
    """List supported app and player targets (these do not prove hardware playback)."""
    emit(client(ctx).request("GET", "/delivery-targets"))


@delivery.command("plan")
@handled
def delivery_plan(
    ctx: typer.Context,
    file: Path | None = typer.Option(None, "--file", help="JSON delivery request."),
    collection: list[str] = typer.Option(
        None, "--collection", help="Crate to deliver (name, ID or last); repeat for several."
    ),
    workflow: str | None = typer.Option(
        None, help="rekordbox_import, serato_import, rekordbox_usb or serato_portable."
    ),
    app_version: str | None = typer.Option(None, help="Version shown in the app's About box."),
    name: str | None = typer.Option(None, help="Delivery name; defaults to the collection's."),
    player: str | None = typer.Option(None, help="Player profile for rekordbox_usb."),
    full: bool = typer.Option(False, "--full", help="Deliver everything, not a small pilot."),
) -> None:
    """Freeze collections for a pilot (default) or full delivery to one target.

    Use flags (--collection CRATE --workflow rekordbox_import --app-version 7.2.3) or --file.
    """
    if file is not None:
        body = DeliveryRequest.model_validate_json(file.read_text(encoding="utf-8"))
    elif collection and workflow and app_version:
        local = client(ctx)
        collection = [handles.resolve(local, "collection", value) for value in collection]
        if name is None:
            first = local.request("GET", f"/collections/{collection[0]}", params={"limit": 1})
            name = f"{first['result']['name']} ({workflow.replace('_', ' ')})"
        body = DeliveryRequest(
            name=name,
            collection_ids=collection,
            workflow=workflow,
            app_version=app_version,
            hardware_profile=player,
            phase="full" if full else "pilot",
        )
    else:
        raise AppError(
            "INPUT_INVALID",
            "Pass --file, or --collection, --workflow and --app-version.",
        )
    emit(client(ctx).request("POST", "/deliveries", data=body.model_dump(mode="json")))


@delivery.command("get")
@handled
def delivery_get(ctx: typer.Context, delivery_id: str) -> None:
    """Show a delivery's stages, blockers and the next step."""
    emit(client(ctx).request("GET", f"/deliveries/{delivery_id}"))


@delivery.command("prepare")
@handled
def delivery_prepare(
    ctx: typer.Context,
    delivery_id: str,
    revision: int = typer.Option(..., help="Current delivery revision."),
    key: str | None = typer.Option(None, "--key", help=KEY_HELP, hidden=True),
) -> None:
    """Make separate tagged working copies and import playlists. Never writes to USB."""
    emit(
        client(ctx).request(
            "POST",
            f"/deliveries/{delivery_id}/prepare",
            data={"revision": revision, "idempotency_key": submission_key(key, "prepare")},
        )
    )


@delivery.command("bind-device")
@handled
def delivery_bind(
    ctx: typer.Context,
    delivery_id: str,
    path: Path,
    revision: int = typer.Option(..., help="Current delivery revision."),
) -> None:
    """Record the exact mounted USB volume, read-only."""
    emit(
        client(ctx).request(
            "POST",
            f"/deliveries/{delivery_id}/device",
            data={"revision": revision, "path": local_path(path)},
        )
    )


@delivery.command("observe")
@handled
def delivery_observe(
    ctx: typer.Context,
    delivery_id: str,
    file: Path | None = typer.Option(
        None, help="JSON observation (see: djlib schemas). A terminal can ask instead."
    ),
    stage: str | None = typer.Option(
        None, help="Stage to record when prompting; defaults to the delivery's next step."
    ),
) -> None:
    """Record what you actually saw in the DJ app or on the player.

    In a terminal, omit --file to answer a few questions about the frozen track list.
    """
    if file is not None:
        body = DeliveryObservation.model_validate_json(file.read_text(encoding="utf-8"))
    elif terminal.current().json:
        raise AppError("INPUT_INVALID", "Pass --file with an observation JSON.")
    else:
        from djlib.interfaces.guided import observe

        body = observe(terminal.current(), client(ctx), delivery_id, stage)
    emit(
        client(ctx).request(
            "POST", f"/deliveries/{delivery_id}/observations", data=body.model_dump(mode="json")
        )
    )


@delivery.command("verify-device")
@handled
def delivery_verify(
    ctx: typer.Context,
    delivery_id: str,
    revision: int = typer.Option(..., help="Current delivery revision."),
) -> None:
    """Re-read audio hashes from the bound USB volume."""
    emit(
        client(ctx).request(
            "POST", f"/deliveries/{delivery_id}/verify", data={"revision": revision}
        )
    )


@delivery.command("verify-app")
@handled
def delivery_verify_app(
    ctx: typer.Context,
    delivery_id: str,
    revision: int = typer.Option(..., help="Current delivery revision."),
) -> None:
    """Check working files after import and analysis. No USB or player needed."""
    emit(
        client(ctx).request(
            "POST", f"/deliveries/{delivery_id}/verify-app", data={"revision": revision}
        )
    )


@delivery.command("inspect-native-xml")
@handled
def delivery_native_xml(
    ctx: typer.Context,
    delivery_id: str,
    path: Path,
    revision: int = typer.Option(..., help="Current delivery revision."),
) -> None:
    """Compare a rekordbox Collection XML export with the prepared playlists (read-only)."""
    emit(
        client(ctx).request(
            "POST",
            f"/deliveries/{delivery_id}/native-xml",
            data={"revision": revision, "path": local_path(path)},
        )
    )


@jobs.command("get")
@handled
def job_get(ctx: typer.Context, job_id: str) -> None:
    """Show a job's state, item counts and result."""
    emit(client(ctx).request("GET", f"/jobs/{job_id}"))


@jobs.command("wait")
@handled
def job_wait(
    ctx: typer.Context,
    job_id: str,
    timeout: float = typer.Option(30, min=0, max=60, help="Seconds to wait."),
) -> None:
    """Wait briefly for a job to finish.

    A timeout leaves the job running and exits with code 3.
    """
    term = terminal.current()
    if term.json:
        reply = client(ctx).wait(job_id, timeout)
        emit(reply)
        result = reply["result"]
        views.exit_for_job(result, timed_out=bool(result.get("timed_out")))
        return
    _watch(ctx, job_id, timeout)


@jobs.command("watch")
@handled
def job_watch(ctx: typer.Context, job_id: str) -> None:
    """Follow a job until it finishes.

    Ctrl-C stops watching; the job keeps running.
    """
    term = terminal.current()
    if term.json:
        local = client(ctx)
        while True:
            reply = local.wait(job_id, 60)
            if not reply["result"].get("timed_out"):
                break
        emit(reply)
        views.exit_for_job(reply["result"])
        return
    _watch(ctx, job_id, None)


def _watch(ctx: typer.Context, job_id: str, timeout: float | None) -> None:
    term = terminal.current()
    local = client(ctx)
    job = local.request("GET", f"/jobs/{job_id}")["result"]
    followed = terminal.follow(term, local, job, timeout)
    views.job_card(term, followed.job, detached=followed.detached, timed_out=followed.timed_out)
    views.exit_for_job(followed.job, detached=followed.detached, timed_out=followed.timed_out)


@jobs.command("items")
@handled
def job_items(
    ctx: typer.Context,
    job_id: str,
    after: int = typer.Option(-1, help="Position from the previous page."),
    limit: int = typer.Option(20, min=1, max=100),
    state: str | None = typer.Option(None, help="Only this state, e.g. failed."),
) -> None:
    """List a job's items, e.g. which files failed and why."""
    params = {"after": after, "limit": limit}
    if state:
        params["state"] = state
    emit(client(ctx).request("GET", f"/jobs/{job_id}/items", params=params))


@jobs.command("events")
@handled
def job_events(ctx: typer.Context, job_id: str, after: int = typer.Option(0, min=0)) -> None:
    """Print a job's event log as JSON."""
    emit(client(ctx).request("GET", f"/jobs/{job_id}/events", params={"after": after}))


@jobs.command("control")
@handled
def job_control(
    ctx: typer.Context,
    job_id: str,
    action: Annotated[str, typer.Argument(help="pause, resume, cancel or retry")],
) -> None:
    """Pause, resume, cancel or retry a job.

    A retry keeps the items that already succeeded.
    """
    emit(client(ctx).request("POST", f"/jobs/{job_id}/control", data={"action": action}))


@reviews.command("list")
@handled
def review_list(
    ctx: typer.Context, job_id: str | None = typer.Option(None, help="Only this job's reviews.")
) -> None:
    """List open metadata conflicts and how to resolve each one."""
    emit(client(ctx).request("GET", "/reviews", params={"job_id": job_id} if job_id else {}))


@reviews.command("resolve")
@handled
def review_resolve(
    ctx: typer.Context,
    review_id: str,
    revision: int = typer.Option(..., help="The review's current revision."),
    choice: str = typer.Option(..., help="accept_requested, use_file_metadata or skip"),
) -> None:
    """Resolve a conflict: accept_requested, use_file_metadata or skip."""
    emit(
        client(ctx).request(
            "POST", f"/reviews/{review_id}", data={"revision": revision, "choice": choice}
        )
    )


@service.command("status")
@handled
def service_status(ctx: typer.Context) -> None:
    """Show whether the background service is running (does not start it)."""
    emit(envelope({"url": client(ctx).discover()}))


@service.command("start")
@handled
def service_start(ctx: typer.Context) -> None:
    """Start the background service, or reuse the running one.

    Useful before an assistant connects over MCP.
    """
    local = client(ctx)
    url = local.start()
    emit(envelope({"url": url, "application_version": __version__}))


@service.command("stop")
@handled
def service_stop(ctx: typer.Context) -> None:
    """Stop the background service.

    Running work is checkpointed first; accepted jobs stay saved.
    """
    local = client(ctx)
    if local.discover():
        emit(local.request("POST", "/shutdown"))
    else:
        emit(envelope({"state": "not_running"}))


@mcp.command("serve")
def mcp_serve(ctx: typer.Context) -> None:
    """Run MCP over stdio; stdout is reserved for protocol messages."""
    from djlib.interfaces.mcp_server import build_server

    try:
        # No config() check: without a workspace the server still starts and every tool
        # answers WORKSPACE_REQUIRED with the `djlib init` command, so a plugin installed
        # before setup isn't a dead server.
        build_server(ctx.obj).run(transport="stdio")
    except (AppError, OSError, ValueError) as exc:
        # A CLI JSON error on stdout would corrupt the MCP transport before initialization.
        message = exc.message if isinstance(exc, AppError) else "Check workspace and MCP setup."
        typer.echo(message, err=True)
        raise typer.Exit(code=2) from exc


register_commands(app, client, emit, handled, panel=LIBRARY)

from djlib.interfaces.rekordbox_cli import register_rekordbox  # noqa: E402

register_rekordbox(app, client, emit, handled, panel=DELIVER, start_panel=START)

from djlib.interfaces.upgrade_cli import register_upgrade  # noqa: E402

register_upgrade(app, client, emit, handled, panel=SETTINGS)

from djlib.interfaces.shazam_cli import register_shazam  # noqa: E402

register_shazam(app, client, emit, handled, panel=LIBRARY)

from djlib.interfaces.identify_cli import register_identify  # noqa: E402

register_identify(app, client, emit, handled, panel=START)

from djlib.interfaces.rip_cli import register_rip  # noqa: E402

register_rip(app, client, emit, handled, panel=LIBRARY)

from djlib.interfaces.gig_cli import register_gig  # noqa: E402
from djlib.interfaces.inbox_cli import register_inbox  # noqa: E402
from djlib.interfaces.prep_cli import register_prep  # noqa: E402
from djlib.interfaces.rule_cli import register_rules  # noqa: E402
from djlib.interfaces.shortlist_cli import register_shortlists  # noqa: E402

register_prep(app, client, emit, handled, LIBRARY, DELIVER)
register_gig(app, client, emit, handled, DELIVER)
register_rules(app, client, emit, handled, LIBRARY)
register_inbox(app, client, emit, handled, LIBRARY)
register_shortlists(app, client, emit, handled, LIBRARY)

for group in app.registered_groups:
    if group.name in DEFAULT_COMMANDS:
        default = {"default_command": DEFAULT_COMMANDS[group.name]}
        group.typer_instance.info.cls = type("DefaultGroup", (DefaultCommandGroup,), default)
    else:
        group.typer_instance.info.cls = VisibleSuggestions


def hoisted(arguments: list[str]) -> list[str]:
    """Move ``--json`` and ``-w/--workspace PATH`` given after the subcommand to the front.

    They belong to ``djlib`` itself, so ``djlib scan -w ~/lib`` means ``djlib -w ~/lib scan``.
    Nothing after ``--`` moves.
    """
    boundary = arguments.index("--") if "--" in arguments else len(arguments)
    head, front, rest = arguments[:boundary], [], []
    index = 0
    while index < len(head):
        argument = head[index]
        if argument == "--json":
            if argument not in front:
                front.append(argument)
        elif argument in {"-w", "--workspace"} and index + 1 < len(head):
            front += [argument, head[index + 1]]
            index += 1
        elif argument.startswith("--workspace="):
            front.append(argument)
        else:
            rest.append(argument)
        index += 1
    return [*front, *rest, *arguments[boundary:]]


def main() -> None:
    """Console entry point; also accepts ``--json`` and ``-w PATH`` after the subcommand."""
    arguments = hoisted(sys.argv[1:])
    try:
        app(args=arguments, prog_name="djlib")
    except KeyboardInterrupt:
        # Accepted jobs belong to the coordinator; stopping this client never cancels them.
        sys.stderr.write("\nInterrupted. Accepted jobs keep running; see 'djlib jobs list'.\n")
        raise SystemExit(130) from None


if __name__ == "__main__":
    main()
