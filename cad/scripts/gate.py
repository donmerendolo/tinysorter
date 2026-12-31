"""One-command sequential G6 release gate runner for tinysorter CAD.

Runs every check safely in order (never running VTK renders concurrently with tests or
polluting warm pytest timings), stops on the first failure, and prints a compact summary table.
Pure Python standard library; invoke via `uv --directory cad run python scripts/gate.py`.
"""

import argparse
import json
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

CAD = Path(__file__).resolve().parents[1]
OUT = CAD / "out"
CLI_BOOT = "from tinysorter_cad.cli import main; main()"
EXPECTED_PNGS = (
    "hero_desktop_3lvl.png",
    "hero_desktop_2lvl.png",
    "overview_desktop_3lvl.png",
    "overview_desktop_2lvl.png",
    "detail_chute_desktop_3lvl.png",
    "detail_chute_desktop_2lvl.png",
    "detail_feeder.png",
)
EXACT_FILTER = "overlap or keepout or rotates or swings or turns or slides or ball or seals or interference_engine or self_check or clash_details"
MIN_PNG_BYTES = 100_000
PYTEST_SUMMARY = re.compile(r"(\d+\s+passed.*?)\s+in\s+([\d.]+)s")


def _run(label: str, cmd: list[str]) -> tuple[subprocess.CompletedProcess, float]:
    t0 = time.perf_counter()
    done = subprocess.run(cmd, cwd=CAD, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    elapsed = time.perf_counter() - t0
    if done.returncode != 0:
        print(f"\nFAIL [{label}] (exit {done.returncode}, {elapsed:.1f}s): {' '.join(cmd)}", file=sys.stderr)
        if done.stdout.strip():
            print("--- stdout (tail) ---\n" + "\n".join(done.stdout.splitlines()[-40:]), file=sys.stderr)
        if done.stderr.strip():
            print("--- stderr (tail) ---\n" + "\n".join(done.stderr.splitlines()[-40:]), file=sys.stderr)
        raise SystemExit(done.returncode)
    return done, elapsed


def _parse_pytest(stdout: str, label: str) -> tuple[str, float]:
    if re.search(r"\bwarning[s]?\b", stdout, re.I):
        print(f"\nFAIL [{label}]: unexpected warning in pytest output:\n" + "\n".join(stdout.splitlines()[-25:]), file=sys.stderr)
        raise SystemExit(1)
    matches = PYTEST_SUMMARY.findall(stdout)
    if not matches:
        print(f"\nFAIL [{label}]: could not parse pytest summary:\n{stdout[-1000:]}", file=sys.stderr)
        raise SystemExit(1)
    summary, secs = matches[-1]
    return summary, float(secs)


def _cli(*args: str) -> list[str]:
    return [sys.executable, "-c", CLI_BOOT, *args]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-render", action="store_true", help="skip solo PNG render and size check")
    parser.add_argument("--skip-nodev", action="store_true", help="skip fresh build123d-only parity venv check")
    parser.add_argument("--warm-runs", type=int, default=3, help="number of solo warm default pytest runs (default: 3)")
    parser.add_argument("--warn-above", type=float, default=12.0, help="advisory warm median seconds to trigger --durations=10 (never fails)")
    args = parser.parse_args(argv)
    if args.warm_runs < 1:
        parser.error("--warm-runs must be >= 1")

    rows: list[tuple[str, str, str]] = []

    def record(gate: str, result: str, t: str) -> None:
        rows.append((gate, result, t))
        print(f"ok  {gate}  {result}  ({t})", flush=True)

    # 1. Pure-Python layout check
    done, dt = _run("check-layout", _cli("check-layout"))
    layout_data = json.loads(done.stdout)
    if not all(item["ok"] for item in layout_data):
        raise SystemExit("FAIL [check-layout]: one or more presets reported ok=false")
    record("1. check-layout", f"ok ({len(layout_data)} presets)", f"{dt:.2f} s")

    # 2. Ruff lint
    _, dt = _run("ruff", [sys.executable, "-m", "ruff", "check", "src", "tests", "scripts"])
    record("2. ruff", "0 errors", f"{dt:.2f} s")

    # 3. Build CAD exports
    _, dt = _run("build", _cli("build"))
    record("3. build", "GLB + HTML updated", f"{dt:.2f} s")

    # 4. Solo render + black-frame size guard
    if args.skip_render:
        record("4. render (solo)", "skipped", "-")
    else:
        _, dt = _run("render", _cli("render"))
        too_small = []
        for name in EXPECTED_PNGS:
            p = OUT / name
            size = p.stat().st_size if p.is_file() else 0
            if size < MIN_PNG_BYTES:
                too_small.append(f"{name}={size}")
        if too_small:
            raise SystemExit(f"FAIL [render]: missing or suspiciously small PNG(s) (< {MIN_PNG_BYTES} B): {', '.join(too_small)}")
        record("4. render (solo)", f"{len(EXPECTED_PNGS)} PNGs >= 100 KB", f"{dt:.2f} s")

    # 5. Cold pytest
    done, _ = _run("pytest cold", [sys.executable, "-m", "pytest", "-q", "--cache-clear"])
    summary, secs = _parse_pytest(done.stdout, "pytest cold")
    record("5. pytest cold", f"{summary}, 0 warn", f"{secs:.2f} s")

    # 6. Solo sequential warm pytest runs
    warm_times: list[float] = []
    warm_summary = ""
    for i in range(1, args.warm_runs + 1):
        done, _ = _run(f"pytest warm {i}/{args.warm_runs}", [sys.executable, "-m", "pytest", "-q"])
        warm_summary, secs = _parse_pytest(done.stdout, f"pytest warm {i}/{args.warm_runs}")
        warm_times.append(secs)
    median = statistics.median(warm_times)
    times_str = " / ".join(f"{t:.2f}" for t in warm_times)
    note = ""
    if median > args.warn_above:
        note = f" (> {args.warn_above:.1f} s advisory)"
        prof, _ = _run("pytest durations", [sys.executable, "-m", "pytest", "-q", "--durations=10"])
        print(f"\nAdvisory: warm median {median:.2f}s > {args.warn_above:.1f}s. Top 10 durations:")
        for line in prof.stdout.splitlines():
            if line.startswith("=") or "call " in line or "setup " in line:
                print("  " + line)
    record(f"6. pytest warm ({args.warm_runs}x solo)", f"{warm_summary}, 0 warn [{times_str}]{note}", f"{median:.2f} s med")

    # 7. Full release pytest
    done, _ = _run("pytest release", [sys.executable, "-m", "pytest", "-q", "-m", ""])
    summary, secs = _parse_pytest(done.stdout, "pytest release")
    record("7. pytest release", f"{summary}, 0 warn", f"{secs:.2f} s")

    # 8. Pure OCCT exact pytest
    done, _ = _run("pytest exact", [sys.executable, "-m", "pytest", "-q", "--exact", "-k", EXACT_FILTER])
    summary, secs = _parse_pytest(done.stdout, "pytest exact")
    record("8. pytest --exact", f"{summary}, 0 warn", f"{secs:.2f} s")

    # 9. Report + clashes on both presets
    t0 = time.perf_counter()
    rep, _ = _run("report", _cli("report"))
    report_data = json.loads(rep.stdout)
    bad_psu = [r["variant"] for r in report_data if r.get("psu_cuts", -1) != 0]
    if bad_psu:
        raise SystemExit(f"FAIL [report]: non-zero psu_cuts for {', '.join(bad_psu)}")
    clash_notes = []
    for item in report_data:
        preset = item["variant"]
        cl, _ = _run(f"inspect --clashes {preset}", _cli("inspect", "--preset", preset, "--clashes"))
        cl_data = json.loads(cl.stdout)
        if cl_data["unexpected"] != 0:
            raise SystemExit(f"FAIL [clashes {preset}]: {cl_data['unexpected']} unexpected clash(es):\n{cl.stdout}")
        clash_notes.append(f"{preset}:0")
    record("9. report + clashes", f"psu_cuts=0, unexpected ({', '.join(clash_notes)})", f"{time.perf_counter() - t0:.2f} s")

    # 10. Runtime-only venv parity check
    if args.skip_nodev:
        record("10. check_nodev", "skipped", "-")
    else:
        _, dt = _run("check_nodev", [sys.executable, str(CAD / "scripts" / "check_nodev.py")])
        record("10. check_nodev", "4 files byte-exact", f"{dt:.2f} s")

    print("\n| Gate | Result | Time |")
    print("|---|---|---|")
    for gate, result, t in rows:
        print(f"| {gate} | {result} | {t} |")


if __name__ == "__main__":
    main()
