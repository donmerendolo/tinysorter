"""Command line entry point: check the layout, build the files of both machines, render them, or report their engineering numbers.
For whoever changes the model: `inspect` answers questions about the solids, `snap` draws a few of them, and `diff` compares two JSON snapshots."""

import argparse
import json
import re
from pathlib import Path

from .params import PRESETS, VIEW_ANGLES

SHEETS = ("hero", "overview", "chute", "feeder")


def _numbers(text: str, count: int) -> tuple[float, ...]:
    values = tuple(float(v) for v in re.split(r"[,\s]+", text.strip()))
    if len(values) != count:
        raise ValueError
    return values


def view(text: str) -> tuple[str, tuple[float, float]]:
    named = {name.lower(): name for name in VIEW_ANGLES}.get(text.lower())
    if named:
        return named, VIEW_ANGLES[named]
    az, el = _numbers(text, 2)
    return f"view {az:g},{el:g}", (az, el)


def section(text: str) -> tuple[float, ...]:
    x0, x1, y0, y1, z0, z1 = values = _numbers(text, 6)
    if not (x0 < x1 and y0 < y1 and z0 < z1):
        raise ValueError
    return values


def size(text: str) -> tuple[int, int]:
    wide, high = (int(v) for v in text.lower().split("x"))
    if not (200 <= wide <= 8000 and 100 <= high <= 8000):
        raise ValueError
    return wide, high


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tinysorter-cad", description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parents[2] / "out", help="output folder (default: cad/out)")
    commands = parser.add_subparsers(dest="command", required=True)
    check_cmd = commands.add_parser("check-layout", help="print the layout of both machines as JSON, from the parameters alone, in a blink; fails if a check does")
    check_cmd.add_argument("--set", action="append", default=[], metavar="FIELD=VALUE", help="override a SorterConfig field before checking (repeatable, e.g. --set c3_drop=100 --set frame_x=-240,366)")
    bench = commands.add_parser("export-bench", help="write print-ready STLs and laser DXFs for one bench preset")
    bench.add_argument("--preset", choices=tuple(PRESETS), default="desktop_3lvl")
    build = commands.add_parser("build", help="write the viewer, index.html and one GLB for each machine")
    build.add_argument("--step", action="store_true", help="also write STEP AP242 (slower)")
    render = commands.add_parser("render", help="write the PNG review sheets; needs the packages of the dev group")
    render.add_argument("--only", nargs="+", choices=SHEETS, metavar="SHEET", help=f"only these sheets: {', '.join(SHEETS)}")
    commands.add_parser("report", help="print engineering numbers measured on the solids, as JSON")

    pose = argparse.ArgumentParser(add_help=False)
    pose.add_argument("--preset", choices=tuple(PRESETS), default="desktop_3lvl")
    pose.add_argument("--angle", type=float, default=0.0, help="of the drum, in degrees")
    pose.add_argument("--flap", type=int, help="the level whose flap is open (default: none)")
    pose.add_argument("--frame", choices=("world", "chute"), default="world", help="chute: turned back, so that the chute points along +x")
    matching = "A PATTERN is a glob for a whole label, kind or group (bin_L1_[1], level_1, c3), or any part of one (servo), in any case."
    inspect = commands.add_parser("inspect", parents=[pose], help="answer a question about the placed solids, as JSON in mm", description=matching)
    inspect._negative_number_matcher = re.compile(r"-[\d.]")  # "--rot -180,0,46" is a value. Private; without it "--rot=-180,0,46" still works
    what = inspect.add_mutually_exclusive_group(required=True)
    what.add_argument("--list", action="store_true", help="every solid")
    what.add_argument("--bbox", nargs="+", metavar="PATTERN", help="the boxes of these solids")
    what.add_argument("--clearance", action="append", nargs=2, metavar=("PAT_A", "PAT_B"), help="exact distance between two sets of solids, and where it is; may be repeated, for a list")
    what.add_argument("--clashes", action="store_true", help="what overlaps in the machine, and what stands in a keep-out")
    what.add_argument("--dfm", nargs="+", metavar="PATTERN", help="DFM metrics (size, solids, faces, valid, overhang >45 deg, min_wall) for matching solids")
    inspect.add_argument("--rot", type=lambda text: _numbers(text, 3), default=(0.0, 0.0, 0.0), metavar="RX,RY,RZ", help="Euler XYZ rotation in degrees applied before --dfm (e.g. '180,0,46')")
    snap = commands.add_parser("snap", parents=[pose], help="draw the solids that match as one small PNG; needs the packages of the dev group", description=matching)
    snap._negative_number_matcher = re.compile(r"-[\d.]")  # "--view -30,20" is a value. Private; without it "--view=-30,20" still works
    snap.add_argument("patterns", nargs="+", metavar="PATTERN")
    snap.add_argument("--view", type=view, default="Isometric", help=f"{', '.join(VIEW_ANGLES)}, or AZ,EL in degrees")
    snap.add_argument("--context", nargs="+", default=(), metavar="PATTERN", help="also draw these, faded, without widening the view")
    snap.add_argument("--section", type=section, metavar="x0,x1,y0,y1,z0,z1", help="keep only what is in this box, in the chosen frame")
    snap.add_argument("--size", type=size, default="800x600", metavar="WxH", help="of the drawing; the legend goes below it (default: 800x600)")
    snap.add_argument("--out", type=Path, dest="png", metavar="PATH", help="a .png file, or a folder for snap.png (default: the global --out)")
    diff = commands.add_parser("diff", help="what changed between two JSON snapshots of check-layout or report")
    diff.add_argument("files", nargs="*", type=Path, metavar="BEFORE.json AFTER.json")
    diff.add_argument("--against", type=Path, metavar="BASELINE.json", help="compare the layout as it is now with this snapshot of check-layout")
    diff.add_argument("--tol", type=float, default=1e-6, help="numbers this close are the same (default: 1e-6)")
    diff.add_argument("--json", action="store_true", help="print JSON instead of a table")
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command == "diff" and len(args.files) != (0 if args.against else 2):
        parser.error("diff takes either BEFORE.json AFTER.json or --against BASELINE.json")

    # Imported late: neither --help nor check-layout nor diff waits for the CAD kernel
    written = []
    if args.command == "check-layout":
        from .layout import check, parse_overrides
        try:
            overrides = parse_overrides(args.set)
            found = [check(name, cfg.with_(**overrides) if overrides else None) for name, cfg in PRESETS.items()]
        except ValueError as error:
            raise SystemExit(f"tinysorter-cad check-layout: {error}") from None
        print(json.dumps(found, indent=2))
        if not all(f["ok"] for f in found):
            raise SystemExit(1)
    elif args.command == "diff":
        from .diff import changes, load, table
        from .layout import check
        before, after = (load(args.against), [check(name) for name in PRESETS]) if args.against else map(load, args.files)
        found = changes(before, after, args.tol)
        print(json.dumps({"changes": found}, indent=2) if args.json else table(found))
    elif args.command == "export-bench":
        from .bench import export_bench
        written = export_bench(args.out, args.preset)
    elif args.command == "build":
        from .export import build_all
        written = build_all(args.out, step=args.step)
    elif args.command == "inspect":
        from .inspect import answer
        try:
            print(json.dumps(answer(args), indent=2))
        except ValueError as error:
            raise SystemExit(f"tinysorter-cad inspect: {error}") from None
    elif args.command in ("render", "snap"):
        try:
            from .render import render_all, snap
        except ModuleNotFoundError as error:
            raise SystemExit(f"tinysorter-cad {args.command} needs the dev dependency group ({error.name} is missing): run `uv --directory cad sync --group dev`") from None
        if args.command == "render":
            written = render_all(args.out, args.only or SHEETS)
        else:
            target = args.png or args.out
            path = target if target.suffix.lower() == ".png" else target / "snap.png"
            try:
                snap(args.patterns, path, args.preset, args.view, args.angle, args.flap, args.frame, args.context, args.section, args.size)
            except ValueError as error:
                raise SystemExit(f"tinysorter-cad snap: {error}") from None
            print(f"{path}  {path.stat().st_size / 1e3:.0f} kB")
    else:
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor

        from .analysis import report
        with ProcessPoolExecutor(max_workers=len(PRESETS), mp_context=multiprocessing.get_context("spawn")) as pool:
            print(json.dumps(list(pool.map(report, PRESETS)), indent=2))
    for path in written:
        print(f"{path.relative_to(args.out)}  {path.stat().st_size / 1e6:.2f} MB")
