"""Command line entry point: build the files of both machines, list or render them, or report their engineering numbers."""

import argparse
import json
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="tinysorter-cad", description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parents[2] / "out",
                        help="output folder (default: cad/out)")
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="write the viewer, the bill of materials and index.html, and GLB and DXF in one folder for each machine")
    build.add_argument("--step", action="store_true", help="also write STEP AP242 (slower)")
    commands.add_parser("bom", help="write only bom.json and bom.html, and print the totals")
    commands.add_parser("render", help="write the PNG review sheets and hero pictures; needs the packages of the dev group")
    commands.add_parser("report", help="print engineering numbers as JSON")
    args = parser.parse_args(argv)

    # Imported late so that --help does not wait for the CAD kernel
    written = []
    if args.command == "build":
        from .export import build_all
        written = build_all(args.out, step=args.step)
    elif args.command == "render":
        from .render import render_all
        written = render_all(args.out)
    elif args.command == "bom":
        from .bom import build_pages, summary, write_bom
        pages = build_pages()
        written = write_bom(pages, args.out)
        print(summary(pages))
    else:
        from .analysis import report
        from .params import PRESETS
        with ProcessPoolExecutor(max_workers=len(PRESETS), mp_context=multiprocessing.get_context("spawn")) as pool:
            print(json.dumps(list(pool.map(report, PRESETS)), indent=2))
    for path in written:
        print(f"{path.relative_to(args.out)}  {path.stat().st_size / 1e6:.2f} MB")
