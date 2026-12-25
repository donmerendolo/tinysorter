# Devlog 008 · CAD v0.8 five-feeder comparison, laser C2/C3 stands and flat-pack helix

Date: 2026-12-25. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6.

**Summary.** We modeled and priced **five bulk-feeder presets** on the exact same `2+1` baseline (`28` bins, `658 mm` `feeder_plate`, drum, frame and split chute): **`c1_c4`** (V2 reference), **`step_feeder`**, **`paddle_wheel`**, **`flatpack_helical`** (replacing the old printed-helix `helical` tube), and **`cleated_belt`**. On all four new presets, **`feeder_stands_3mm.dxf`** replaces V2's oversized `layout-guide` (`249 × 233 mm`) and printed C2/C3 legs with laser-cut `3 mm` birch stands (topped only by V2's six `41 × 41 mm` `support-dovetail-adapter`s), cutting parts exceeding `235 × 235 mm` from **`8` down to `3` V2 stators** and halving V2 prints from **`3.30 kg / 236 h` to `1.55 kg / 111 h`**. The three open hoppers carry a lift-off **`80 mm` birch pre-screen grate**. Total laser pack: **`42` DXFs** (`41/42` fit `400 × 300 mm`), `viewer.html` **`8.41 MB`** (`2.15 MB` gzipped) with deduplicated shared meshes, interactive comparison table in `bom.html`, `compare_feeders.png`, and **`220 passed, 0 warnings`**. Nothing has been physically built yet (`G7` pending).

## Five-feeder comparison (`2+1`, shared `658 mm` `feeder_plate`)

Every machine shares the same `724 g` (`52 h`) of printed parts below `feeder_plate` (`129 g` PLA + `595 g` PETG/ABS/ASA), `10.53 m` of 2020 extrusion, and `0.51 m²` of sawn boards. Print times assume `14 g/h` net effective rate including prep and slow walls. "Feeder EUR" is what a machine costs above the parts all five share.

| | `c1_c4` | `step_feeder` | `paddle_wheel` | `flatpack_helical` | `cleated_belt` |
|---|---|---|---|---|---|
| Loading height (mm) | `1,163` | `954` | `951` | **`710`** (cartridge seat; fill on table) | `954` |
| Hopper capacity (L) | **`8.5`** | `3.6` | `3.2` | `3.2` | `2.9` |
| Feeder EUR `[E]` | `36 €` | `51 €` | `36 €` | `37 €` | `50 €` |
| Whole machine EUR `[E]` | **`475 €`** | `490 €` | **`475 €`** | `476 €` | `489 €` |
| New feeder prints `[E]` | `0 g, 0 h` | `0 g, 0 h` | `0 g, 0 h` | `42 g, 3 h` | `91 g, 6.5 h` |
| V2 prints `[E]` | `3,300 g, 236 h` | `1,550 g, 111 h` | `1,550 g, 111 h` | `1,550 g, 111 h` | `1,550 g, 111 h` |
| Fasteners (T-nut sep.) | `332` | `492` | `464` | `406` | `408` |
| Parts `> 235 × 235 mm` | `8` | **`3`** (V2 stators) | **`3`** | **`3`** | **`3`** |
| Extra laser beds (`400 × 300 mm`) | `0` | `10` (`5× 6 mm`, `5× 3 mm`) | `10` (`2× 6 mm`, `7× 3 mm`, `1` acrylic) | `8` (`3× 6 mm`, `3× 3 mm`, `2× 1 mm` PP) | `7` (`4× 6 mm`, `3× 3 mm`) |
| Travel round C2 / C3 / C4 | `255° / 255° / 279°` | `253° / 218° / 244°` | `256° / 218° / 244°` | `255° / 218° / 244°` | `253° / 218° / 244°` |
| NEMA 17 torque margin (assumed) | n/a | `1.5×` | `3.0×` | `2.4×` | `3.2×` |
| Pros | Proven in V2; largest hopper | Gentle; doses by stroke; one shaft turns | No sliding fits; drive wheel slips on jam | Lowest; spare cartridges; lifts off | Simple; speed sets flow |
| Cons | Most printing; highest loading point | Most parts; fit depends on humidity | Pieces `>50–70 mm` may not fit; pinch point; noisy | Hand-bent sheet & flights; low grip when dusty | Smallest hopper; cleated belt must be bought/glued |
| Jam risk (judgment) | Low–medium | Medium | Low–medium | Low | Medium |
| Iteration ease | Slow | Medium | Fast | Medium | Fast (except belt) |

- **C1 with a laser-cut plywood hopper (estimated, not modeled):** replacing C1's printed `bulk-cap` saves about **`0.87 kg`**, **`62 h`**, **`4 €`**, and `1` part `>235 mm`, while adding `4` laser beds and `20` M3 fasteners. Loading height remains `1.16 m`.
- **3+1 delta:** adding a third upper level costs **`+32 € [E]`** across presets (verified structurally for all five).
- **Laser safety note:** **NEVER laser-cut PVC** (emits chlorine gas). Flights use `1 mm` polypropylene (PP), the paddle-wheel window uses `3 mm` cast acrylic, and the cartridge's `585 × 391 mm` rolled clear outer sheet is hand-cut PETG or polycarbonate.

## What we did

1. **New parametric modules inside `cad/src/tinysorter_cad/`.** Added `panels.py` (tab-and-slot board builder with T-shaped M3 nut slots, fillets, kerf and nesting feeding both solid CAD and DXFs), `channels.py` (V2 envelopes + laser-cut C2/C3 birch stands in `feeder_stands_3mm.dxf`), `step_feeder.py`, `paddle_wheel.py`, `flatpack_helical.py`, and `cleated_belt.py`.
2. **Removed old printed-helix `helical` preset** and replaced it cleanly with `flatpack_helical`: two `Ø210 mm` `6 mm` birch outer hoops with locating flanges, three `385 mm` `3 mm` birch combs, four flat-cut `1 mm` PP split-ring flights (`Ø184 × Ø130 mm`), and a removable wrapped `1 mm` clear sheet, resting by gravity on a tab-and-slot plywood cradle with four short `608`-bearing rollers and a direct-mounted NEMA 17 (zero 2020 cradle rails, zero long steel shafts, zero long 3D prints).
3. **Deduplicated viewer & comparison BOM.** Updated `viewer.html` to store shared sub-assemblies once across all 5 presets (`8.41 MB` raw, `2.15 MB` gzipped) and lazy-upload scenes to WebGL. Added the mobile-friendly 5-feeder comparison table at the top of `bom.html` plus `bom.json` metrics (print hours, `>235 mm` parts, non-wood sheets, feeder-only EUR vs whole-machine EUR).
4. **Comparison render & visual review.** Added `compare_feeders.png` (all 5 elevations at identical scale + zoomed views & `Ø80 mm` ball sections of the 4 new feeders) and replaced `overview_helical.png` with `overview_flatpack_helical.png`. All 5 PNG sheets inspected visually with no floating parts, overlaps, or clipped labels.

## What we measured

No physical hardware tests yet (`G7` pending). Digital verification on `v0.8`:

| Check | Result | Threshold | Pass? |
|---|---|---|---|
| `uv run pytest -q` (independent G6 re-run) | **220 passed**, **`0` warnings** (`650.44 s`) | 0 failures, 0 warnings | Yes |
| `tinysorter-cad bom` (independent G6 re-run) | `475 / 490 / 475 / 476 / 489 €`, `3+1: +32 €` | Matches `cad/README.md` | Yes |
| `tinysorter-cad build` / `report` / `render` (executor) | All exited `0` (5 GLBs, 42 DXFs, 5 PNGs) | Exit `0` | Yes |
| Headless Edge checks (executor) | All 5 desktop scenes clean; mobile `paddle_wheel` & BOM OK | 0 WebGL/JS errors | Yes |
| `cad/` leak & URL scan (independent G6 re-run) | `0` hits (excluding SVG XML namespace) | `0` leaks | Yes |
| All 5 PNG sheets inspected visually | Verified (`compare_feeders.png` + 4 sheets) | No visual flaws | Yes |

## Deviations & open mechanical caveats

- **Helix flight size & swap time:** flights are **`Ø184 × Ø130 mm`** (not `Ø195 mm`), swapping takes an estimated **`2–3 min`** (not 30 s), and the `585 × 391 mm` rolled clear outer sheet is cut by hand (no DXF).
- **`flatpack_helical` guide & grip:** one printed `discharge_guide` (`42 g`) hangs from a small plywood board + two arms; slip margin drops from **`2.1×` to `1.2×`** with dusty rollers (`μ = 0.4`), and the last pieces stay in a `16 mm` pocket behind the first flight.
- **Shared C2–C4 layout on new presets:** C2–C4 swing around the plate to make room, reducing travel from `255° / 255° / 279°` to **`253–256° / 218° / 244°`** (less separation distance; test physically).
- **Drop assumptions & grate:** fall lines into C2 are assumed; an `88 mm` beam can still pass a square `80 mm` grate opening diagonally.
- **Per-feeder caveats:** `step_feeder` hand-over unsimulated, needs `0.2 mm` PTFE tape on sliding faces (sensitive to wood swelling) and crank/belt guard; `paddle_wheel` cantilevers from one `M8` bolt with a pinch-point feed window and `50–70 mm` piece limit; `cleated_belt` has a `90 mm` hopper mouth, potential carry-back under the lip, and needs a drive-belt guard.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (shared assumptions & `[E]` tags documented across `bom.py` & `cad/README.md`) |
| G2 · Calculation | Passed (independent `bom` + `220` `pytest` checks, `0` warnings) |
| G3 · Disagreements | Passed (flight OD, swap time, dusty slip margin, C3/C4 travel & grate diagonal documented honestly) |
| G4 · Hygiene | Passed (`0` leaks, `0` broken relative links, stale `v0.7` `cad/out/` files deleted) |
| G5 · Reference intact | Passed (6 `reference/` repos clean; `private/` 13 & `step/` 10 untouched) |
| G6 · Audit | Passed (caught & fixed missing `mp_context="spawn"` in `render.py:775`; all 5 PNGs inspected) |
| G7 · Physical test | Pending |

## Next steps

1. Owner reviews all five presets in [viewer.html](../../cad/out/viewer.html) / [bom.html](../../cad/out/bom.html) on GitHub Pages and selects the winning feeder (or picks two to bench-test first).
2. Add session-scoped `build_sorter()` caching in `cad/tests/test_geometry.py` at the start of the next CAD iteration to cut `pytest` runtime significantly.