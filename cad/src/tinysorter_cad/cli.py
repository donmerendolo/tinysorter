"""Command line entry point: build, render, report and bill of materials."""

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
    build = commands.add_parser("build", help="write GLB, DXF, the HTML viewer and the bill of materials")
    build.add_argument("--step", action="store_true", help="also write STEP AP242 (slower)")
    commands.add_parser("render", help="write the PNG review sheets")
    commands.add_parser("report", help="print engineering numbers as JSON")
    commands.add_parser("bom", help="write bom.json, bom.html and index.html, and print the totals")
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
    elif args.command == "bom":
        from .bom import build_pages, full_bom, summary, write_bom
        pages = build_pages()
        for path in write_bom(pages, args.out):
            print(path.name)
        print(summary(full_bom({name: bom for name, (bom, _) in pages.items()})))
    else:
        from .analysis import report
        from .params import PRESETS
        with ProcessPoolExecutor(max_workers=3, mp_context=multiprocessing.get_context("spawn")) as pool:
            print(json.dumps(list(pool.map(report, PRESETS)), indent=2))
