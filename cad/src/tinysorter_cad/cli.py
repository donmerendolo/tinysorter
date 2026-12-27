"""Command line entry point: build the files of both machines, or report their engineering numbers."""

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
    build = commands.add_parser("build", help="write viewer.html and index.html, and GLB and DXF in one folder for each machine")
    build.add_argument("--step", action="store_true", help="also write STEP AP242 (slower)")
    commands.add_parser("report", help="print engineering numbers as JSON")
    for name in ("render", "bom"):
        commands.add_parser(name, help="not ported to v0.18 yet")
    args = parser.parse_args(argv)
    if args.command in ("render", "bom"):  # render.py, bom.py and thumbs.py still describe v0.17
        parser.error(f"`{args.command}` is not ported to the v0.18 desktop machine yet")

    # Imported late so that --help does not wait for the CAD kernel
    if args.command == "build":
        from .export import build_all
        for path in build_all(args.out, step=args.step):
            print(f"{path.relative_to(args.out)}  {path.stat().st_size / 1e6:.2f} MB")
    else:
        from .analysis import report
        from .params import PRESETS
        with ProcessPoolExecutor(max_workers=len(PRESETS), mp_context=multiprocessing.get_context("spawn")) as pool:
            print(json.dumps(list(pool.map(report, PRESETS)), indent=2))
