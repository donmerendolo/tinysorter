"""Command line entry point: build, render and report."""

import argparse
import json
from pathlib import Path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="tinysorter-cad", description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parents[2] / "out",
                        help="output folder (default: cad/out)")
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="write GLB, DXF and the HTML viewer")
    build.add_argument("--step", action="store_true", help="also write STEP AP242 (slower)")
    commands.add_parser("render", help="write the PNG review sheets")
    commands.add_parser("report", help="print engineering numbers as JSON")
    args = parser.parse_args(argv)

    # Imported late so that --help does not wait for the CAD kernel
    if args.command == "build":
        from .export import build_all
        for path in build_all(args.out, step=args.step):
            print(f"{path.name}  {path.stat().st_size / 1e6:.2f} MB")
    elif args.command == "render":
        from .render import render_all
        for path in render_all(args.out / "renders"):
            print(path.name)
    else:
        from .analysis import report
        from .params import PRESETS
        print(json.dumps([report(name) for name in PRESETS], indent=2))
