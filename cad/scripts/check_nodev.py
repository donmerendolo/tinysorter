"""Does the tool work with its one runtime dependency alone, and does it write the same files? Standard library and `uv` only.

Makes a throw-away environment with build123d, of the version in `uv.lock`, and this project; runs what must work without the dev group, and compares
the pages and both GLBs byte by byte with `cad/out`, which `tinysorter-cad build` has to have written from the same sources."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

CAD = Path(__file__).resolve().parents[1]
FILES = ("index.html", "viewer.html", *(f"{name}/tinysorter_{name}.glb" for name in ("desktop_3lvl", "desktop_2lvl")))
ENV = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "VIRTUAL_ENV")}


def run(*command, ok: bool = True) -> subprocess.CompletedProcess:
    """Stops at a command that fails, or, if `ok` is false, at one that does not."""
    done = subprocess.run([str(c) for c in command], capture_output=True, check=False, encoding="utf-8", errors="replace", env=ENV, cwd=CAD)
    if (done.returncode == 0) != ok:
        raise SystemExit(f"FAILED ({done.returncode}): {' '.join(map(str, command))}\n{done.stdout[-2000:]}\n{done.stderr[-4000:]}")
    return done


def digest(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"FAILED: {path} is missing; run `uv --directory cad run tinysorter-cad build` first")
    return sha256(path.read_bytes()).hexdigest()


def check(temp: Path) -> None:
    venv, out, locked, baseline = temp / "venv", temp / "out", temp / "locked.txt", temp / "layout.json"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    run("uv", "export", "--frozen", "--no-dev", "--no-emit-project", "--no-hashes", "--output-file", locked)
    run("uv", "venv", "--python", sys.executable, venv)
    run("uv", "pip", "install", "--python", python, "build123d>=0.15.0", "--constraint", locked)
    run("uv", "pip", "install", "--python", python, "--no-deps", "--editable", CAD)

    def tool(name: str, *args, ok: bool = True):
        done = run(python, "-c", "from tinysorter_cad.cli import main; main()", "--out", out, name, *args, ok=ok)
        print(f"ok  tinysorter-cad {name}{'' if ok else ' (refused, as it should)'}", flush=True)
        return done

    baseline.write_text(tool("check-layout").stdout, encoding="utf-8")
    with ThreadPoolExecutor(1 if os.name == "nt" else 3) as pool:  # Avoid concurrent OCCT memory peaks on Windows.
        jobs = [pool.submit(tool, *args) for args in (("report",), ("build",), ("diff", "--against", baseline), ("inspect", "--bbox", "chute_top"))]
        snap = pool.submit(tool, "snap", "chute_top", ok=False)
        report, _, layout, boxes = (job.result() for job in jobs)
    for good, what in ((len(json.loads(report.stdout)) == 2, "report"), (layout.stdout.strip() == "No differences.", "diff"),
                       (json.loads(boxes.stdout)[0]["label"] == "chute_top", "inspect"), ("needs the dev dependency group" in snap.result().stderr, "message of snap")):
        if not good:
            raise SystemExit(f"FAILED: unexpected answer: {what}")
    wrong = [name for name in FILES if digest(out / name) != digest(CAD / "out" / name)]
    if wrong:
        raise SystemExit(f"FAILED: not the same bytes as in {CAD / 'out'}: {', '.join(wrong)}. Is that build of the present sources?")
    print(f"ok  {len(FILES)} files are the same byte by byte")


def main() -> None:
    temp = Path(tempfile.mkdtemp(prefix="tinysorter_nodev_"))
    try:
        check(temp)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
        if temp.exists():
            print(f"could not remove all of {temp}", file=sys.stderr)


if __name__ == "__main__":
    main()
