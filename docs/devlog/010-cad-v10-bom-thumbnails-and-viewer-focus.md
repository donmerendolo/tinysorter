# Devlog 010 · CAD v0.10 offline BOM thumbnails and 3D viewer focus links

Date: 2026-12-25. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6.

**Summary.** CAD `v0.10` adds two crisp, fully offline vector pictures to every row of [the interactive BOM](https://donmerendolo.github.io/tinysorter/bom.html) (`95` / `112` / `113` rows across `c1_c4`, `short_stave_helical`, and `short_rolled_helical`) via the new pure-Python module [`thumbs.py`](../../cad/src/tinysorter_cad/thumbs.py), with **zero new runtime dependencies** (`pyproject.toml` stays `build123d>=0.15.0` only). On the left, each row shows its shaded isolated part (or its actual nested 2D DXF layout inside a dashed `400 × 300 mm` / `600 × 600 mm` frame); on the right, a shared ghosted isometric machine backdrop (stored once per preset) highlights every matching instance in orange (`#d94e1f`), adding dots for tiny/occluded pieces and concentric rings where there are six clusters or fewer. Unmodeled electronics, consumables, and envelope-only V2 cameras and bearings display schematic icons tagged `not in 3D CAD` with `approx. zone (not modeled)` overlays. Clicking any row opens a zoom modal with a **`Highlight in 3D viewer`** deep-link (`viewer.html?variant=...&focus=...` and `?select=...`) that fades the rest of the machine, expands the specification tree at the first match, and frames all matching instances (`Clear` or `Esc` ends the highlight). Geometry and DXF cut outlines are unchanged from `v0.9`.

## What we built

1. **Pure-Python orthographic vector renderer ([`thumbs.py`](../../cad/src/tinysorter_cad/thumbs.py)).** Projects solid triangle meshes directly using painter's order, back-face culling, quantized relative paths, and 14-step Lambert shading in the model's `MATERIALS` colors. Printed parts are shown in their bed orientation (`PRINT_ORIENTATION`), 2020 extrusion bars include a zoomed cross-section inset, fasteners render head-up, and DXF rows render the real nested cut layout from `laser_sheets()`.
2. **Shared ghosted backdrops & deduplicated `MEDIA` payload.** One grey backdrop per preset is stored once inside `bom.html` and drawn to canvas behind each row thumbnail (lazily rendered via `IntersectionObserver`), while identical isolated part drawings are stored once across all three presets. `bom.json` stays compact and human-readable (only its `version` bumped to `0.10.0`).
3. **Exhaustive solid-to-BOM mapping (`row_ids` in [`bom.py`](../../cad/src/tinysorter_cad/bom.py)).** Every leaf solid in `build_sorter()` must map to its BOM row(s) for both thumbnails and viewer deep-links; an unmapped solid fails the build, verified by a positive-control test.
4. **Zoom modal & viewer `?focus=` / `?select=` deep-links.** Clicking a row's thumbnails opens an offline `<dialog>` modal showing both enlarged SVGs, quantity/spec/note, and a link to `viewer.html?variant=<preset>&focus=<row-id>` for every modeled row. `viewer.html` accepts `?focus=` and `?select=` (BOM row ID or tree path), highlights every matching leaf through the faded machine, unfolds the tree to the first match, and glides the camera to frame the group without affecting existing URL params or CATIA/Standard mouse gestures.

## Output sizes & build performance

| Artifact / run | Raw | Gzipped | Notes |
|---|---:|---:|---|
| `bom.html` | `1.25 MB` (`1,254,537` bytes) | `263 KB` (`262,905` bytes) | Includes deduplicated `MEDIA` vectors & zoom modal |
| `viewer.html` | `5.87 MB` (`5,873,068` bytes) | `1.62 MB` (`1,618,087` bytes) | Adds `?focus=` / `?select=` leaf tags & banner |
| `bom.json` | `134 KB` (`134,261` bytes) | `21 KB` (`21,429` bytes) | Only `version` changed (`0.9.0 → 0.10.0`) |
| `tinysorter-cad build` (local) | `1m 46s` | — | `v0.9` took `1m 14s` |
| `tinysorter-cad build` (clean `--no-dev`) | `1m 59s` | — | Confirms zero dev imports (`pyvista`/`vtk`/`pillow`) |
| `tinysorter-cad bom` alone | `1m 18s` | — | Regenerates `bom.json`, `bom.html`, `index.html` |
| `uv run pytest -q` (independent G6) | **`207 passed, 0 warnings`** | — | `656.05 s` (`0:10:56`) |

## Verification checks (G6)

No physical hardware tests yet (`G7` pending). Digital verification on `v0.10`:

| Check | Result | Threshold | Pass? |
|---|---|---|---|
| `uv run pytest -q` (independent G6 re-run) | **`207 passed, 0 warnings`** (`656.05 s`) | 0 failures, 0 warnings | Yes |
| Clean `--no-dev` CI build (executor) | Exit `0` in `1m 59s` | `< 10 min` timeout, 0 dev imports | Yes |
| `pyproject.toml` runtime dependencies | `["build123d>=0.15.0"]` only | Zero new runtime deps | Yes |
| `mp_context="spawn"` audit | `4/4` pools (`bom.py`, `cli.py`, `export.py`, `render.py`) | 4/4 pools | Yes |
| Non-negotiable PSU guard | `psu_cuts=0`, `adult_cuts=1` across all 3 presets | `0` PSU reuse/cut options | Yes |
| External URL check (`bom.html` & `cad/`) | `0` `https?://` hits, `0` leaks | `0` hits | Yes |
| G6 visual inspection (headless Edge) | Desktop (`1280 px`) & mobile (`390 px`) `bom.html` + `viewer.html?variant=short_stave_helical&focus=motor_bracket` clean | No clipping, clear highlight & tree unfold | Yes |
| Executor Edge interaction check | All `112` stave rows populated, no sideways scroll, modal opens/closes, `14` `M5 × 16` highlighted, pan/rotate/zoom/pick OK, `0` JS/WebGL errors | Exit clean | Yes |

## Deviations & open notes

- **Mesh-derived crease outlines:** `thumbs.py` extracts sharp/silhouette edges from the triangle mesh rather than `edge_segments()`, avoiding visible seam lines on cylindrical parts.
- **V2 cameras & bearings:** tagged `not in 3D CAD` because the model contains only space envelopes for them.
- **No viewer button on unmodeled rows:** electronics, consumables, V2 cameras/bearings, and the loose `table_sieve_3mm` tool hide the **`Highlight in 3D viewer`** button in the modal.
- **Combined T-slot screw solid:** the T-slot screw and its T-nut share one solid in the CAD model, so focusing either highlights both.
- **Illustrative unmodeled zones:** the `200 × 120 mm` electronics bay (placed front-left outside the frame) and other `approx. zone (not modeled)` overlays are illustrative suggestions, not a finalized mounting design.
- **Pillow note:** `build123d` itself pulls in and imports `pillow`, though none of `tinysorter_cad`'s runtime modules import it (checked by test).
- **Touch gestures & CI timing:** touch gestures and GitHub Actions runner build time (fewer cores than the dev workstation) were not benchmarked directly prior to push.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (all geometry, DXFs, and `[E]` figures unchanged from `v0.9`) |
| G2 · Calculation | Passed (independent `207` `pytest` checks, `0` warnings; exact byte/gzip sizes verified) |
| G3 · Disagreements | Passed (envelope-only V2 items, combined T-slot solid, illustrative zones & CI core speed noted) |
| G4 · Hygiene | Passed (`0` leaks, `0` external URLs, `0` broken links, `bom.json` clean) |
| G5 · Reference intact | Passed (`6` `reference/` repos clean; `private/` `13` & `step/` `10` untouched) |
| G6 · Audit | Passed (`spawn` pools `4/4`, runtime deps unchanged, PSU rule intact, Edge screenshots inspected) |
| G7 · Physical test | Pending |

## Next steps

1. Confirm pending `v0.11` mechanical choices: shingle overlap between the 13 stave baffles, birch-only vs acrylic staves and removing `8× stave_lug` via dual octagonal rings (closed fixed end vs removable back cap), `3 mm` vs `6 mm` C2/C3 stands, and adding a laser-cut `feeder_plate` drill template plus a removable feeder swap sub-plate.
2. Execute Stage 0/1 physical checks from [Prototyping 01](../prototyping/01-v06-bench-tests-and-first-cuts.md) (first hoop backlash, real C2 camera ring clearance, kerf calibration, and flap clamp cycle test).
