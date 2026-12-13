"""Build a local Finder launcher for an existing djlib installation."""

import argparse
import json
import os
import shlex
import shutil
import subprocess
from pathlib import Path


def launcher(binary: Path) -> str:
    # Finder does not inherit the user's interactive PATH. Keep the entry point
    # absolute and preserve a uv-managed symlink across upgrades.
    command = shlex.quote(str(binary.absolute()))
    script = (
        'export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"; '
        f"{command} --json init >/dev/null && DJLIB_OUTPUT=pretty {command} ui >/dev/null"
    )
    return f"""const app = Application.currentApplication();
app.includeStandardAdditions = true;
try {{
    app.doShellScript({json.dumps(script)});
}} catch (error) {{
    app.displayAlert("Could not open djlib", {{message: error.message}});
}}"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", type=Path, default=shutil.which("djlib"))
    args = parser.parse_args()
    if not args.binary or not args.binary.is_file() or not os.access(args.binary, os.X_OK):
        parser.error("Choose an executable djlib installation with --binary.")
    if args.output.exists() or args.output.is_symlink() or args.output.suffix != ".app":
        parser.error("Choose an unused .app destination.")
    subprocess.run(
        ["osacompile", "-l", "JavaScript", "-o", str(args.output), "-e", launcher(args.binary)],
        check=True,
    )


if __name__ == "__main__":
    main()
