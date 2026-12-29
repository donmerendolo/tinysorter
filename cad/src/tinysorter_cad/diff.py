"""What changed between two JSON snapshots of `check-layout` or `report`. Standard library only, so that it answers at once."""

import json
from pathlib import Path


def load(path: Path):
    """From bytes, so that a file which PowerShell redirected as UTF-16 reads as well."""
    try:
        return json.loads(path.read_bytes())
    except (OSError, ValueError) as error:
        raise SystemExit(f"diff: cannot read {path}: {error}") from None


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


KEYS = (("variant",), ("part", "mm"))  # what names a row, of a list of machines and of a list of cuts


def _by_key(value, keys) -> dict | None:
    """The rows of a list by what names them, if every one has a name of its own."""
    if not (isinstance(value, list) and all(isinstance(v, dict) and all(k in v for k in keys) for v in value)):
        return None
    rows = {" ".join(f"{v[k]:g}" if _number(v[k]) else str(v[k]) for k in keys): v for v in value}
    return rows if len(rows) == len(value) else None


def changes(before, after, tol: float = 1e-6, path: str = "") -> list[dict]:
    """Every field that differs. Lists of machines are matched by `variant` and lists of cuts by `part` and `mm`, any other list by position."""
    for keys in KEYS:
        named = _by_key(before, keys), _by_key(after, keys)
        if any(named) and None not in named:
            before, after = named
    if isinstance(before, dict) and isinstance(after, dict):
        keys = [(f"{path}.{k}" if path else str(k), k) for k in [*before, *(k for k in after if k not in before)]]
        old, new = before, after
    elif isinstance(before, list) and isinstance(after, list):
        keys = [(f"{path}[{i}]", i) for i in range(max(len(before), len(after)))]
        old, new = dict(enumerate(before)), dict(enumerate(after))
    elif _number(before) and _number(after):
        delta = after - before
        return [] if before == after or abs(delta) <= tol else [{"kind": "changed", "path": path, "before": before, "after": after, "delta": round(delta, 12)}]
    else:
        same = type(before) is type(after) and before == after  # True is not 1
        return [] if same else [{"kind": "changed", "path": path, "before": before, "after": after}]
    out = []
    for where, k in keys:
        if k not in new:
            out.append({"kind": "removed", "path": where, "before": old[k]})
        elif k not in old:
            out.append({"kind": "added", "path": where, "after": new[k]})
        else:
            out += changes(old[k], new[k], tol, where)
    return out


def _brief(value) -> str:
    text = json.dumps(value)
    return text if len(text) <= 48 else text[:45] + "..."


def table(found: list[dict]) -> str:
    if not found:
        return "No differences."
    rows = [("kind", "path", "before", "after", "delta")]
    rows += [(c["kind"], c["path"], *(_brief(c[k]) if k in c else "-" for k in ("before", "after")), f"{c['delta']:+g}" if "delta" in c else "") for c in found]
    widths = [max(len(row[i]) for row in rows) for i in range(4)]
    return "\n".join("  ".join([*(cell.ljust(w) for cell, w in zip(row, widths)), row[4]]).rstrip() for row in rows)
