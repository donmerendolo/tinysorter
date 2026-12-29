"""Command line entry point: check the layout, build the files of both machines, render them, or report their engineering numbers."""

import argparse
import json
from pathlib import Path

SHEETS = ("hero", "overview", "chute", "feeder")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="tinysorter-cad", description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parents[2] / "out", help="output folder (default: cad/out)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check-layout", help="print the layout of both machines as JSON, from the parameters alone, in a blink; fails if a check does")
    build = commands.add_parser("build", help="write the viewer, index.html and one GLB for each machine")
    build.add_argument("--step", action="store_true", help="also write STEP AP242 (slower)")
    render = commands.add_parser("render", help="write the PNG review sheets; needs the packages of the dev group")
    render.add_argument("--only", nargs="+", choices=SHEETS, metavar="SHEET", help=f"only these sheets: {', '.join(SHEETS)}")
    commands.add_parser("report", help="print engineering numbers measured on the solids, as JSON")
    args = parser.parse_args(argv)

    # Imported late: neither --help nor check-layout waits for the CAD kernel
    written = []
    if args.command == "check-layout":
        from .layout import PRESETS, check
        found = [check(name) for name in PRESETS]
        print(json.dumps(found, indent=2))
        if not all(f["ok"] for f in found):
            raise SystemExit(1)
    elif args.command == "build":
        from .export import build_all
        written = build_all(args.out, step=args.step)
    elif args.command == "render":
        from .render import render_all
        written = render_all(args.out, args.only or SHEETS)
    else:
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor

        from .analysis import report
        from .params import PRESETS
        with ProcessPoolExecutor(max_workers=len(PRESETS), mp_context=multiprocessing.get_context("spawn")) as pool:
            print(json.dumps(list(pool.map(report, PRESETS)), indent=2))
    for path in written:
        print(f"{path.relative_to(args.out)}  {path.stat().st_size / 1e6:.2f} MB")
