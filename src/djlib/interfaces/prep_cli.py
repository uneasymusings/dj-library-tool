"""Operator-facing playlist planning and local drive-to-drive transfers."""

from pathlib import Path

import typer

from djlib.domain.errors import AppError
from djlib.exporting.usb_transfer import transfer
from djlib.interfaces import terminal
from djlib.interfaces.envelope import envelope


def register_prep(app, client, emit, handled, library_panel, usb_panel):
    @app.command("playlist", rich_help_panel=library_panel)
    @handled
    def playlist(
        ctx: typer.Context,
        prompt: str = typer.Argument(..., help="For example: 20 house tracks from 118 to 126 BPM."),
        save: str | None = typer.Option(
            None, "--save", help="Save the result under this crate name."
        ),
        model: str | None = typer.Option(
            None, help="Interpret free text with this installed Ollama model."
        ),
    ):
        """Describe a playlist and preview the tracks in order."""
        local = client(ctx)
        reply = local.request(
            "POST", "/playlists/smart/prompt", data={"prompt": prompt, "model": model}
        )
        result = reply["result"]
        if save:
            saved = local.request(
                "POST",
                "/playlists/smart/save",
                data={
                    "name": save,
                    "rules": result["rules"],
                    "preview_id": result["preview_id"],
                },
            )
            result.update(saved["result"])
        emit(reply)

    usb = typer.Typer(
        help="Copy a USB library or merge music from another drive.", no_args_is_help=True
    )
    app.add_typer(usb, name="usb", rich_help_panel=usb_panel)

    def run_transfer(source, destination, merge, apply):
        term = terminal.current()
        try:
            if term.json:
                result = transfer(source, destination, merge=merge, apply=apply)
            else:
                with term.err.status("Reading drive directories…") as status:
                    result = transfer(
                        source, destination, merge=merge, apply=apply, progress=status.update
                    )
        except OSError as exc:
            raise AppError(
                "USB_TRANSFER_IO",
                f"USB transfer could not finish ({exc}). "
                "Check the drives and retry. Completed files can be reused.",
            ) from exc
        emit(envelope(result))

    @usb.command("copy")
    @handled
    def usb_copy(
        ctx: typer.Context,
        source: Path,
        destination: Path,
        apply: bool = typer.Option(False, "--apply", help="Write and verify the files."),
    ):
        """Preview a file-level backup to an empty or matching destination."""
        run_transfer(source, destination, False, apply)

    @usb.command("merge")
    @handled
    def usb_merge(
        ctx: typer.Context,
        source: Path,
        destination: Path,
        apply: bool = typer.Option(False, "--apply", help="Write and verify the files."),
    ):
        """Add missing audio and portable playlists alongside the destination library."""
        run_transfer(source, destination, True, apply)
