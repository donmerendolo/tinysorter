# Devlog 006 · CAD v0.6 hub rings DXF, reinforced motor bracket and belt tensioner

Date: 2026-12-24. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6.

**Summary.** We completed the laser-cut DXF pack (`11` files, adding **`hub_rings_3mm.dxf`** at `348.7 × 291.7 mm` from shared 2D sketches so `10` of `11` fit `400 × 300 mm`), reinforced `motor_bracket` (`9 mm` plate / `7 mm` net under the pilot recess, `4` M5 base screws, `3` triangular `8 mm` ribs, `5.1 mm` min wall, `198 g`, PETG/ABS/ASA spec), added an outside-accessible **pull-type M5 × 40 screw belt tensioner** with a moving `20 g` `tensioner_slide` (`5.15 mm` min wall, `20 mm` beside the belt axis to clear the corner post with a `150 mm` clear straight hex-key path), and documented stock GT2 belt sizing (**`960-2GT-10`** at `+1.63 mm`, **`950-2GT-10`** at `−3.43 mm`). Automated tests rose from `127` to **`140`** (`0` warnings). Nothing has been physically built yet (`G7` pending).

## What we did

1. **`hub_rings_3mm.dxf` from shared 2D sketches.** Refactored `hub()` in `drum.py` so `hub_ledge` (`Ø200`), `hub_step` (`Ø143.4`), and `hub_hook_ring` (`Ø143.0` with all 48 radial slots and square `20.4 × 20.4 mm` 2020 bore aligned to `GRID_ORIGIN_DEG = 0°`) share one 2D sketch for both solid geometry and DXF export. All three rings for one upper level nest onto **`348.7 × 291.7 mm`** (cut twice for `2+1`, three times for `3+1`). Volumes match `v0.5` identically.
2. **Reinforced `motor_bracket`.** Upgraded base anchoring from `2` to **`4` M5 T-slot screws** (two per 2020 base beam, `60` and `76 mm` apart), thickened the motor plate from `7` to **`9 mm`** (`7 mm` net under the `2 mm` pilot recess), added **`3` triangular `8 mm` ribs** underneath tying the plate down to the leg bases, kept every wall `>= 5.1 mm`, and specified **PETG, ABS, or ASA (never PLA)** for `motor_bracket`, `tensioner_slide`, and `bearing_housing`.
3. **Pull-type M5 × 40 belt tensioner + stock GT2 belt sizing.** Added a `20 mm` off-axis M5 × 40 cap screw accessible from outside the frame corner with a straight `4 mm` hex key (`150 mm` clear path past the corner post). The screw pulls a small non-rotating `tensioner_slide` (`~20 g`, `5.15 mm` min wall) that traps the tensioner M5 nut and the two outer motor bolt nuts. Added exact GT2 belt pitch-length math to `analysis.py` / `report()`: **`938.97 / 956.78 / 974.60 mm`** at `−9 / 0 / +9 mm`, matching stock **`960-2GT-10`** (`+1.63 mm`) and **`950-2GT-10`** (`−3.43 mm`).

## `v0.5 → v0.6` comparison (`tinysorter-cad report`)

| Metric | `v0.5` | `v0.6` |
|---|---:|---:|
| Laser DXFs | `10` (hub rings missing) | **`11`** (`10/11` fit `400 × 300 mm`; only `bottom_deck_6mm` at `580 × 580 mm`) |
| `hub_rings_3mm.dxf` | none | **`348.7 × 291.7 mm`** (3 rings, cut ×2 for `2+1` / ×3 for `3+1`) |
| Motor plate / net under pilot recess | `7 / 5 mm` | **`9 / 7 mm`** |
| `motor_bracket` mass (60% solid) | `108 g` | **`198 g`** |
| Base T-slot screws | `2` M5 | **`4` M5** (2 per beam, `60` & `76 mm` apart) |
| Under-plate triangular ribs | none | **`3` ribs, `8 mm` thick** |
| Min wall: `motor_bracket` / `tensioner_slide` | `5.0 mm` / — | **`5.1 mm` / `5.15 mm`** (`bearing_housing` `5.0`, `magnet_cap` `4.2`, `top_collar` `3.86`) |
| Belt tensioner | none (hand pull) | **M5 × 40 pull screw**, `20 mm` off axis, `150 mm` straight key path |
| Clearance to swept `Ø600` bottom ring | not measured | bracket **`14.0 mm`**, motor **`21.6 mm`**, slide **`49 mm`**, screw **`89.5 mm`** |
| Belt pitch length (`−9 / 0 / +9 mm`) | not reported | **`938.97 / 956.78 / 974.60 mm`** |
| Stock belts | not listed | **`960-2GT-10` (`+1.63 mm`)**, **`950-2GT-10` (`−3.43 mm`)** |
| Empty mass (`c1_c4` / `helical`) | `20.78 / 23.96 kg` | **`20.91 / 24.09 kg`** (drum unchanged: `11.68 kg`, `0.424 kg·m²`) |
| Automated `pytest` checks | `127` (`0` warnings) | **`140` (`0` warnings)** |

## What we measured

No physical hardware tests yet (`G7` pending). Digital verification on `v0.6`:

| Check | Result | Threshold | Pass? |
|---|---|---|---|
| `uv run pytest -q` (independent G6 re-run) | **140 passed**, **`0` warnings** (`174.21 s`) | 0 failures, 0 warnings | Yes |
| Swept `Ø600` ring clearances across full `±9 mm` stroke | `>= 14.0 mm` (`bracket`) | `> 0` | Yes |
| Straight `4 mm` hex-key access cylinder (`150 mm`) | Clear of drum, frame & motor | `0` clash | Yes |
| `hub_rings_3mm.dxf` volumes & kerf match 3D hub solids | Identical volumes (`348.7 × 291.7 mm`) | Match | Yes |
| All 4 rendered PNG sheets inspected visually | Verified (includes underside, key-in-place & screw section) | No visual flaws | Yes |

## What we decided / G3 disagreement

| Item | Finding | Resolution |
|---|---|---|
| Push vs pull tensioner | Pushing the motor outward puts the screw head on the drum side, where the drum blocks the hex key | **Switched to a pull-type M5 × 40 screw** with its nut in a small moving `tensioner_slide` (`~20 g`), trapping two outer motor bolt nuts so it cannot turn |
| On-axis vs off-axis screw | On the `45°` diagonal, the corner post blocks the hex key | **Offset screw `20 mm`** beside the belt axis; `150 mm` straight key access verified |
| "100% complete" DXF scope | Every laser-cut plywood part of drum, hubs, bins, deck, chute, and mouths has a DXF | Documented sawn boards explicitly (`base_board`, `feeder_plate`, helical `yokes`) |

## What we corrected

| Issue | What verification showed | Caught by |
|---|---|---|
| `16 mm` motor bolts too short after thickening plate to `9 mm` | Did not pass through nuts; changed to two **M5 × 20** + two **M5 × 25** | Fastener check |
| Tensioner nut pocket orientation & screw tip bottoming at `+9 mm` | Nut couldn't drop in; screw hit hole end; fixed both | Geometry & stroke check |
| Two render labels hiding a base screw and the belt | Repositioned labels and added underside, key-in-place, and screw-section views | Visual PNG inspection |

## What required a human

- Challenging whether the `v0.5` motor bracket was stiff enough, questioning PETG/ABS thermal creep under tension, asking for a dedicated tensioner vs hand-pulling, and requesting `hub_rings_3mm.dxf`.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (exact belt math; thermal creep explicitly marked unsimulated) |
| G2 · Calculation | Passed (`tinysorter-cad report`, 140 `pytest` checks independently re-run) |
| G3 · Disagreements | Passed (pull-type off-axis tensioner + `tensioner_slide`, sawn-board scope clarified) |
| G4 · Hygiene | Passed (`0` hits across 17 CAD files; `0` broken relative links) |
| G5 · Reference intact | Passed (6 `reference/` repos clean; `private/` 13 files & `step/` 10 files untouched) |
| G6 · Audit | Passed (independent `pytest`, `report`, leak scan, `git diff --stat`, 4 PNGs reviewed) |
| G7 · Physical test | Pending |

## What remains open

- **Creep & stiffness unsimulated:** print `motor_bracket`, `tensioner_slide`, and `bearing_housing` in PETG, ABS, or ASA (never PLA), and re-check tension after the first warm day. A **`6 mm` birch-plywood bracket fastened to the vertical corner post** (or commercial steel L-bracket) remains an open zero-creep option if desired.
- **Over-tension risk:** an M5 screw easily exceeds the `44 N` scaled GT2 rating—stop as soon as the belt is taut.
- **Motor shaft engagement:** a `24 mm` motor shaft now enters `13 mm` into the pulley (down from `15 mm`, still past the belt center)—verify the real motor shaft.
- **Test prints:** check nut pockets and `tensioner_slide` fit on a small test print before the full bracket.

## Next steps

1. Decide whether to keep the reinforced PETG/ABS/ASA `v0.6` bracket or build a `v0.7` `6 mm` birch-plywood / vertical-post alternative.
2. Review [viewer.html](../../cad/out/viewer.html) and begin physical bench tests (`D1–D3`, `P5`, first calibration bin cut).
